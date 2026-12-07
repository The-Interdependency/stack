# ratios: loc_comments=223:11 imports_exports=5:2 calls_definitions=115:20
"""Typed Rust decisions with ordered guards and pairs of static string results.

The caller supplies the target's usize width. Every reference addresses a
parameter declaration in this function. Complete admission precedes evaluation.
"""
from dataclasses import dataclass
import re

from uchc_halving import closed_record, construct_sequence, construct_text

from .bindings import _BIDI, _KEYWORDS, _PRELUDE_VARIANTS
from .translation import trivia_end


# A deliberately small Rust 2021 token grammar. Consume integral suffixes as
# part of the token so an unadmitted suffix cannot become an adjacent name.
_NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
_STRING = r'"[\x20-\x21\x23-\x5b\x5d-\x7e]*"'
_TOKEN = re.compile(
    rf"{_STRING}|'static(?![A-Za-z_0-9])|{_NAME.pattern}"
    r"|[0-9][A-Za-z_0-9]*|->|==|[{}():,>&]"
)
_TYPE = "&'static str"


@dataclass
class _Token:
    text: str
    origins: list


def _tokens(units):
    text = "".join(chr(scalar) for scalar, _, _ in units)
    pos = 0
    while pos < len(text):
        end = trivia_end(text, pos)
        if end != pos:
            if text[pos] == "/" and _BIDI.intersection(text[pos:end]):
                raise ValueError("directional control in Rust comment")
        else:
            match = _TOKEN.match(text, pos)
            if match is None:
                raise ValueError(f"outside Rust decision profile at physical scalar {units[pos][1]}")
            end = match.end()
            yield _Token(match.group(), [[start, stop] for _, start, stop in units[pos:end]])
        pos = end


@dataclass
class _Closed:
    start: int
    end: int
    frame: object


class _Decision:
    def __init__(self, units, source_id, width):
        self.tokens = list(_tokens(units))
        self.pos = 0
        self.id = source_id
        self.width = width
        self.maximum = (1 << width) - 1
        self.frames = {}
        self.parameters = []
        self.bindings = {}

    def peek(self):
        return self.tokens[self.pos].text if self.pos < len(self.tokens) else None

    def refuse(self, message):
        raise ValueError(f"Rust decision token {self.pos}: {message}")

    def take(self, expected):
        if self.peek() != expected or expected is None:
            self.refuse(f"expected {expected}")
        self.pos += 1
        return self.pos - 1

    def name(self):
        word = self.peek() or ""
        if not _NAME.fullmatch(word) or word in _KEYWORDS:
            self.refuse("expected an ASCII identifier")
        return word, self.take(word)

    def leaves(self, start, end):
        for token in self.tokens[start:end]:
            if token.text not in self.frames:
                self.frames[token.text] = construct_text(token.text, source=f"rust2021:token:{token.text}")
            yield self.frames[token.text]

    def close(self, kind, start, children=()):
        """Partition this span into ordered token leaves and completed child frames."""
        parts = []
        cursor = start
        for child in children:
            if not cursor <= child.start < child.end <= self.pos:
                raise AssertionError("overlapping Rust decision frames")
            parts.extend(self.leaves(cursor, child.start))
            parts.append(child.frame)
            cursor = child.end
        parts.extend(self.leaves(cursor, self.pos))
        frame = construct_sequence(tuple(parts), source=f"{self.id}#{kind}[{start},{self.pos})")
        return _Closed(start, self.pos, frame)

    def parameter(self):
        start = self.pos
        name, declaration = self.name()
        # Bare prelude variants can resolve as patterns. This profile admits
        # only plain new parameter bindings.
        if name in _PRELUDE_VARIANTS or name in self.bindings:
            self.refuse(f"expected a distinct parameter binding, got {name}")
        self.take(":")
        self.take("usize")
        frame = self.close("parameter", start)
        self.bindings[name] = len(self.parameters)
        self.parameters.append({
            "name": name, "type": "usize", "declaration": declaration,
            "tokens": [start, self.pos], "frame": frame.frame.receipt,
        })
        return frame

    def static_str_type(self):
        start = self.pos
        for token in ("&", "'static", "str"):
            self.take(token)
        return self.close("type", start)

    def header(self):
        if self.peek() == "pub":
            self.take("pub")
        self.take("fn")
        name, _ = self.name()
        self.take("(")
        children = [self.parameter()]
        while self.peek() == ",":
            self.take(",")
            if self.peek() == ")":
                break
            children.append(self.parameter())
        self.take(")")
        self.take("->")
        start = self.take("(")
        first = self.static_str_type()
        self.take(",")
        second = self.static_str_type()
        if self.peek() == ",":
            self.take(",")
        self.take(")")
        children.append(self.close("return-type", start, (first, second)))
        return name, self.close("signature", 0, children)

    def guard(self):
        start = self.pos
        name, read = self.name()
        if name not in self.bindings:
            self.refuse(f"unbound guard operand {name}")
        operator = self.peek()
        if operator not in ("==", ">"):
            self.refuse("expected == or >")
        operator_at = self.take(operator)
        spelling = self.peek() or ""
        if not re.fullmatch("[0-9]+", spelling):
            self.refuse("expected a decimal usize literal")
        digits = spelling.lstrip("0") or "0"
        if len(digits) > len(str(self.maximum)) or int(digits) > self.maximum:
            self.refuse("literal outside target usize range")
        literal_at = self.take(spelling)
        index = self.bindings[name]
        frame = self.close("condition", start)
        return {
            "read": read, "parameter": index, "declaration": self.parameters[index]["declaration"],
            "operator": operator, "operator_token": operator_at, "literal": int(digits),
            "literal_token": literal_at, "tokens": [start, self.pos], "frame": frame.frame.receipt,
        }, frame

    def string(self):
        spelling = self.peek() or ""
        if not re.fullmatch(_STRING, spelling):
            self.refuse("expected a plain printable ASCII string literal")
        self.take(spelling)
        return spelling[1:-1]

    def result(self):
        start = self.take("{")
        pair = self.take("(")
        first = self.string()
        self.take(",")
        second = self.string()
        if self.peek() == ",":
            self.take(",")
        self.take(")")
        values = self.close("tuple", pair)
        self.take("}")
        return [first, second], self.close("branch-body", start, (values,))

    def run(self):
        name, header = self.header()
        start = self.take("{")
        branches = []
        branch_frames = []
        conditional = True
        while True:
            begin = self.pos
            if branches:
                self.take("else")
                conditional = self.peek() == "if"
            guard = None
            children = []
            if conditional:
                self.take("if")
                guard, condition = self.guard()
                children.append(condition)
            result, block = self.result()
            children.append(block)
            branch = self.close("branch", begin, children)
            branches.append({
                "guard": guard, "result": result, "scope": [block.start, block.end],
                "tokens": [begin, self.pos], "frame": branch.frame.receipt,
            })
            branch_frames.append(branch)
            if not conditional:
                break
        self.take("}")
        if self.peek() is not None:
            self.refuse("expected exactly one complete function")
        body = self.close("body", start, branch_frames)
        function = self.close("fn", 0, (header, body))
        return {
            "profile": "rust2021.usize-decision/1", "name": name, "usize_bits": self.width,
            "parameters": self.parameters, "return_type": [_TYPE, _TYPE], "branches": branches,
            "token_spans": [token.origins for token in self.tokens], "closed": closed_record(function.frame),
        }


def build_decision(units, source_id, usize_bits):
    """Admit a single ordered decision on positional unsigned inputs at a supplied target width."""
    if type(usize_bits) is not int or usize_bits not in (16, 32, 64):
        raise ValueError("decision profile requires a target usize width of 16, 32 or 64 bits")
    return _Decision(units, source_id, usize_bits).run()


def run_decision(profile, arguments):
    """Evaluate an already replay-verified decision. Tuple order follows Rust source order."""
    if type(arguments) not in (list, tuple) or len(arguments) != len(profile["parameters"]):
        raise ValueError("argument arity differs from the Rust decision signature")
    limit = 1 << profile["usize_bits"]
    for index, value in enumerate(arguments):
        if type(value) is not int or not 0 <= value < limit:
            raise ValueError(f"argument {index} outside the target usize domain")
    for branch in profile["branches"]:
        guard = branch["guard"]
        if guard is None:
            return tuple(branch["result"])
        left = arguments[guard["parameter"]]
        right = guard["literal"]
        if guard["operator"] == "==":
            matched = left == right
        elif guard["operator"] == ">":
            matched = left > right
        else:
            raise ValueError("unknown Rust decision comparison")
        if matched:
            return tuple(branch["result"])
    raise ValueError("Rust decision has no terminal else")
# ratios: loc_comments=223:11 imports_exports=5:2 calls_definitions=115:20
