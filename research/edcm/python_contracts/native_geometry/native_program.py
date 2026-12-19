"""Source-sensitive execution over UCNS syntax, bindings, heap and value frames.

The source constructor consumes scalar ray turns. This reducer dispatches on
native node congruence and carries all language data in native frames. The only
ordinary-value crossings are the declared process/JSON/codec/argparse adapters
and final observation. No target text, AST or host callable is executed.
"""
# === MODULE_BUILD ===
# id: native_execution_reducer
# module_name: python_contracts.native_geometry.native_program
# module_kind: engine
# summary: native syntax-driven scope, heap and control reduction
# owner: Stack EDCM native source-execution research
# public_surface: Machine, Execution, NativeProgramRefusal, execute_native_program
# internal_surface: implementation helpers
# tests: native_geometry.qualify
# rollout: explicit native-geometry selector; legacy API remains available
# rollback: select historical interpreted lane
# auth_boundary: UCNS owns geometry; UCHC verifies producer; Stack owns scoped reduction
# storage_boundary: caller-owned qualification receipt only
# network_boundary: none
# user_data_boundary: explicit source and virtual process inputs
# admin_only: false
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: native_execution_reducer_construction
# given: a fully admitted native source program and declared process environment
# then: source-driven native state performs language semantics; only declared process/library operations cross adapters
# === END CONTRACTS ===

from dataclasses import dataclass

from .native_values import NativeValues, NativeValueError
from .native_source import construct_program, SourceError


class NativeProgramRefusal(ValueError):
    pass


class Transfer(BaseException):
    def __init__(self, packet):
        self.packet = packet


@dataclass(frozen=True)
class Execution:
    program: object
    state: object
    observation: dict


class Machine:
    """Bounded reducer; scheduling is host control, language state is native."""

    def __init__(self, scorer, environment, *, max_steps=200000):
        from ..program_runtime import ProgramRuntime
        self.s, self.v = scorer, NativeValues(scorer)
        self.scopes = [self.v.mapping()]
        self.heap = self.v.mapping()
        self.callbacks = self.v.mapping()
        self.next_object = self.v.integer(0)
        self.adapters = []             # opaque external capabilities only
        self.runtime = ProgramRuntime(environment, self.callback)
        self.steps, self.max_steps = 0, max_steps
        self.current = self.s.seq('start')
        self.control = self.s.seq('normal')
        self.active_exception = None
        self.bind(self.s.text('__name__'), self.v.string('__main__'))
        self.bind(self.s.text('__doc__'), self.v.none())
        self.builtins = ('isinstance', 'len', 'set', 'list', 'tuple', 'dict',
                         'str', 'int', 'bool', 'any', 'all', 'ValueError',
                         'TypeError', 'OSError', 'Exception', 'BaseException',
                         'SystemExit', 'KeyError', 'IndexError', 'RuntimeError')

    def checkpoint(self, node):
        self.steps += 1
        if self.steps > self.max_steps:
            raise NativeProgramRefusal('native reduction step budget exhausted')
        self.current = node

    def state(self):
        return self.s.seq('machine-state', (self.current, self.control,
                          self.s.seq('scopes', self.scopes), self.heap, self.callbacks))

    def tag(self, node, tag):
        return self.v.is_kind(node, tag)

    def parts(self, node):
        return self.s.children(node)

    def name_value(self, raw):
        # Retain source scalar geometry as one-character value frames.
        return self.v.string_glyphs(raw.participants)

    def bind(self, raw, value):
        self.scopes[-1] = self.v.mapping_set(self.scopes[-1], self.name_value(raw), value)

    def clear_handler_name(self, raw):
        if len(self.scopes) > 1:
            self.bind(raw, self.s.seq('unbound'))
        else:
            key = self.name_value(raw)
            self.scopes[-1] = self.v.mapping(self.parts(entry) for entry in self.parts(self.scopes[-1])
                                            if not self.v.equal(self.parts(entry)[0], key))

    def load(self, raw):
        key = self.name_value(raw)
        for scope in reversed(self.scopes):
            result = self.v.mapping_find(scope, key)
            if result is not None:
                if self.tag(result, 'unbound'):
                    self.fail('UnboundLocalError', self.v.add(self.v.string("cannot access local variable '"),
                              self.v.add(key, self.v.string("' where it is not associated with a value"))))
                return result
        for name in self.builtins:
            if self.s.equal(raw, self.s.text(name)):
                return self.s.seq('builtin', (raw,))
        self.fail('NameError', self.v.add(self.v.string("name '"),
                  self.v.add(key, self.v.string("' is not defined"))))

    def allocate(self, value):
        if not any(self.tag(value, k) for k in ('list', 'dict', 'set')):
            return value
        index = self.next_object
        self.next_object = self.v.add(index, self.v.integer(1))
        self.heap = self.v.mapping_set(self.heap, index, value)
        return self.s.seq('reference', (index,))

    def deref(self, value):
        if self.tag(value, 'reference'):
            result = self.v.mapping_find(self.heap, self.parts(value)[0])
            if result is None:
                raise NativeProgramRefusal('native heap reference is unbound')
            return result
        return value

    def replace(self, reference, value):
        if not self.tag(reference, 'reference'):
            self.fail('TypeError', self.v.string('immutable native receiver'))
        self.heap = self.v.mapping_set(self.heap, self.parts(reference)[0], value)

    def materialize(self, value, seen=()):
        if self.tag(value, 'reference'):
            key = self.parts(value)[0]
            if any(self.v.equal(key, old) for old in seen):
                raise NativeProgramRefusal('cyclic native value outside bounded tree profile')
            return self.materialize(self.deref(value), (*seen, key))
        for kind in ('list', 'tuple', 'set'):
            if self.tag(value, kind):
                return self.v.make(kind, (self.materialize(x, seen) for x in self.parts(value)))
        if self.tag(value, 'dict'):
            return self.v.mapping((self.materialize(self.parts(e)[0], seen),
                                   self.materialize(self.parts(e)[1], seen)) for e in self.parts(value))
        return value

    def admit_value(self, value):
        if type(value) in (list, tuple):
            result = self.v.make('list' if type(value) is list else 'tuple',
                                 (self.admit_value(x) for x in value))
            return self.allocate(result)
        if type(value) is dict:
            return self.allocate(self.v.mapping((self.admit_value(k), self.admit_value(v))
                                                for k, v in value.items()))
        return self.v.from_python(value)

    def truth(self, value):
        if self.tag(value, 'dict-values'):
            return self.v.truth(self.deref(self.parts(value)[0]))
        return self.v.truth(self.deref(value))

    def equal(self, a, b):
        return self.v.equal(self.materialize(a), self.materialize(b))

    def iterate(self, value):
        if self.tag(self.deref(value), 'set'):
            raise NativeProgramRefusal('unordered set traversal is outside native source profile')
        return self.v.iterate(self.deref(value))

    def lookup(self, value, key):
        return self.v.lookup(self.deref(value), self.materialize(key))

    def contains(self, value, key):
        return self.v.contains(self.materialize(value), self.materialize(key))

    def fail(self, kind, message, args=None):
        value = self.s.seq('exception', (self.s.text(kind), message,
                            self.v.make('tuple', (message,) if args is None else args)))
        self.control = self.s.seq('raised', (value,))
        raise Transfer(self.control)

    def adapter_value(self, value):
        from ..program_runtime import Capability
        if type(value) is Capability:
            index = self.v.integer(len(self.adapters))
            self.adapters.append(value)
            return self.s.seq('capability', (index,))
        return self.admit_value(value)

    def project_adapter(self, value):
        from ..program_runtime import FunctionRef
        if self.tag(value, 'capability'):
            key = self.parts(value)[0]
            # Capability inventory lookup is geometric, not decoded dispatch.
            count = self.v.integer(0)
            for handle in self.adapters:
                if self.v.equal(count, key):
                    return handle
                count = self.v.add(count, self.v.integer(1))
            raise NativeProgramRefusal('unknown native adapter capability')
        if self.tag(value, 'function'):
            key = self.format(self.v.length(self.callbacks))
            self.callbacks = self.v.mapping_set(self.callbacks, key, value)
            return FunctionRef(self.v.to_python(key))
        return self.v.to_python(self.materialize(value))

    def adapter(self, operation, *args):
        from ..program_runtime import PROGRAM_EXCEPTION_TYPES, ProgramExit
        from ..profile import Unsupported
        try:
            return self.adapter_value(operation(*args))
        except Unsupported:
            raise
        except ProgramExit as exc:
            self.fail('SystemExit', self.v.string(''), (self.admit_value(exc.code),))
        except Exception as exc:
            if type(exc) not in PROGRAM_EXCEPTION_TYPES:
                raise
            self.fail(type(exc).__name__, self.v.string(str(exc)),
                      (self.admit_value(x) for x in exc.args))

    def callback(self, reference, args):
        function = self.v.mapping_find(self.callbacks, self.v.string(reference.name))
        if function is None:
            raise NativeProgramRefusal('unknown native callback capability')
        return self.project_adapter(self.invoke(function, tuple(self.admit_value(x) for x in args), ()))

    def target(self, target, value):
        if self.tag(target, 'name'):
            self.bind(self.parts(target)[0], value)
        elif self.tag(target, 'tuple'):
            targets, values = self.parts(target), self.iterate(value)
            if len(targets) != len(values):
                self.fail('ValueError', self.v.string('unpacking length differs'))
            for lhs, rhs in zip(targets, values):
                self.target(lhs, rhs)
        elif self.tag(target, 'subscript'):
            receiver, key = (self.expr(x) for x in self.parts(target))
            mapping = self.deref(receiver)
            if not self.tag(mapping, 'dict'):
                raise NativeProgramRefusal('only dictionary subscript assignment is in this source profile')
            self.replace(receiver, self.v.mapping_set(mapping, self.materialize(key), value))
        else:
            raise NativeProgramRefusal('native assignment target outside profile')

    def format(self, value):
        value = self.deref(value)
        if self.tag(value, 'str'):
            return value
        if self.tag(value, 'exception'):
            return self.parts(value)[1]
        if self.tag(value, 'none'):
            return self.v.string('None')
        if self.tag(value, 'true') or self.tag(value, 'false'):
            return self.v.string('True' if self.tag(value, 'true') else 'False')
        if self.tag(value, 'integer'):
            # Decimal output through native repeated division by ten.
            negative, bits = self.v._parts(value)
            count = self.v.negate(value) if negative else value
            digits = []
            ten = self.v.integer(10)
            while self.v.truth(count):
                quotient, remainder = self.divide(count, ten)
                digits.append(next(self.v.string(str(i)) for i in range(10)
                                   if self.v.equal(remainder, self.v.integer(i))))
                count = quotient
            result = self.v.string('-' if negative else '')
            for digit in reversed(digits or [self.v.string('0')]):
                result = self.v.add(result, digit)
            return result
        raise NativeProgramRefusal('format conversion outside native source profile')

    def divide(self, a, b):
        if not self.v.truth(b):
            self.fail('ZeroDivisionError', self.v.string('integer division or modulo by zero'))
        na, aa = self.v._parts(a)
        nb, bb = self.v._parts(b)
        remainder, qbits = self.v.integer(0), []
        divisor = self.v._bits(bb)
        for bit in aa:
            _, old = self.v._parts(remainder)
            remainder = self.v._bits((*old, bit))
            take = self.v.compare_integer(remainder, divisor) >= 0
            qbits.append(self.v.one if take else self.v.zero)
            if take:
                remainder = self.v.add(remainder, self.v.negate(divisor))
        quotient = self.v._bits(qbits, na != nb)
        if na != nb and self.v.truth(remainder):
            quotient = self.v.add(quotient, self.v.integer(-1))
            remainder = self.v.add(divisor, self.v.negate(remainder))
        return quotient, self.v.negate(remainder) if nb else remainder

    def expr(self, node):
        try:
            return self._expr(node)
        except NativeValueError as error:
            raise NativeProgramRefusal(str(error)) from error
        except (KeyError, IndexError, TypeError, ZeroDivisionError) as error:
            # Operations in the native value algebra signal these finite
            # language errors. Their payload crosses only the error adapter;
            # subsequent except selection is native type-frame congruence.
            self.fail(type(error).__name__, self.v.string(str(error)))

    def _expr(self, node):
        self.checkpoint(node)
        p = self.parts(node)
        if self.tag(node, 'literal'):
            return p[0]
        if self.tag(node, 'name'):
            return self.load(p[0])
        if self.tag(node, 'attribute'):
            value = self.expr(p[0])
            raw = p[1]
            for name in ('get', 'values', 'append', 'strip'):
                if self.s.equal(raw, self.s.text(name)):
                    return self.s.seq('method', (value, raw))
            return self.adapter(self.runtime.attribute, self.project_adapter(value), self.s.spell(raw))
        if self.tag(node, 'subscript'):
            return self.lookup(self.expr(p[0]), self.expr(p[1]))
        if self.tag(node, 'call'):
            target = self.expr(p[0])
            args = self.expand(self.parts(p[1]))
            kwargs = tuple((self.parts(kw)[0], self.expr(self.parts(kw)[1])) for kw in self.parts(p[2]))
            return self.invoke(target, args, kwargs)
        for kind in ('list', 'tuple'):
            if self.tag(node, kind):
                return self.allocate(self.v.make(kind, self.expand(p)))
        if self.tag(node, 'dict'):
            return self.allocate(self.v.mapping((self.materialize(self.expr(self.parts(e)[0])),
                                                  self.expr(self.parts(e)[1])) for e in p))
        if self.tag(node, 'unary_not'):
            return self.v.boolean(not self.truth(self.expr(p[0])))
        if self.tag(node, 'positive') or self.tag(node, 'negative'):
            value = self.deref(self.expr(p[0]))
            negative, bits = self.v._parts(value)
            return self.v.negate(value) if self.tag(node, 'negative') else self.v._bits(bits, negative)
        for kind in ('and', 'or'):
            if self.tag(node, kind):
                result = self.v.none()
                for child in p:
                    result = self.expr(child)
                    if self.truth(result) == (kind == 'or'):
                        break
                return result
        if self.tag(node, 'compare'):
            left = self.expr(p[0])
            for operation in p[1:]:
                right = self.expr(self.parts(operation)[0])
                if self.tag(operation, 'eq') or self.tag(operation, 'ne'):
                    success = self.equal(left, right) != self.tag(operation, 'ne')
                elif self.tag(operation, 'in') or self.tag(operation, 'notin'):
                    success = self.contains(right, left) != self.tag(operation, 'notin')
                else:
                    number_kinds = ('integer', 'true', 'false')
                    if (not any(self.tag(self.deref(left), k) for k in number_kinds)
                            or not any(self.tag(self.deref(right), k) for k in number_kinds)):
                        raise NativeProgramRefusal('ordered comparison requires admitted integers')
                    comparison = self.v.compare_integer(self.deref(left), self.deref(right))
                    success = ((self.tag(operation, 'lt') and comparison < 0) or
                               (self.tag(operation, 'le') and comparison <= 0) or
                               (self.tag(operation, 'gt') and comparison > 0) or
                               (self.tag(operation, 'ge') and comparison >= 0))
                if not success:
                    return self.v.boolean(False)
                left = right
            return self.v.boolean(True)
        if self.tag(node, 'ifexpr'):
            return self.expr(p[1] if self.truth(self.expr(p[0])) else p[2])
        if self.tag(node, 'fstring'):
            result = self.v.string('')
            for child in p:
                result = self.v.add(result, self.format(self.expr(self.parts(child)[0]))
                                   if self.tag(child, 'format') else self.expr(child))
            return result
        for kind in ('add', 'subtract', 'multiply', 'floor_divide', 'modulo'):
            if self.tag(node, kind):
                a, b = (self.deref(self.expr(child)) for child in p)
                if kind in ('add', 'subtract'):
                    return self.allocate(self.v.add(a, self.v.negate(b) if kind == 'subtract' else b))
                if kind == 'multiply':
                    if any(self.tag(value, k) for value in (a, b) for k in ('str', 'bytes', 'list', 'tuple')):
                        raise NativeProgramRefusal('sequence repetition is outside native integer multiplication')
                    negative, bits = self.v._parts(b)
                    result = self.v.integer(0)
                    for bit in bits:
                        result = self.v.add(result, result)
                        if self.s.equal(bit, self.v.one):
                            result = self.v.add(result, a)
                    return self.v.negate(result) if negative else result
                quotient, remainder = self.divide(a, b)
                return remainder if kind == 'modulo' else quotient
        for kind in ('listcomp', 'dictcomp', 'generator'):
            if self.tag(node, kind):
                if kind == 'generator':
                    # Delayed body; the native captured binding frame retains
                    # the lexical scope and native generator clauses.
                    return self.s.seq('generator-value', (node, self.s.seq('captured-scopes', self.scopes[1:])))
                values = tuple(self.comprehension(node))
                if kind == 'dictcomp':
                    return self.allocate(self.v.mapping(self.parts(e) for e in values))
                return self.allocate(self.v.make('list', values))
        raise NativeProgramRefusal('unrecognized native expression node')

    def expand(self, nodes):
        values = []
        for node in nodes:
            if self.tag(node, 'starred'):
                values.extend(self.iterable(self.expr(self.parts(node)[0])))
            else:
                values.append(self.expr(node))
        return tuple(values)

    def comprehension(self, node, captured=None):
        p = self.parts(node)
        clauses = self.parts(p[-1])
        saved = self.scopes
        self.scopes = [saved[0], *(saved[1:] if captured is None else self.parts(captured)), self.v.mapping()]
        def walk(index):
            if index == len(clauses):
                if self.tag(node, 'dictcomp'):
                    yield self.s.seq('entry', (self.materialize(self.expr(p[0])), self.expr(p[1])))
                else:
                    yield self.expr(p[0])
                return
            target, iterable, filters = self.parts(clauses[index])
            for value in self.iterable(self.expr(iterable)):
                self.target(target, value)
                if all(self.truth(self.expr(test)) for test in self.parts(filters)):
                    yield from walk(index + 1)
        try:
            yield from walk(0)
        finally:
            global_scope = self.scopes[0]
            self.scopes = saved
            self.scopes[0] = global_scope

    def iterable(self, value):
        if self.tag(value, 'generator-value'):
            node, captured = self.parts(value)
            yield from self.comprehension(node, captured)
        elif self.tag(value, 'dict-values'):
            receiver = self.parts(value)[0]
            size, position = self.v.length(self.deref(receiver)), self.v.integer(0)
            while self.v.compare_integer(position, size) < 0:
                current = self.deref(receiver)
                if not self.v.equal(size, self.v.length(current)):
                    self.fail('RuntimeError', self.v.string('dictionary changed size during iteration'))
                entries = self.v.make('tuple', self.parts(current))
                yield self.parts(self.v.lookup(entries, position))[1]
                position = self.v.add(position, self.v.integer(1))
            if not self.v.equal(size, self.v.length(self.deref(receiver))):
                self.fail('RuntimeError', self.v.string('dictionary changed size during iteration'))
        elif self.tag(self.deref(value), 'list'):
            position = self.v.integer(0)
            while self.v.compare_integer(position, self.v.length(self.deref(value))) < 0:
                yield self.v.lookup(self.deref(value), position)
                position = self.v.add(position, self.v.integer(1))
        elif self.tag(self.deref(value), 'dict'):
            size, position = self.v.length(self.deref(value)), self.v.integer(0)
            while self.v.compare_integer(position, size) < 0:
                current = self.deref(value)
                if not self.v.equal(size, self.v.length(current)):
                    self.fail('RuntimeError', self.v.string('dictionary changed size during iteration'))
                entries = self.v.make('tuple', self.parts(current))
                yield self.parts(self.v.lookup(entries, position))[0]
                position = self.v.add(position, self.v.integer(1))
            if not self.v.equal(size, self.v.length(self.deref(value))):
                self.fail('RuntimeError', self.v.string('dictionary changed size during iteration'))
        else:
            yield from self.iterate(value)

    def invoke(self, target, args, kwargs):
        if any(self.tag(value, 'generator-value') for value in args):
            if not self.tag(target, 'builtin') or not any(
                    self.s.equal(self.parts(target)[0], self.s.text(name))
                    for name in ('any', 'all', 'tuple', 'list', 'set')):
                raise NativeProgramRefusal('native generator requires an immediate admitted consumer')
        if self.tag(target, 'capability'):
            return self.adapter(self.runtime.call, self.project_adapter(target),
                                tuple(self.project_adapter(v) for v in args),
                                {self.s.spell(k): self.project_adapter(v) for k, v in kwargs})
        if self.tag(target, 'function'):
            raw, parameters, defaults, body = self.parts(target)
            parameters, defaults = self.parts(parameters), self.parts(defaults)
            if len(args) > len(parameters):
                self.fail('TypeError', self.v.string('too many positional arguments'))
            local = self.v.mapping((self.name_value(name), self.s.seq('unbound'))
                                   for name in self.local_names(body))
            for raw, value in zip(parameters, args):
                local = self.v.mapping_set(local, self.name_value(raw), value)
            for key, value in kwargs:
                if not any(self.s.equal(key, param) for param in parameters):
                    self.fail('TypeError', self.v.string('unexpected keyword argument'))
                prior = self.v.mapping_find(local, self.name_value(key))
                if prior is not None and not self.tag(prior, 'unbound'):
                    self.fail('TypeError', self.v.string('multiple values for argument'))
                local = self.v.mapping_set(local, self.name_value(key), value)
            for i, raw in enumerate(parameters):
                prior = self.v.mapping_find(local, self.name_value(raw))
                if prior is None or self.tag(prior, 'unbound'):
                    if i < len(parameters)-len(defaults):
                        self.fail('TypeError', self.v.string('missing required argument'))
                    local = self.v.mapping_set(local, self.name_value(raw), defaults[i-len(parameters)])
            saved, self.scopes = self.scopes, [self.scopes[0], local]
            try:
                self.body(body)
            except Transfer as signal:
                if self.tag(signal.packet, 'return'):
                    self.control = self.s.seq('normal')
                    return self.parts(signal.packet)[0]
                raise
            finally:
                global_scope = self.scopes[0]
                self.scopes = saved
                self.scopes[0] = global_scope
            return self.v.none()
        if self.tag(target, 'method'):
            receiver, raw = self.parts(target)
            value = self.deref(receiver)
            if kwargs:
                raise NativeProgramRefusal('native method keyword arguments outside profile')
            if self.s.equal(raw, self.s.text('strip')) and not args:
                return self.v.strip(value)
            if self.s.equal(raw, self.s.text('get')) and self.tag(value, 'dict') and len(args) in (1, 2):
                result = self.v.mapping_find(value, self.materialize(args[0]))
                return (args[1] if len(args) == 2 else self.v.none()) if result is None else result
            if self.s.equal(raw, self.s.text('values')) and self.tag(value, 'dict') and not args:
                return self.s.seq('dict-values', (receiver,))
            if self.s.equal(raw, self.s.text('append')) and self.tag(value, 'list') and len(args) == 1:
                self.replace(receiver, self.v.make('list', (*self.parts(value), args[0])))
                return self.v.none()
            self.fail('TypeError', self.v.string('native method receiver or signature differs'))
        if not self.tag(target, 'builtin'):
            self.fail('TypeError', self.v.string('native value is not callable'))
        raw = self.parts(target)[0]
        match = lambda name: self.s.equal(raw, self.s.text(name))
        if kwargs:
            raise NativeProgramRefusal('builtin keyword arguments outside native source profile')
        if match('isinstance') and len(args) == 2:
            def is_type(type_value):
                if self.tag(type_value, 'tuple'):
                    return any(is_type(x) for x in self.parts(type_value))
                if not self.tag(type_value, 'builtin'):
                    self.fail('TypeError', self.v.string('isinstance arg 2 must be a type'))
                wanted = self.parts(type_value)[0]
                value = self.deref(args[0])
                for name, kind in (('str','str'),('list','list'),('tuple','tuple'),('dict','dict'),('set','set'),
                                   ('int','integer'),('bool','true'),('bool','false')):
                    if self.s.equal(wanted, self.s.text(name)) and self.tag(value, kind):
                        return True
                return self.s.equal(wanted, self.s.text('int')) and (self.tag(value, 'true') or self.tag(value, 'false'))
            return self.v.boolean(is_type(args[1]))
        if match('len') and len(args) == 1:
            if self.tag(args[0], 'dict-values'):
                return self.v.length(self.deref(self.parts(args[0])[0]))
            return self.v.length(self.deref(args[0]))
        if (match('any') or match('all')) and len(args) == 1:
            want = match('any')
            iterator = self.iterable(args[0])
            try:
                for value in iterator:
                    if self.truth(value) == want:
                        return self.v.boolean(want)
            finally:
                iterator.close()
            return self.v.boolean(not want)
        if match('set') and len(args) <= 1:
            return self.allocate(self.v.unique(self.materialize(x) for x in (() if not args else self.iterable(args[0]))))
        for name in ('list', 'tuple'):
            if match(name) and len(args) <= 1:
                return self.allocate(self.v.make(name, () if not args else self.iterable(args[0])))
        if match('dict') and not args:
            return self.allocate(self.v.mapping())
        if match('str') and len(args) <= 1:
            return self.v.string('') if not args else self.format(args[0])
        if match('bool') and len(args) <= 1:
            return self.v.boolean(bool(args) and self.truth(args[0]))
        for name in ('ValueError','TypeError','OSError','Exception','BaseException','SystemExit',
                     'KeyError','IndexError','RuntimeError'):
            if match(name):
                message = self.v.string('') if not args else self.format(args[0])
                return self.s.seq('exception', (raw, message, self.v.make('tuple', args)))
        raise NativeProgramRefusal('builtin signature outside native source profile')

    def body(self, node):
        for statement in self.parts(node):
            self.statement(statement)

    def local_names(self, body):
        """Derive Python's whole-function local binding set from native syntax."""
        names = []
        def target(node):
            if self.tag(node, 'name'):
                name = self.parts(node)[0]
                if not any(self.s.equal(name, previous) for previous in names):
                    names.append(name)
            elif self.tag(node, 'tuple'):
                for child in self.parts(node):
                    target(child)
        def suite(body):
            for statement in self.parts(body):
                p = self.parts(statement)
                if self.tag(statement, 'assign'):
                    for child in self.parts(p[0]):
                        target(child)
                elif self.tag(statement, 'for'):
                    target(p[0]); suite(p[2]); suite(p[3])
                elif self.tag(statement, 'if'):
                    suite(p[1]); suite(p[2])
                elif self.tag(statement, 'try'):
                    suite(p[0]); suite(p[2]); suite(p[3])
                    for handler in self.parts(p[1]):
                        _, name, child = self.parts(handler)
                        if not self.tag(name, 'unnamed'):
                            target(self.s.seq('name', (name,)))
                        suite(child)
                elif self.tag(statement, 'function'):
                    target(self.s.seq('name', (p[0],)))
                elif self.tag(statement, 'import'):
                    for alias in p:
                        module, name = self.parts(alias)
                        target(self.s.seq('name', (module if self.tag(name, 'unnamed') else name,)))
                elif self.tag(statement, 'from_import'):
                    for alias in self.parts(p[1]):
                        original, name = self.parts(alias)
                        target(self.s.seq('name', (original if self.tag(name, 'unnamed') else name,)))
        suite(body)
        return names

    def exception_matches(self, error, expected):
        if self.tag(expected, 'tuple'):
            return any(self.exception_matches(error, item) for item in self.parts(expected))
        if not self.tag(expected, 'builtin'):
            self.fail('TypeError', self.v.string('invalid exception handler type'))
        actual, wanted = self.parts(error)[0], self.parts(expected)[0]
        if self.s.equal(actual, wanted) or self.s.equal(wanted, self.s.text('BaseException')):
            return True
        if self.s.equal(wanted, self.s.text('Exception')):
            return not self.s.equal(actual, self.s.text('SystemExit'))
        families = {
            'ValueError': ('UnicodeError','UnicodeDecodeError','UnicodeEncodeError','JSONDecodeError'),
            'OSError': ('FileNotFoundError','PermissionError','IsADirectoryError','NotADirectoryError',
                        'BrokenPipeError','BlockingIOError','TimeoutError','ConnectionError',
                        'ConnectionAbortedError','ConnectionRefusedError','ConnectionResetError',
                        'ChildProcessError','ProcessLookupError','InterruptedError'),
        }
        return any(self.s.equal(wanted,self.s.text(parent)) and any(self.s.equal(actual,self.s.text(child))
                   for child in children) for parent,children in families.items())

    def statement(self, node):
        try:
            return self._statement(node)
        except NativeValueError as error:
            raise NativeProgramRefusal(str(error)) from error
        except (KeyError, IndexError, TypeError, ZeroDivisionError) as error:
            self.fail(type(error).__name__, self.v.string(str(error)))

    def _statement(self, node):
        self.checkpoint(node)
        p = self.parts(node)
        if self.tag(node, 'expr'):
            self.expr(p[0])
        elif self.tag(node, 'assign'):
            value = self.expr(p[1])
            for target in self.parts(p[0]):
                self.target(target, value)
        elif self.tag(node, 'function'):
            raw, parameters, defaults, body = p
            function = self.s.seq('function', (raw, parameters,
                        self.s.seq('defaults', (self.expr(x) for x in self.parts(defaults))), body))
            self.bind(raw, function)
        elif self.tag(node, 'return'):
            self.control = self.s.seq('return', (self.expr(p[0]),))
            raise Transfer(self.control)
        elif self.tag(node, 'raise'):
            error = self.expr(p[0])
            if not self.tag(error, 'exception'):
                self.fail('TypeError', self.v.string('exceptions must derive from BaseException'))
            self.control = self.s.seq('raised', (error,))
            raise Transfer(self.control)
        elif self.tag(node, 'if'):
            self.body(p[1] if self.truth(self.expr(p[0])) else p[2])
        elif self.tag(node, 'for'):
            target, iterable, body, otherwise = p
            for value in self.iterable(self.expr(iterable)):
                self.target(target, value)
                self.body(body)
            self.body(otherwise)
        elif self.tag(node, 'try'):
            body, handlers, otherwise, final = p
            try:
                try:
                    self.body(body)
                except Transfer as signal:
                    if not self.tag(signal.packet, 'raised'):
                        raise
                    error = self.parts(signal.packet)[0]
                    for handler in self.parts(handlers):
                        type_expr, raw, suite = self.parts(handler)
                        expected = self.expr(type_expr)
                        if self.tag(expected, 'none') or self.exception_matches(error, expected):
                            if not self.tag(raw, 'unnamed'):
                                self.bind(raw, error)
                            self.control = self.s.seq('normal')
                            try:
                                self.body(suite)
                            finally:
                                if not self.tag(raw, 'unnamed'):
                                    self.clear_handler_name(raw)
                            break
                    else:
                        raise
                else:
                    self.body(otherwise)
            finally:
                self.body(final)
        elif self.tag(node, 'import'):
            for alias in p:
                module, name = self.parts(alias)
                self.bind(module if self.tag(name, 'unnamed') else name,
                          self.adapter(self.runtime.import_module, self.s.spell(module)))
        elif self.tag(node, 'from_import'):
            module, aliases = p
            for alias in self.parts(aliases):
                name, bound = self.parts(alias)
                self.bind(name if self.tag(bound, 'unnamed') else bound,
                          self.adapter(self.runtime.import_from, self.s.spell(module), self.s.spell(name)))
        elif not self.tag(node, 'pass'):
            raise NativeProgramRefusal('unrecognized native statement node')

    def run(self, program):
        source, module, attachments = self.parts(program)
        admitted = construct_program(self.s, source)
        if not self.s.equal(program, admitted):
            raise NativeProgramRefusal('native syntax or occurrence attachments differ from retained source')
        statements = self.parts(module)
        if statements and self.tag(statements[0], 'expr'):
            expression = self.parts(statements[0])[0]
            if self.tag(expression, 'literal') and self.tag(self.parts(expression)[0], 'str'):
                self.bind(self.s.text('__doc__'), self.parts(expression)[0])
        code, exception = 0, None
        try:
            self.body(module)
        except Transfer as signal:
            if not self.tag(signal.packet, 'raised'):
                raise NativeProgramRefusal('return escaped module scope')
            error = self.parts(signal.packet)[0]
            kind, message, args = self.parts(error)
            if self.s.equal(kind, self.s.text('SystemExit')):
                values = self.parts(args)
                code = None if not values else self.project_adapter(values[0]) if len(values) == 1 else tuple(self.project_adapter(x) for x in values)
            else:
                # Observation construction only: no source exception is executed.
                import builtins
                exception_type = getattr(builtins, self.s.spell(kind), RuntimeError)
                exception = exception_type(self.v.to_python(message))
        return Execution(program, self.state(), self.runtime.observation(exit_code=code, exception=exception))


def execute_native_program(scorer, source, environment, *, max_steps=200000):
    """Construct all source before effects; execute only admitted native nodes."""
    program = construct_program(scorer, source)
    return Machine(scorer, environment, max_steps=max_steps).run(program)
