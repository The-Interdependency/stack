"""Typed native value algebra for the source-execution candidate.

Every value is a closed UCNS frame. Host values enter/leave only at explicit
transport adapters; equality, lookup, concatenation, counts and integer
addition operate on retained native children and their local ray geometry.
"""
# === MODULE_BUILD ===
# id: native_execution_values
# module_name: python_contracts.native_geometry.native_values
# module_kind: engine
# summary: typed native value algebra and explicit transport boundaries
# owner: Stack EDCM native source-execution research
# public_surface: NativeValues, NativeValueError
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
# id: native_execution_values_construction
# given: native typed values
# then: lookup, comparison, arithmetic and cardinality operate on retained native children
# === END CONTRACTS ===



class NativeValueError(ValueError):
    pass


class NativeValues:
    KINDS = ('str', 'bytes', 'integer', 'float', 'true', 'false', 'none', 'list',
             'tuple', 'dict', 'set', 'capability', 'function', 'exception', 'type')

    def __init__(self, scorer, *, max_collection_items=4096, max_scalar_items=16384,
                 max_constructed_ray_units=134217728):
        self.s = scorer
        self.max_collection_items = max_collection_items
        self.max_scalar_items = max_scalar_items
        self.max_constructed_ray_units = max_constructed_ray_units
        self.constructed_ray_units = 0
        self.zero = self.s.text('0')
        self.one = self.s.text('1')
        self.tick = self.s.seq('unit')
        self.markers = {}

    def make(self, kind, children=()):
        retained = []
        for child in children:
            if kind in ('str', 'bytes', 'list', 'tuple', 'dict', 'set'):
                self.check_size(len(retained) + 1, scalar=kind in ('str', 'bytes'))
            retained.append(child)
        # Ordinal attachment radii have increasing denominator bit lengths.
        # Charge the complete prospective ray inventory, including the tag,
        # before allocating its geometry; this is a resource bound only.
        size = len(retained) + 1
        units = size * (size + 1) // 2
        if self.constructed_ray_units + units > self.max_constructed_ray_units:
            raise NativeValueError('native value construction ray budget exhausted')
        self.constructed_ray_units += units
        children = retained
        return self.s.seq(kind, children)

    def check_size(self, size, *, scalar=False):
        # Inspect retained occurrence cardinality before constructing geometry.
        if size > (self.max_scalar_items if scalar else self.max_collection_items):
            raise NativeValueError('native collection occurrence capacity exhausted')

    def items(self, value):
        return self.s.children(value)

    def is_kind(self, value, kind):
        if kind not in self.markers:
            self.markers[kind] = self.s.text(kind)
        return (bool(value.participants) and
                isinstance(value.participants[0], self.s.native.Closed) and
                self.s.equal(value.participants[0].interior, self.markers[kind]))

    def kind(self, value):
        for kind in self.KINDS:
            if self.is_kind(value, kind):
                return kind
        raise NativeValueError('unknown native value kind')

    def none(self):
        return self.make('none')

    def boolean(self, value):
        return self.make('true' if value else 'false')

    def string_glyphs(self, glyphs):
        return self.make('str', (self.s.native.stack(None, (g,)) for g in glyphs))

    def string(self, value):
        # JSON/Python transport also admits isolated UTF-16 surrogate code
        # points. They are distinct native integer constructions, never passed
        # to UCNS as Unicode scalars or silently replaced.
        self.check_size(len(value), scalar=True)
        return self.make('str', (self.make('surrogate', (self.integer(ord(c)),))
                                if 0xd800 <= ord(c) <= 0xdfff else self.s.text(c)
                                for c in value))

    def _bits(self, bits, negative=False):
        bits = list(bits)
        while bits and self.s.equal(bits[0], self.zero):
            bits.pop(0)
        if len(bits) > 256:
            raise NativeValueError('native integer exceeds 256-bit profile')
        return self.make('integer', (self.make('negative' if negative and bits else 'positive'),
                                     self.make('bits', bits)))

    def integer(self, value):
        """Explicit host-number admission, also used for physical source indices."""
        return self._bits(tuple(self.one if c == '1' else self.zero for c in bin(abs(value))[2:]), value < 0)

    def _parts(self, value):
        if self.is_kind(value, 'true'):
            return False, (self.one,)
        if self.is_kind(value, 'false'):
            return False, ()
        if self.is_kind(value, 'float'):
            raise NativeValueError('floating-point arithmetic is outside native value algebra')
        if not self.is_kind(value, 'integer'):
            raise TypeError('integer value required')
        sign, bits = self.items(value)
        return self.is_kind(sign, 'negative'), self.items(bits)

    def integer_from_digits(self, glyphs, negative=False):
        result = self.integer(0)
        digit_turns = tuple(self.s.native.Scalar(c).turn for c in '0123456789')
        for glyph in glyphs:
            digit = next((i for i, turn in enumerate(digit_turns) if glyph.turn == turn), None)
            if digit is None:
                raise NativeValueError('nondecimal source glyph in integer')
            # 10n = 8n + 2n, implemented by placement of binary occurrences.
            _, old = self._parts(result)
            result = self.add(self._bits((*old, self.zero, self.zero, self.zero)),
                              self._bits((*old, self.zero)))
            result = self.add(result, self.integer(digit))
        _, bits = self._parts(result)
        return self._bits(bits, negative)

    def _mag_compare(self, a, b):
        if len(a) != len(b):
            return -1 if len(a) < len(b) else 1
        for x, y in zip(a, b):
            if not self.s.equal(x, y):
                return 1 if self.s.equal(x, self.one) else -1
        return 0

    def compare_integer(self, a, b):
        na, aa = self._parts(a)
        nb, bb = self._parts(b)
        if na != nb:
            return -1 if na else 1
        result = self._mag_compare(aa, bb)
        return -result if na else result

    def _add_bits(self, a, b):
        result, carry = [], False
        for i in range(max(len(a), len(b))):
            av = i < len(a) and self.s.equal(a[-1-i], self.one)
            bv = i < len(b) and self.s.equal(b[-1-i], self.one)
            # Binary native coincidence/carry law; no decoded integer payload.
            result.append(self.one if (av != bv) != carry else self.zero)
            carry = (av and bv) or (carry and (av or bv))
        if carry:
            result.append(self.one)
        return tuple(reversed(result))

    def _subtract_bits(self, a, b):
        result, borrow = [], False
        for i in range(len(a)):
            av = self.s.equal(a[-1-i], self.one)
            bv = i < len(b) and self.s.equal(b[-1-i], self.one)
            result.append(self.one if (av != bv) != borrow else self.zero)
            borrow = (not av and (bv or borrow)) or (bv and borrow)
        if borrow:
            raise NativeValueError('negative unsigned geometric subtraction')
        return tuple(reversed(result))

    def add(self, a, b):
        ka, kb = self.kind(a), self.kind(b)
        if 'float' in (ka, kb):
            raise NativeValueError('floating-point arithmetic is outside native value algebra')
        if ka == kb and ka in ('str', 'bytes', 'list', 'tuple'):
            left, right = self.items(a), self.items(b)
            self.check_size(len(left) + len(right), scalar=ka in ('str', 'bytes'))
            return self.make(ka, (*left, *right))
        na, aa = self._parts(a)
        nb, bb = self._parts(b)
        if na == nb:
            return self._bits(self._add_bits(aa, bb), na)
        if self._mag_compare(aa, bb) >= 0:
            return self._bits(self._subtract_bits(aa, bb), na)
        return self._bits(self._subtract_bits(bb, aa), nb)

    def negate(self, value):
        sign, bits = self._parts(value)
        return self._bits(bits, not sign)

    def length(self, value):
        if self.kind(value) not in ('str', 'bytes', 'list', 'tuple', 'dict', 'set'):
            raise TypeError('native value has no length')
        result = self.integer(0)
        for child in self.items(value):
            result = self.add(result, self.integer(1))
        return result

    def truth(self, value):
        kind = self.kind(value)
        if kind == 'float':
            raise NativeValueError('floating-point truth is outside native value algebra')
        if kind in ('none', 'false'):
            return False
        if kind == 'integer':
            return bool(self._parts(value)[1])
        if kind in ('str', 'bytes', 'list', 'tuple', 'dict', 'set'):
            return bool(self.items(value))
        return True

    def equal(self, a, b):
        ka, kb = self.kind(a), self.kind(b)
        if any(k in ('capability', 'function', 'exception') for k in (ka, kb)):
            raise NativeValueError('identity-semantic equality is outside native value algebra')
        if 'float' in (ka, kb):
            raise NativeValueError('floating-point comparison is outside native value algebra')
        numbers = ('integer', 'true', 'false')
        if ka in numbers and kb in numbers:
            return self.compare_integer(a, b) == 0
        if ka != kb:
            return False
        if ka == 'dict':
            if len(self.items(a)) != len(self.items(b)):
                return False
            for pair in self.items(a):
                key, value = self.items(pair)
                found = self.mapping_find(b, key)
                if found is None or not self.equal(value, found):
                    return False
            return True
        if ka == 'set':
            return len(self.items(a)) == len(self.items(b)) and all(
                any(self.equal(x, y) for y in self.items(b)) for x in self.items(a))
        if ka in ('list', 'tuple'):
            return len(self.items(a)) == len(self.items(b)) and all(
                self.equal(x, y) for x, y in zip(self.items(a), self.items(b)))
        return self.s.equal(a, b)

    def mapping_find(self, mapping, key):
        self.hashable(key)
        for entry in self.items(mapping):
            lhs, rhs = self.items(entry)
            if self.equal(lhs, key):
                return rhs
        return None

    def mapping_set(self, mapping, key, value):
        self.hashable(key)
        entries = list(self.items(mapping))
        for i, entry in enumerate(entries):
            lhs, rhs = self.items(entry)
            if self.equal(lhs, key):
                entries[i] = self.make('entry', (lhs, value))
                return self.make('dict', entries)
        self.check_size(len(entries) + 1)
        return self.make('dict', (*entries, self.make('entry', (key, value))))

    def mapping(self, entries=()):
        result = self.make('dict')
        for key, value in entries:
            result = self.mapping_set(result, key, value)
        return result

    def iterate(self, value):
        kind = self.kind(value)
        if kind == 'dict':
            return tuple(self.items(entry)[0] for entry in self.items(value))
        if kind in ('list', 'tuple', 'set'):
            return self.items(value)
        if kind == 'str':
            return tuple(self.make('str', (char,)) for char in self.items(value))
        if kind == 'bytes':
            return tuple(self.byte_integer(char) for char in self.items(value))
        raise TypeError('native value is not iterable')

    def type_name(self, value):
        """Error-observation name derived from retained native type geometry."""
        for marker, name in (('dict-values', 'dict_values'), ('generator-value', 'generator'),
                             ('method', 'builtin_function_or_method')):
            if self.is_kind(value, marker):
                return name
        if self.is_kind(value, 'builtin'):
            raw = self.items(value)[0]
            classes = ('int', 'str', 'bool', 'list', 'tuple', 'dict', 'set', 'ValueError',
                       'TypeError', 'OSError', 'Exception', 'BaseException', 'SystemExit',
                       'KeyError', 'IndexError', 'RuntimeError', 'AttributeError')
            return 'type' if any(self.s.equal(raw, self.s.text(name)) for name in classes) else 'builtin_function_or_method'
        kind = self.kind(value)
        if kind == 'capability':
            raise NativeValueError('opaque type name is outside native value algebra')
        if kind == 'exception':
            return self.s.spell(self.items(value)[0])
        return {'integer': 'int', 'true': 'bool', 'false': 'bool', 'none': 'NoneType'}.get(kind, kind)

    def byte_integer(self, char):
        # Match retained geometry against the declared 256-position carrier.
        for ordinal in range(256):
            if self.s.equal(char, self.s.text(chr(ordinal))):
                return self.integer(ordinal)
        raise NativeValueError('byte occurrence lies outside the declared carrier')

    def contains(self, container, needle):
        if self.kind(container) in ('dict', 'set'):
            self.hashable(needle)
        if self.kind(container) == 'bytes':
            kind = next((name for name in ('integer', 'true', 'false', 'bytes')
                         if self.is_kind(needle, name)), None)
            if kind in ('integer', 'true', 'false'):
                if self.compare_integer(needle, self.integer(0)) < 0 or self.compare_integer(needle, self.integer(255)) > 0:
                    raise ValueError('byte must be in range(0, 256)')
                return any(self.equal(self.byte_integer(item), needle) for item in self.items(container))
            if kind != 'bytes':
                raise TypeError("a bytes-like object is required, not '" + self.type_name(needle) + "'")
            a, b = self.items(container), self.items(needle)
            return any(len(a[i:i+len(b)]) == len(b) and all(self.s.equal(x, y) for x, y in zip(a[i:i+len(b)], b))
                       for i in range(len(a)-len(b)+1))
        if self.kind(container) == 'str':
            if self.kind(needle) != 'str':
                kind = self.kind(needle)
                name = {'integer': 'int', 'true': 'bool', 'false': 'bool', 'none': 'NoneType'}.get(kind, kind)
                if kind == 'exception':
                    name = self.s.spell(self.items(needle)[0])  # error-message projection only
                elif kind == 'capability':
                    raise NativeValueError('opaque capability typename outside native membership error profile')
                raise TypeError("'in <string>' requires string as left operand, not " + name)
            a, b = self.items(container), self.items(needle)
            return any(len(a[i:i+len(b)]) == len(b) and all(self.s.equal(x, y) for x, y in zip(a[i:i+len(b)], b))
                       for i in range(len(a)-len(b)+1))
        return any(self.equal(item, needle) for item in self.iterate(container))

    def lookup(self, container, key):
        if self.kind(container) == 'dict':
            found = self.mapping_find(container, key)
            if found is None:
                raise KeyError(self.to_python(key))
            return found
        kind = self.kind(container)
        if kind not in ('list', 'tuple', 'str', 'bytes'):
            raise TypeError("'" + self.type_name(container) + "' object is not subscriptable")
        if kind != 'bytes' and self.is_kind(key, 'float'):
            raise NativeValueError('floating-point indexing is outside native value algebra')
        if not any(self.is_kind(key, name) for name in ('integer', 'true', 'false')):
            name = self.type_name(key)
            if kind in ('bytes', 'list', 'tuple'):
                raise TypeError(('byte' if kind == 'bytes' else kind) + ' indices must be integers or slices, not ' + name)
            raise TypeError("string indices must be integers, not '" + name + "'")
        negative, bits = self._parts(key)
        values = self.items(container)
        count = self.negate(key) if negative else key
        if negative:
            values = tuple(reversed(values))
            count = self.add(count, self.integer(-1))
        for item in values:
            if not self.truth(count):
                return self.make('str', (item,)) if kind == 'str' else self.byte_integer(item) if kind == 'bytes' else item
            count = self.add(count, self.integer(-1))
        raise IndexError('index out of range' if kind == 'bytes' else ('string' if kind == 'str' else kind) + ' index out of range')

    def unique(self, items):
        result = []
        for item in items:
            self.hashable(item)
            if not any(self.equal(item, old) for old in result):
                self.check_size(len(result) + 1)
                result.append(item)
        return self.make('set', result)

    def hashable(self, value):
        kind = self.kind(value)
        if kind in ('list', 'dict', 'set'):
            raise TypeError("unhashable type: '"+kind+"'")
        if kind == 'tuple':
            for item in self.items(value):
                self.hashable(item)
        elif kind == 'float':
            raise NativeValueError('floating-point keys are outside native value algebra')
        elif kind not in ('str', 'bytes', 'integer', 'true', 'false', 'none'):
            raise NativeValueError('identity-semantic keys are outside native value algebra')

    def strip(self, value):
        if self.kind(value) != 'str':
            raise TypeError('strip requires text')
        # Python's Unicode whitespace set, as declared scalar geometry.
        chars = '\t\n\v\f\r\x1c\x1d\x1e\x1f \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000'
        whitespace = tuple(self.s.text(c) for c in chars)
        items = list(self.items(value))
        while items and any(self.s.equal(items[0], c) for c in whitespace):
            items.pop(0)
        while items and any(self.s.equal(items[-1], c) for c in whitespace):
            items.pop()
        return self.make('str', items)

    def from_python(self, value):
        if value is None:
            return self.none()
        if type(value) is bool:
            return self.boolean(value)
        if type(value) is int:
            return self.integer(value)
        if type(value) is str:
            return self.string(value)
        if type(value) is bytes:
            return self.make('bytes', (self.s.text(chr(b)) for b in value))
        if type(value) is list or type(value) is tuple:
            return self.make('list' if type(value) is list else 'tuple', (self.from_python(x) for x in value))
        if type(value) is dict:
            return self.mapping((self.from_python(k), self.from_python(v)) for k, v in value.items())
        if type(value) is float:
            return self.make('float', (self.s.text(value.hex()),))
        raise TypeError('host value outside native transport profile')

    def to_python(self, value):
        """Observation/declared-adapter boundary only; never a score predicate."""
        kind = self.kind(value)
        if kind == 'none':
            return None
        if kind in ('true', 'false'):
            return kind == 'true'
        if kind == 'str':
            return ''.join(chr(self.to_python(self.items(c)[0])) if self.is_kind(c, 'surrogate')
                           else self.s.spell(c) for c in self.items(value))
        if kind == 'bytes':
            return bytes(ord(self.s.spell(c)) for c in self.items(value))
        if kind == 'integer':
            negative, bits = self._parts(value)
            result = 0
            for bit in bits:
                result = result * 2 + int(self.s.equal(bit, self.one))
            return -result if negative else result
        if kind == 'float':
            return float.fromhex(self.s.spell(self.items(value)[0]))
        if kind in ('list', 'tuple', 'set'):
            result = [self.to_python(x) for x in self.items(value)]
            return tuple(result) if kind == 'tuple' else set(result) if kind == 'set' else result
        if kind == 'dict':
            return {self.to_python(self.items(p)[0]): self.to_python(self.items(p)[1]) for p in self.items(value)}
        raise TypeError('native capability is not an ordinary transport value')
