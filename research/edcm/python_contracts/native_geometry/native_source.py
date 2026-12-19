"""Bounded Python grammar constructed directly from retained native source rays.

No source spelling is recovered and no host compiler, AST or text tokenizer
supplies a grammar decision. Terminals match exact relative glyph turns. Source-bearing
expressions, statements and bodies retain half-open source-occurrence spans;
collection scaffolding is retained under those source-bound native nodes.
This is the stated Python subset, not an unrestricted Python implementation.
"""
# === MODULE_BUILD ===
# id: native_python_source_grammar
# module_name: native_source
# module_kind: engine
# summary: construct bounded Python grammar from exact native scalar occurrences
# owner: Stack EDCM native source-execution research
# public_surface: SourceError, construct_program
# internal_surface: Token, Source, Parser, _validate_profile
# tests: native_geometry.qualify and independent grammar refusals
# rollout: explicit source-execution candidate
# rollback: omit candidate grammar
# auth_boundary: source admission only; capabilities belong to native runtime
# storage_boundary: none
# network_boundary: none
# user_data_boundary: caller-supplied native source
# admin_only: false
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: source_grammar_geometric_terminals
# given: a native direct scalar source frame
# then: relative glyph turns and exact ordinal attachments determine every admitted terminal without decoded source or compiler objects
# id: source_grammar_occurrence_binding
# given: admitted native source syntax
# then: source-bearing expressions, statements and bodies retain exact half-open source occurrence spans alongside the complete original source construction
# === END CONTRACTS ===
from dataclasses import dataclass


class SourceError(ValueError):
    pass


@dataclass(frozen=True)
class Token:
    kind: str
    start: int
    end: int
    value: object = None


class Source:
    def __init__(self, scorer, frame):
        self.scorer, self.native, self.frame = scorer, scorer.native, frame
        n = self.native
        if not isinstance(frame, n.DiskStack) or any(not isinstance(p, n.Scalar) for p in frame.participants):
            raise SourceError('direct native scalar source required')
        self.glyphs = frame.participants
        turns = []
        before = n.Direction()
        for i, (ray, glyph) in enumerate(zip(frame.rays, self.glyphs, strict=True)):
            local = ray.heading.compose(before.inverse())
            if (local.endpoints or local.turn != glyph.turn
                    or ray.radius != frame.radius / (1 << (len(self.glyphs)-i))):
                raise SourceError('source occurrence geometry differs from its native attachment')
            turns.append(local.turn)
            before = ray.heading
        self.turns = tuple(turns)
        forbidden = {n.Scalar('\0').turn, n.Scalar('\r').turn}
        if any(turn in forbidden for turn in self.turns):
            raise SourceError('NUL and CR source glyphs are outside this LF profile')
        self.terminals = {}
        self.first = {n.Scalar(c).turn for c in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_'}
        self.digits = {n.Scalar(c).turn for c in '0123456789'}
        self.later = self.first | self.digits
        words = ('False None True and as assert async await break class continue def del elif else '
                 'except finally for from global if import in is lambda nonlocal not or pass raise '
                 'return try while with yield __debug__').split()
        self.words = {self.pattern(w): w for w in words}

    def pattern(self, literal):
        if literal not in self.terminals:
            self.terminals[literal] = tuple(self.native.Scalar(c).turn for c in literal)
        return self.terminals[literal]

    def at(self, index, literal):
        pattern = self.pattern(literal)
        return self.turns[index:index+len(pattern)] == pattern

    def name(self, start, end):
        return self.native.stack(None, self.glyphs[start:end])

    def scan(self, start=0, end=None, *, expression=False):
        end = len(self.turns) if end is None else end
        i, levels, indents, beginning = start, [], [0], not expression
        tokens = []
        while i < end:
            if beginning and not levels:
                base = i
                while i < end and self.at(i, ' '):
                    i += 1
                if i < end and self.at(i, '\t'):
                    raise SourceError('TAB indentation is outside this source profile')
                if i == end:
                    break
                if not self.at(i, '\n') and not self.at(i, '#'):
                    indent = i-base
                    if indent > indents[-1]:
                        indents.append(indent)
                        tokens.append(Token('INDENT', base, i))
                    else:
                        while indent < indents[-1]:
                            indents.pop()
                            tokens.append(Token('DEDENT', base, i))
                        if indent != indents[-1]:
                            raise SourceError('indent does not meet an enclosing native line boundary')
                beginning = False
            if self.at(i, ' '):
                i += 1
                continue
            if self.at(i, '\t') or self.at(i, '\r') or self.at(i, '\\'):
                raise SourceError('TAB, CR and explicit line continuation are outside this profile')
            if self.at(i, '#'):
                while i < end and not self.at(i, '\n'):
                    i += 1
                continue
            if self.at(i, '\n'):
                if not levels and not expression and tokens and tokens[-1].kind not in ('NEWLINE', 'INDENT', 'DEDENT'):
                    tokens.append(Token('NEWLINE', i, i+1))
                i += 1
                beginning = not expression and not levels
                continue
            first = i
            formatted = (self.at(i, 'f') or self.at(i, 'F')) and (
                self.at(i+1, '"') or self.at(i+1, "'"))
            if formatted or self.at(i, '"') or self.at(i, "'"):
                if formatted:
                    i += 1
                value, i = self.string(i, end, formatted)
                tokens.append(Token('FSTRING' if formatted else 'STRING', first, i, value))
                continue
            if self.turns[i] in self.first:
                i += 1
                while i < end and self.turns[i] in self.later:
                    i += 1
                kind = self.words.get(self.turns[first:i], 'NAME')
                tokens.append(Token(kind, first, i, self.name(first, i)))
                continue
            if self.turns[i] in self.digits:
                i += 1
                while i < end and self.turns[i] in self.digits:
                    i += 1
                if i-first > 1 and self.at(first, '0'):
                    raise SourceError('leading-zero integer syntax outside this profile')
                tokens.append(Token('INTEGER', first, i, self.glyphs[first:i]))
                continue
            matched = False
            for mark in ('==', '!=', '<=', '>=', '//', '**', '->', '+=', '-=',
                         '(', ')', '[', ']', '{', '}', ':', ',', '.', '=', '+', '-', '*', '/', '%', '<', '>', ';'):
                if self.at(i, mark):
                    i += len(mark)
                    if mark in ('(', '[', '{'):
                        levels.append(mark)
                    elif mark in (')', ']', '}'):
                        if not levels or levels.pop() != {')':'(', ']':'[', '}':'{'}[mark]:
                            raise SourceError('unmatched native delimiter')
                    tokens.append(Token(mark, first, i))
                    matched = True
                    break
            if not matched:
                raise SourceError('unadmitted source glyph at occurrence '+str(i))
        if levels:
            raise SourceError('unclosed native delimiter')
        if not expression and tokens and tokens[-1].kind != 'NEWLINE':
            tokens.append(Token('NEWLINE', end, end))
        while len(indents) > 1:
            indents.pop()
            tokens.append(Token('DEDENT', end, end))
        tokens.append(Token('EOF', end, end))
        return tokens

    def string(self, index, end, formatted):
        quote = '"' if self.at(index, '"') else "'"
        triple = self.at(index, quote*3)
        delimiter = quote*(3 if triple else 1)
        i = index+len(delimiter)
        parts, glyphs = [], []
        text_start = i
        escapes = {'n':'\n', 'r':'\r', 't':'\t', '\\':'\\', "'":"'", '"':'"'}
        while i < end:
            if self.at(i, delimiter):
                if formatted:
                    if glyphs:
                        parts.append(('text', text_start, i, tuple(glyphs)))
                    return tuple(parts), i+len(delimiter)
                return tuple(glyphs), i+len(delimiter)
            if self.at(i, '\n') and not triple:
                raise SourceError('physical newline in single-quoted literal')
            if self.at(i, '\\'):
                matched = False
                for escaped, value in escapes.items():
                    if self.at(i+1, escaped):
                        glyphs.append(self.native.Scalar(value))
                        i += 2
                        matched = True
                        break
                if not matched:
                    raise SourceError('unadmitted string escape')
                continue
            if formatted and self.at(i, '{{'):
                glyphs.append(self.native.Scalar('{'))
                i += 2
                continue
            if formatted and self.at(i, '}}'):
                glyphs.append(self.native.Scalar('}'))
                i += 2
                continue
            if formatted and self.at(i, '{'):
                if glyphs:
                    parts.append(('text', text_start, i, tuple(glyphs)))
                    glyphs = []
                begin = i+1
                i = begin
                nested = 0
                while i < end:
                    if self.at(i, '"') or self.at(i, "'"):
                        _, i = self.string(i, end, False)
                        continue
                    if self.at(i, '{'):
                        nested += 1
                    if self.at(i, '}'):
                        if not nested:
                            break
                        nested -= 1
                    i += 1
                if i == end:
                    raise SourceError('unclosed formatted-string expression')
                parts.append(('expr', begin, i, None))
                i += 1
                text_start = i
                continue
            if formatted and self.at(i, '}'):
                raise SourceError('unmatched formatted-string brace')
            glyphs.append(self.glyphs[i])
            i += 1
        raise SourceError('unclosed native string literal')


class Parser:
    def __init__(self, scorer, source, tokens, values, attachments):
        self.s, self.source, self.tokens, self.v = scorer, source, tokens, values
        self.attachments = attachments
        self.i = 0
        self.function_depth = 0

    @property
    def token(self):
        return self.tokens[self.i]

    def is_(self, *kinds):
        return self.token.kind in kinds

    def take(self, kind=None):
        token = self.token
        if kind is not None and token.kind != kind:
            raise SourceError('expected '+kind+' at source occurrence '+str(token.start)+'; found '+token.kind)
        self.i += 1
        return token

    def node(self, kind, parts, start, end=None):
        end = self.tokens[self.i-1].end if end is None and self.i else end
        if end is None:
            end = start
        result = self.s.seq(kind, parts)
        self.attachments.append(self.s.seq('source-attachment', (
            result, self.s.seq('source-span', (self.v.integer(start), self.v.integer(end))))))
        return result

    def plain(self, kind, parts=()):
        return self.s.seq(kind, parts)

    def literal(self, value, start, end=None):
        return self.node('literal', (value,), start, end)

    def body(self, end='EOF'):
        start = self.token.start
        statements = []
        while not self.is_(end, 'EOF'):
            if self.is_('NEWLINE'):
                self.take()
                continue
            statements.append(self.statement())
        return self.node('body', statements, start)

    def suite(self):
        self.take(':')
        self.take('NEWLINE')
        self.take('INDENT')
        result = self.body('DEDENT')
        self.take('DEDENT')
        return result

    def statement(self):
        start = self.token.start
        if self.is_('def'):
            if self.function_depth:
                raise SourceError('nested function declarations are outside this source profile')
            self.take()
            name = self.take('NAME').value
            self.take('(')
            parameters, defaults = [], []
            while not self.is_(')'):
                parameter = self.take('NAME').value
                if any(self.s.equal(parameter, old) for old in parameters):
                    raise SourceError('duplicate native parameter name')
                parameters.append(parameter)
                if self.is_('='):
                    self.take()
                    defaults.append(self.expression())
                elif defaults:
                    raise SourceError('required parameter follows a default')
                if not self.is_(','):
                    break
                self.take()
            self.take(')')
            self.function_depth += 1
            try:
                body = self.suite()
            finally:
                self.function_depth -= 1
            return self.node('function', (name,self.plain('parameters',parameters),self.plain('defaults',defaults),body),start)
        if self.is_('if'):
            return self.if_statement()
        if self.is_('for'):
            self.take()
            target = self.target()
            self.take('in')
            iterable = self.expression()
            body = self.suite()
            other = self.plain('body')
            if self.is_('else'):
                self.take()
                other = self.suite()
            return self.node('for',(target,iterable,body,other),start)
        if self.is_('try'):
            self.take()
            body = self.suite()
            handlers = []
            bare_handler = False
            while self.is_('except'):
                if bare_handler:
                    raise SourceError('bare except must be the final handler')
                hs = self.take().start
                bare_handler = self.is_(':')
                kind = self.node('bare_handler', (), hs) if bare_handler else self.expression()
                name = self.plain('unnamed')
                if self.is_('as'):
                    self.take()
                    name = self.take('NAME').value
                handler_body = self.suite()
                handlers.append(self.node('handler',(kind,name,handler_body),hs))
            other, final = self.plain('body'), self.plain('body')
            if self.is_('else'):
                if not handlers:
                    raise SourceError('try else requires an except handler')
                self.take()
                other = self.suite()
            if self.is_('finally'):
                self.take()
                final = self.suite()
            if not handlers and not self.s.children(final):
                raise SourceError('try needs a handler or finally suite')
            return self.node('try',(body,self.plain('handlers',handlers),other,final),start)
        if self.is_('import','from'):
            from_ = self.take().kind == 'from'
            module = None
            if from_:
                module = self.take('NAME').value
                self.take('import')
            aliases = []
            while True:
                name = self.take('NAME').value
                alias = self.plain('unnamed')
                if self.is_('as'):
                    self.take()
                    alias = self.take('NAME').value
                aliases.append(self.plain('alias',(name,alias)))
                if not self.is_(','):
                    break
                self.take()
            self.take('NEWLINE')
            return self.node('from_import',(module,self.plain('aliases',aliases)),start) if from_ else self.node('import',aliases,start)
        if self.is_('return','raise'):
            kind = self.take().kind
            if kind == 'return' and not self.function_depth:
                raise SourceError('return requires a function body')
            if kind == 'raise' and self.is_('NEWLINE'):
                raise SourceError('bare raise is outside native source profile')
            value = self.literal(self.v.none(),start) if self.is_('NEWLINE') else self.expr_list()
            self.take('NEWLINE')
            return self.node(kind,(value,),start)
        if self.is_('pass'):
            self.take()
            self.take('NEWLINE')
            return self.node('pass',(),start)
        value = self.expr_list()
        if self.is_('='):
            targets = [value]
            while self.is_('='):
                self.take()
                value = self.expr_list()
                if self.is_('='):
                    targets.append(value)
            for target in targets:
                self.check_target(target)
            result = self.node('assign',(self.plain('targets',targets),value),start)
        else:
            result = self.node('expr',(value,),start)
        self.take('NEWLINE')
        return result

    def if_statement(self):
        start = self.take().start
        test = self.expression()
        body = self.suite()
        other = self.plain('body')
        if self.is_('elif'):
            other = self.plain('body',(self.if_statement(),))
        elif self.is_('else'):
            self.take()
            other = self.suite()
        return self.node('if',(test,body,other),start)

    def check_target(self, target):
        marker = target.participants[0].interior
        if any(self.s.equal(marker,self.s.text(k)) for k in ('name','subscript')):
            return
        if self.s.equal(marker,self.s.text('tuple')):
            for child in self.s.children(target):
                self.check_target(child)
            return
        raise SourceError('unadmitted assignment target')

    def target(self):
        start = self.token.start
        names = [self.node('name',(self.take('NAME').value,),start)]
        while self.is_(','):
            self.take()
            ns = self.token.start
            names.append(self.node('name',(self.take('NAME').value,),ns))
        return names[0] if len(names)==1 else self.node('tuple',names,start)

    def expr_list(self):
        start = self.token.start
        values = [self.expression()]
        if not self.is_(','):
            return values[0]
        while self.is_(','):
            self.take()
            if self.is_('NEWLINE',')',']','}',':','='):
                break
            values.append(self.expression())
        return self.node('tuple',values,start)

    def expression(self):
        start = self.token.start
        yes = self.disjunction()
        if self.is_('if'):
            self.take()
            test = self.disjunction()
            self.take('else')
            no = self.expression()
            return self.node('ifexpr',(test,yes,no),start)
        return yes

    def disjunction(self):
        start = self.token.start
        values = [self.conjunction()]
        while self.is_('or'):
            self.take()
            values.append(self.conjunction())
        return values[0] if len(values)==1 else self.node('or',values,start)

    def conjunction(self):
        start = self.token.start
        values = [self.negation()]
        while self.is_('and'):
            self.take()
            values.append(self.negation())
        return values[0] if len(values)==1 else self.node('and',values,start)

    def negation(self):
        if self.is_('not'):
            start = self.take().start
            return self.node('unary_not',(self.negation(),),start)
        return self.comparison()

    def comparison(self):
        start = self.token.start
        values = [self.addition()]
        ops = {'==':'eq','!=':'ne','<':'lt','<=':'le','>':'gt','>=':'ge','in':'in'}
        while self.is_(*ops,'not'):
            token = self.take()
            if token.kind=='not':
                self.take('in')
                kind='notin'
            else:
                kind=ops[token.kind]
            values.append(self.node(kind,(self.addition(),),token.start))
        return values[0] if len(values)==1 else self.node('compare',values,start)

    def addition(self):
        start = self.token.start
        value = self.product()
        while self.is_('+','-'):
            kind = 'add' if self.take().kind=='+' else 'subtract'
            value=self.node(kind,(value,self.product()),start)
        return value

    def product(self):
        start=self.token.start
        value=self.unary()
        while self.is_('*','//','%'):
            kind={'*':'multiply','//':'floor_divide','%':'modulo'}[self.take().kind]
            value=self.node(kind,(value,self.unary()),start)
        return value

    def unary(self):
        if self.is_('+','-'):
            token=self.take()
            kind={'+':'positive','-':'negative'}[token.kind]
            return self.node(kind,(self.unary(),),token.start)
        return self.postfix()

    def star_expression(self):
        if self.is_('*'):
            token = self.take()
            return self.node('starred', (self.addition(),), token.start)
        return self.expression()

    def is_starred(self, value):
        return self.s.equal(value.participants[0].interior, self.s.text('starred'))

    def postfix(self):
        start=self.token.start
        value=self.atom()
        while True:
            if self.is_('.'):
                self.take()
                value=self.node('attribute',(value,self.take('NAME').value),start)
            elif self.is_('['):
                self.take()
                key=self.expr_list()
                self.take(']')
                value=self.node('subscript',(value,key),start)
            elif self.is_('('):
                self.take()
                args,kwargs=[],[]
                keyword_names=[]
                while not self.is_(')'):
                    if self.is_('NAME') and self.tokens[self.i+1].kind=='=':
                        name=self.take().value
                        if any(self.s.equal(name, old) for old in keyword_names):
                            raise SourceError('duplicate native keyword argument')
                        keyword_names.append(name)
                        self.take('=')
                        kwargs.append(self.plain('kw',(name,self.expression())))
                    else:
                        if kwargs:
                            raise SourceError('positional argument after keyword')
                        arg=self.star_expression()
                        if self.is_('for'):
                            if args or kwargs or self.is_starred(arg):
                                raise SourceError('unparenthesized generator must be the sole argument')
                            arg=self.node('generator',(arg,self.generators()),start)
                            if not self.is_(')'):
                                raise SourceError('unparenthesized generator must be the sole argument')
                        args.append(arg)
                    if not self.is_(','):
                        break
                    self.take()
                self.take(')')
                value=self.node('call',(value,self.plain('args',args),self.plain('kwargs',kwargs)),start)
            else:
                return value

    def generators(self):
        clauses=[]
        while self.is_('for'):
            start=self.take().start
            target=self.target()
            self.take('in')
            iterable=self.disjunction()
            filters=[]
            while self.is_('if'):
                self.take()
                filters.append(self.disjunction())
            clauses.append(self.node('for_clause',(target,iterable,self.plain('filters',filters)),start))
        return self.plain('generators',clauses)

    def atom(self):
        token=self.take()
        start=token.start
        if token.kind=='NAME':
            return self.node('name',(token.value,),start)
        if token.kind=='INTEGER':
            return self.literal(self.v.integer_from_digits(token.value),start)
        if token.kind in ('True','False','None'):
            value=self.v.none() if token.kind=='None' else self.v.boolean(token.kind=='True')
            return self.literal(value,start)
        if token.kind=='STRING':
            glyphs=token.value
            while self.is_('STRING'):
                glyphs+=self.take().value
            return self.literal(self.v.string_glyphs(glyphs),start)
        if token.kind=='FSTRING':
            parts=[]
            for kind,a,b,payload in token.value:
                if kind=='text':
                    parts.append(self.literal(self.v.string_glyphs(payload),a,b))
                else:
                    child=Parser(self.s,self.source,self.source.scan(a,b,expression=True),self.v,self.attachments)
                    expression=child.expression()
                    child.take('EOF')
                    parts.append(self.node('format',(expression,),a,b))
            return self.node('fstring',parts,start,token.end)
        if token.kind=='(':
            if self.is_(')'):
                self.take()
                return self.node('tuple',(),start)
            value=self.star_expression()
            if self.is_('for'):
                if self.is_starred(value):
                    raise SourceError('starred generator element is outside this profile')
                value=self.node('generator',(value,self.generators()),start)
            elif self.is_(','):
                values=[value]
                while self.is_(','):
                    self.take()
                    if self.is_(')'):
                        break
                    values.append(self.star_expression())
                value=self.node('tuple',values,start,self.token.end)
            elif self.is_starred(value):
                raise SourceError('starred parentheses require a tuple comma')
            self.take(')')
            return value
        if token.kind=='[':
            if self.is_(']'):
                self.take()
                return self.node('list',(),start)
            first=self.star_expression()
            if self.is_('for'):
                if self.is_starred(first):
                    raise SourceError('starred comprehension element is outside this profile')
                generators=self.generators()
                result=self.node('listcomp',(first,generators),start,self.token.end)
            else:
                values=[first]
                while self.is_(','):
                    self.take()
                    if self.is_(']'):
                        break
                    values.append(self.star_expression())
                result=self.node('list',values,start,self.token.end)
            self.take(']')
            return result
        if token.kind=='{':
            if self.is_('}'):
                self.take()
                return self.node('dict',(),start)
            key=self.expression()
            self.take(':')
            value=self.expression()
            if self.is_('for'):
                generators=self.generators()
                result=self.node('dictcomp',(key,value,generators),start,self.token.end)
            else:
                entries=[self.plain('entry',(key,value))]
                while self.is_(','):
                    self.take()
                    if self.is_('}'):
                        break
                    key=self.expression()
                    self.take(':')
                    entries.append(self.plain('entry',(key,self.expression())))
                result=self.node('dict',entries,start,self.token.end)
            self.take('}')
            return result
        raise SourceError('unadmitted expression '+token.kind+' at occurrence '+str(start))


def _validate_profile(scorer, module):
    """Check bounded execution contexts using native grammar relations only."""
    native = scorer.native
    markers = {kind: scorer.text(kind) for kind in (
        'literal', 'call', 'name', 'generator', 'assign', 'tuple', 'for',
        'for_clause', 'function', 'handler', 'import', 'from_import', 'unnamed')}
    consumers = tuple(scorer.text(name) for name in ('any', 'all', 'tuple', 'list', 'set'))

    def marked(node, kind):
        return scorer.equal(node.participants[0].interior, markers[kind])

    def check_binding(name):
        if any(scorer.equal(name, consumer) for consumer in consumers):
            raise SourceError('binding any/all/tuple/list/set is outside this source profile')

    def check_target(target):
        if marked(target, 'name'):
            check_binding(scorer.children(target)[0])
        elif marked(target, 'tuple'):
            for child in scorer.children(target):
                check_target(child)

    def visit(node, generator_allowed=False):
        if not node.participants or not isinstance(node.participants[0], native.Closed):
            return
        if marked(node, 'literal'):
            return
        parts = scorer.children(node)
        if marked(node, 'assign'):
            for target in scorer.children(parts[0]):
                check_target(target)
        elif marked(node, 'for') or marked(node, 'for_clause'):
            check_target(parts[0])
        elif marked(node, 'function'):
            check_binding(parts[0])
            for name in scorer.children(parts[1]):
                check_binding(name)
        elif marked(node, 'handler'):
            check_binding(parts[1])
        elif marked(node, 'import') or marked(node, 'from_import'):
            aliases = parts if marked(node, 'import') else scorer.children(parts[1])
            for alias in aliases:
                name, rename = scorer.children(alias)
                unnamed = (isinstance(rename.participants[0], native.Closed)
                           and marked(rename, 'unnamed'))
                check_binding(name if unnamed else rename)
        if marked(node, 'generator') and not generator_allowed:
            raise SourceError('generator requires immediate sole-argument any/all/tuple/list/set consumption')
        if marked(node, 'call'):
            target, args, kwargs = parts
            positional = scorer.children(args)
            permitted = (marked(target, 'name') and len(positional) == 1
                         and not scorer.children(kwargs)
                         and any(scorer.equal(scorer.children(target)[0], name) for name in consumers))
            visit(target)
            for arg in positional:
                visit(arg, permitted)
            visit(kwargs)
            return
        for part in parts:
            visit(part)

    visit(module)


def construct_program(scorer, native_source_frame, *, value_limits=None):
    """Construct the admitted source grammar and exact occurrence attachments."""
    from .native_values import NativeValueError
    try:
        return _construct_program(scorer, native_source_frame, value_limits=value_limits)
    except NativeValueError as error:
        raise SourceError(str(error)) from error
    except RecursionError as error:
        raise SourceError('native source nesting exceeds constructor availability') from error
    except MemoryError as error:
        raise SourceError('native source exceeds constructor memory availability') from error


def _construct_program(scorer, native_source_frame, *, value_limits=None):
    from .native_values import NativeValues
    values=NativeValues(scorer, **({} if value_limits is None else value_limits))
    source=Source(scorer,native_source_frame)
    attachments=[]
    parser=Parser(scorer,source,source.scan(),values,attachments)
    body=parser.body()
    parser.take('EOF')
    module=scorer.seq('module',scorer.children(body,'body'))
    _validate_profile(scorer, module)
    return scorer.seq('program',(native_source_frame,module,
                                 scorer.seq('source-attachments',attachments)))
