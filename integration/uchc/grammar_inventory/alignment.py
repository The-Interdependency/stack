# ratios: loc_comments=105:8 imports_exports=0:2 calls_definitions=39:10
"""Derive grammar addresses from the native CST edges used in the fixed witnesses."""


class AlignmentError(ValueError):
    """An observed source site has no unique supported grammar derivation."""


class GrammarSites:
    def __init__(self, rows):
        self.rows = {tuple(row["path"]): row for row in rows}
        self.externals = {
            row["attributes"]["name"] for path, row in self.rows.items()
            if len(path) == 2 and path[0] == "externals" and row["kind"] == "SYMBOL"
        }

    def parts(self, path):
        return [(*path, *step) for step in self.rows[path]["operands"]]

    def unique(self, paths, description):
        candidates = sorted(set(paths))
        if len(candidates) != 1:
            raise AlignmentError(f"{description}: expected one concrete grammar site, found {len(candidates)}")
        return self.rows[candidates[0]]["id"]

    def edge(self, path, node, field, inherited=None, expanded=frozenset()):
        """Walk transparent rules only; a named node or alias ends an edge."""
        row = self.rows[path]
        kind, attributes = row["kind"], row["attributes"]
        if kind == "FIELD":
            if attributes["name"] != field:
                return
            inherited = field
        elif kind == "STRING":
            if (inherited == field and not node.is_named and
                    node.type == attributes["value"] and node.text == node.type.encode()):
                yield path
            return
        elif kind == "ALIAS":
            if inherited == field and node.type == attributes["value"] and node.is_named == attributes["named"]:
                yield path
            return
        elif kind == "SYMBOL":
            name = attributes["name"]
            if inherited == field and name == node.type:
                yield path
            elif name.startswith("_") and name not in expanded and ("rules", name) in self.rows:
                yield from self.edge(("rules", name), node, field, inherited, expanded | {name})
            return
        for child in self.parts(path):
            yield from self.edge(child, node, field, inherited, expanded)

    def prefix(self, path, spelling):
        """The selected bytes start a single opaque lexical token."""
        row = self.rows[path]
        if row["kind"] == "STRING":
            if row["attributes"]["value"] == spelling:
                yield path
            return
        children = self.parts(path)
        if row["kind"] == "SEQ":
            children = children[:1]
        elif row["kind"] not in ("CHOICE", "TOKEN", "IMMEDIATE_TOKEN", "PREC", "PREC_LEFT", "PREC_RIGHT"):
            return
        for child in children:
            yield from self.prefix(child, spelling)

    def empty_regex(self, node):
        # Native CST exposes two identical '/' leaves. The sequence position and
        # the grammar's alias operands distinguish scanner start from scanner end.
        root = ("rules", node.type)
        members = self.parts(root)
        if self.rows[root]["kind"] != "SEQ" or len(members) != 3 or len(node.children) != 2:
            raise AlignmentError("unsupported empty regexp structure")
        middle = members[1]
        if (self.rows[middle]["kind"] != "CHOICE" or
                not any(self.rows[p]["kind"] == "BLANK" for p in self.parts(middle))):
            raise AlignmentError("regexp contents cannot be omitted")
        result = []
        for path, token in zip((members[0], members[-1]), node.children, strict=True):
            alias = self.rows[path]
            if (alias["kind"] != "ALIAS" or token.is_named or alias["attributes"]["named"] or
                    alias["attributes"]["value"] != token.type or token.text != token.type.encode()):
                raise AlignmentError("regexp delimiter differs from its positional alias")
            (site,) = self.parts(path)
            symbol = self.rows[site]
            if symbol["kind"] != "SYMBOL" or symbol["attributes"]["name"] not in self.externals:
                raise AlignmentError("unverified external regexp delimiter")
            result.append(symbol["id"])
        return result

    def opaque_string(self, node, start, end):
        # Fortran's string_literal has an optional kind prefix followed by a
        # single required external token. No prefix or children occur here.
        path = ("rules", node.type)
        parts = self.parts(path)
        if (self.rows[path]["kind"] != "SEQ" or len(parts) != 2 or node.child_count or
                not node.start_byte < start < end < node.end_byte or
                node.text[:1] not in (b'"', b"'") or node.text[-1:] != node.text[:1]):
            raise AlignmentError("unsupported opaque string form")
        optional, required = parts
        if (self.rows[optional]["kind"] != "CHOICE" or
                not any(self.rows[p]["kind"] == "BLANK" for p in self.parts(optional))):
            raise AlignmentError("opaque string requires a visible prefix")
        token = self.rows[required]
        if token["kind"] != "SYMBOL" or token["attributes"]["name"] not in self.externals:
            raise AlignmentError("opaque string has no terminal external token")
        return [token["id"]]

    def observed(self, node, field, start, end, source):
        text = source[start:end]
        if node.is_extra and not node.child_count:
            if start != node.start_byte or not node.text.startswith(text):
                raise AlignmentError("spelling does not open the observed extra token")
            paths = self.prefix(("rules", node.type), text.decode())
            return [self.unique(paths, "extra-token prefix")]
        if node.type == "regex" and node.text == b"//":
            return self.empty_regex(node)
        if node.type == "string_literal" and node.child_count == 0:
            return self.opaque_string(node, start, end)
        parent = ("rules", node.parent.type)
        if parent not in self.rows:
            raise AlignmentError("observed parent has no pinned production")
        paths = self.edge(parent, node, field)
        return [self.unique(paths, f"{node.parent.type}/{field or ''}/{node.type}")]
# ratios: loc_comments=105:8 imports_exports=0:2 calls_definitions=39:10
