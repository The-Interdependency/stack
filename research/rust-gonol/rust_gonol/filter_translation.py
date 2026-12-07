# ratios: loc_comments=179:116 imports_exports=4:3 calls_definitions=162:30
"""Translate the rule scorer's two ordered comprehensions on validated study rows.

The Python owner is a module. Only the named helper and the direct failures
assignment inside identify are extracted. Callers supply the closed row schema
and ordinary builtin/global bindings. Module initialization is outside this
extraction. Rust ingress consumes an entire two-function module.
"""
import ast
from dataclasses import dataclass
import re
import symtable


_KEYS = ("case", "hypothesis", "predicted", "observed")
_PYTHON = {"id": 'case["id"]', "name": "name", "prediction": 'case["predictions"][name]',
           "observed": 'case["observed"]'}
_RUST = {"id": "case.id", "name": "name", "prediction": "case.predictions[name]",
         "observed": "case.observed"}


def _require(test, reason):
    if not test:
        raise ValueError(f"outside ordered-filter profile: {reason}")


@dataclass(frozen=True)
class _Predicate:
    left: str
    operator: str
    right: str

    def render(self, projections, suffix=""):
        return f"{projections[self.left]}{suffix} {self.operator} {projections[self.right]}{suffix}"


@dataclass(frozen=True)
class _Filters:
    quantifier: str
    survivor: _Predicate
    order: tuple
    failure: _Predicate
    columns: tuple


def _name(node):
    _require(isinstance(node, ast.Name), "expected a simple binding")
    return node.id


def _field(node, name, case):
    if isinstance(node, ast.Name) and node.id == name:
        return "name"
    _require(isinstance(node, ast.Subscript), "expected a row or name projection")
    if isinstance(node.slice, ast.Constant):
        key = node.slice.value
        _require(_name(node.value) == case and key in ("id", "observed"), "unknown row field")
        return key
    inner = node.value
    _require(isinstance(inner, ast.Subscript) and _name(inner.value) == case
             and isinstance(inner.slice, ast.Constant) and inner.slice.value == "predictions"
             and _name(node.slice) == name, "prediction must be indexed by the bound hypothesis")
    return "prediction"


def _predicate(node, name, case):
    _require(isinstance(node, ast.Compare) and len(node.ops) == 1, "expected a binary comparison")
    op = {ast.Eq: "==", ast.NotEq: "!="}.get(type(node.ops[0]))
    _require(op is not None, "comparison operator")
    return _Predicate(_field(node.left, name, case), op, _field(node.comparators[0], name, case))


def _arguments(fn):
    args = fn.args
    _require(not (fn.decorator_list or fn.returns or getattr(fn, "type_params", None)
                  or args.posonlyargs or args.kwonlyargs or args.vararg or args.kwarg or args.defaults)
             and len(args.args) == 2 and not any(a.annotation for a in args.args), "function interface")
    names = tuple(a.arg for a in args.args)
    _require(len(set(names)) == 2, "duplicate parameters")
    return names


def _only(items, reason):
    _require(len(items) == 1, reason)
    return items[0]


def _function_body(fn):
    stmt = _only(fn.body, "expected a single return")
    _require(isinstance(stmt, ast.Return) and isinstance(stmt.value, ast.ListComp), "list comprehension")
    return stmt.value


def _binding(clause):
    _require(not clause.is_async, "asynchronous iteration")
    return _name(clause.target), _name(clause.iter)


def _reject_rebindings(module, helper, owner, builtin):
    # Ask CPython for bindings contributed by all other module statements.
    other = ast.Module([s for s in module.body if s not in (helper, owner)], type_ignores=[])
    table = symtable.symtable(ast.unparse(other), "<ordered-filters>", "exec")
    protected = {helper.name, owner.name, builtin}
    for symbol in table.get_symbols():
        if symbol.get_name() in protected:
            _require(not (symbol.is_assigned() or symbol.is_imported() or symbol.is_declared_global()),
                     "module rebinds a selected function or quantifier")
    for node in ast.walk(module):
        if isinstance(node, ast.ImportFrom):
            _require(all(alias.name != "*" for alias in node.names), "unbounded import")
        if isinstance(node, ast.Global):
            _require(protected.isdisjoint(node.names), "dynamic global binding")


def _read_python(source):
    try:
        module = ast.parse(source)
        compile(module, "<ordered-filters>", "exec")
    except SyntaxError as exc:
        raise ValueError("invalid Python source") from exc
    def functions(label):
        return [n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == label]

    helper = _only(functions("_survivors"), "expected one _survivors")
    names_arg, cases_arg = _arguments(helper)
    select = _function_body(helper)
    outer = _only(select.generators, "survivor loop count")
    name, names_source = _binding(outer)
    call = _only(outer.ifs, "survivor guard count")
    _require(names_source == names_arg and _name(select.elt) == name, "survivor input and output")
    _require(isinstance(call, ast.Call) and len(call.args) == 1 and not call.keywords,
             "expected a quantifier")
    quantifier = _name(call.func)
    _require(quantifier in ("all", "any") and quantifier not in (names_arg, cases_arg, name),
             "quantifier must be an unshadowed builtin")
    gen = call.args[0]
    _require(isinstance(gen, ast.GeneratorExp), "expected a generator expression")
    inner = _only(gen.generators, "quantifier loop count")
    case, cases_source = _binding(inner)
    _require(not inner.ifs and cases_source == cases_arg and name != cases_arg and case != name,
             "quantifier iterable or binding")
    survivor = _predicate(gen.elt, name, case)

    owners = functions("identify")
    standalone = functions("failures")
    _require(len(owners) + len(standalone) == 1, "expected one failures owner")
    _reject_rebindings(module, helper, (owners or standalone)[0], quantifier)
    if owners:
        # The caller owns all surrounding study processing and calls this kernel
        # with the two sequences bound at the original assignment site.
        assigns = [s.value for s in owners[0].body if isinstance(s, ast.Assign)
                   and len(s.targets) == 1 and isinstance(s.targets[0], ast.Name)
                   and s.targets[0].id == "failures"]
        failures = _only(assigns, "expected one direct failures assignment")
        names_arg, cases_arg = "candidates", "validation"
    else:
        names_arg, cases_arg = _arguments(standalone[0])
        failures = _function_body(standalone[0])

    _require(isinstance(failures, ast.ListComp) and len(failures.generators) == 2,
             "expected two failure loops")
    first, second = failures.generators
    _require(not first.ifs, "failure guard must follow both loops")
    pairs = [_binding(first), _binding(second)]
    (first_var, _), (second_var, second_source) = pairs
    bindings = {source: var for var, source in pairs}
    _require(set(bindings) == {names_arg, cases_arg} and first_var != second_var
             and first_var != second_source, "distinct failure inputs and bindings")
    name, case = bindings[names_arg], bindings[cases_arg]
    order = tuple("name" if var == name else "case" for var, _ in pairs)
    fail = _predicate(_only(second.ifs, "failure guard count"), name, case)
    row = failures.elt
    _require(isinstance(row, ast.Dict) and all(isinstance(k, ast.Constant) for k in row.keys)
             and tuple(k.value for k in row.keys) == _KEYS, "ordered failure record keys")
    return _Filters(quantifier, survivor, order, fail, tuple(_field(x, name, case) for x in row.values))


def python_to_rust(source: str) -> str:
    """Extract scorer operations and emit native Rust on ordered string and Case slices."""
    _require(isinstance(source, str), "Python source must be text")
    return _emit_rust(_read_python(source))


def _emit_rust(filters):
    first, second = filters.order
    sequence = {"name": "candidates", "case": "validation"}
    columns = ", ".join(f"{_RUST[field]}.clone()" for field in filters.columns)
    return f"""fn survivors(hypotheses: &[String], cases: &[Case]) -> Vec<String> {{
    hypotheses.iter().filter(|&name| cases.iter().{filters.quantifier}(|case|
        {filters.survivor.render(_RUST, ".as_str()")}
    )).cloned().collect()
}}

fn failures(candidates: &[String], validation: &[Case]) -> Vec<(String, String, String, String)> {{
    let mut output = Vec::new();
    for {first} in {sequence[first]} {{
        for {second} in {sequence[second]} {{
            if {filters.failure.render(_RUST, ".as_str()")} {{
                output.push(({columns}));
            }}
        }}
    }}
    output
}}
"""


# Multi-character operators are single tokens, so spaced punctuation cannot
# silently become an executable Rust operator after reverse translation.
_LEX = re.compile(r"[ \t\r\n]+|[a-zA-Z_][a-zA-Z_0-9]*|->|::|==|!=|[&,<>{}();.:\[\]|=]")
_RUST_RESERVED = set("""
    _ as async await break const continue crate dyn else enum extern false fn for if impl in let
    loop match mod move mut pub ref return self Self static struct super trait true type unsafe use
    where while abstract become box do final macro override priv typeof unsized virtual yield try
    None Some Ok Err
""".split())


class _Rust:
    def __init__(self, source):
        self.tokens = []
        pos = 0
        while pos < len(source):
            match = _LEX.match(source, pos)
            _require(match is not None, f"unrecognized Rust token at {pos}")
            if not match.group().isspace():
                self.tokens.append(match.group())
            pos = match.end()
        self.pos = 0

    def take(self):
        _require(self.pos < len(self.tokens), "unexpected end of Rust source")
        token = self.tokens[self.pos]
        self.pos += 1
        return token

    def expect(self, tokens):
        for token in tokens.split():
            _require(self.take() == token, f"expected Rust token {token}")

    def binding(self):
        token = self.take()
        _require(re.fullmatch("[a-zA-Z_][a-zA-Z_0-9]*", token) and token not in _RUST_RESERVED,
                 "expected a Rust binding")
        return token

    def header(self, fn, output):
        self.expect(f"fn {fn} (")
        names = self.binding()
        self.expect(": & [ String ] ,")
        cases = self.binding()
        _require(names != cases, "duplicate Rust parameters")
        self.expect(f": & [ Case ] ) -> Vec < {output} > {{")
        return names, cases

    def field(self, name, case):
        variable = self.take()
        if variable == name:
            return "name"
        _require(variable == case, "unbound Rust projection")
        self.expect(".")
        field = self.take()
        if field == "predictions":
            self.expect(f"[ {name} ]")
            return "prediction"
        _require(field in ("id", "observed"), "unknown Rust field")
        return field

    def predicate(self, name, case):
        left = self.field(name, case)
        self.expect(". as_str ( )")
        op = self.take()
        _require(op in ("==", "!="), "Rust comparison")
        right = self.field(name, case)
        self.expect(". as_str ( )")
        return _Predicate(left, op, right)

    def survivor(self):
        names, cases = self.header("survivors", "String")
        self.expect(f"{names} . iter ( ) . filter ( | &")
        name = self.binding()
        _require(name != cases, "closure shadows the case sequence")
        self.expect(f"| {cases} . iter ( ) .")
        quantifier = self.take()
        _require(quantifier in ("all", "any"), "Rust quantifier")
        self.expect("( |")
        case = self.binding()
        _require(case != name, "closure shadows the hypothesis")
        self.expect("|")
        predicate = self.predicate(name, case)
        self.expect(") ) . cloned ( ) . collect ( ) }")
        return quantifier, predicate

    def failures(self):
        names, cases = self.header("failures", "( String , String , String , String )")
        self.expect("let mut")
        output = self.binding()
        _require(output not in (names, cases), "output shadows an input")
        self.expect("= Vec :: new ( ) ;")
        order = []
        bindings = {}
        for _ in range(2):
            self.expect("for")
            var = self.binding()
            self.expect("in")
            source = self.take()
            _require(source in (names, cases) and source not in bindings and source not in bindings.values()
                     and var not in bindings.values() and var != output, "Rust failure loop scope")
            bindings[source] = var
            order.append("name" if source == names else "case")
            self.expect("{")
        name, case = bindings[names], bindings[cases]
        self.expect("if")
        predicate = self.predicate(name, case)
        self.expect(f"{{ {output} . push ( (")
        columns = []
        for index in range(len(_KEYS)):
            if index:
                self.expect(",")
            columns.append(self.field(name, case))
            self.expect(". clone ( )")
        self.expect(f") ) ; }} }} }} {output} }}")
        return tuple(order), predicate, tuple(columns)


def rust_to_python(source: str) -> str:
    """Parse both complete Rust bodies and emit import-free Python on validated row dictionaries."""
    _require(isinstance(source, str), "Rust source must be text")
    return _emit_python(_read_rust(source))


def _read_rust(source):
    rust = _Rust(source)
    quantifier, survivor = rust.survivor()
    order, failure, columns = rust.failures()
    _require(rust.pos == len(rust.tokens), "trailing Rust source")
    return _Filters(quantifier, survivor, order, failure, columns)


def _emit_python(filters):
    sequence = {"name": "candidates", "case": "validation"}
    loops = " ".join(f"for {role} in {sequence[role]}" for role in filters.order)
    row = ", ".join(f"{key!r}: {_PYTHON[field]}" for key, field in zip(_KEYS, filters.columns))
    return f"""def _survivors(hypotheses, cases):
    return [name for name in hypotheses
            if {filters.quantifier}({filters.survivor.render(_PYTHON)} for case in cases)]


def failures(candidates, validation):
    return [{{{row}}}
            {loops} if {filters.failure.render(_PYTHON)}]
"""
# ratios: loc_comments=179:116 imports_exports=4:3 calls_definitions=162:30
