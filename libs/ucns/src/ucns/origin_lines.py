# ratios: loc_comments=395:81 imports_exports=6:29 calls_definitions=184:33
"""Experimental recursive origin lines in exact rational Gram coordinates.

A geometry consists solely of (UᵀU, UᵀV, VᵀV). Each direction travels with
its mark. Composition and motion take valid geometries. Use observe to invert
an entire external geometry and split for just its outer layer. Only the
rendering functions section, ribbon and projection use floating point.
See docs/origin-lines.md for the finite construction family and inverse.
"""

# === MODULE_BUILD ===
# id: ucns_origin_lines
#   module_name: origin_lines
#   module_kind: geometry
#   summary: reversible dyadic and hinged attachment of marked origin lines
#   owner: Erin Spencer
#   public_surface: EMPTY, line, glyph, sequence, through_space, close, hinge, grow, products_record, read_products, radial_products, permute, split, observe, show, exit_turn, face, plane, circuit, section, ribbon, projection
#   internal_surface: exact Gram arithmetic, order, common dual and supported translation
#   auth_boundary: none
#   storage_boundary: in-memory products only
#   network_boundary: none
#   user_data_boundary: Unicode input and display remain local
#   admin_only: false
#   tests: none
#   rollout: explicit import of an experimental geometry
#   rollback: omit the experimental import
#   requires: unicode_scalar_bearing, ucns_native_mobius_geometry
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: origin_line_recursive_attachment
#   given: exact paired products of a finite marked-line construction with dyadic or hinged attachments
#   then: its skew and shared products recover local turns, feet, order, attachment and nesting under simultaneous permutation
# id: origin_line_radial_products
#   given: a dyadic closure with at least two participants
#   then: the common-frame displacement products use geometrically recovered order under simultaneous permutation
# === END CONTRACTS ===
from fractions import Fraction as F
from math import cos, isqrt, pi, sin, sqrt, tau

from .direct_mobius import native_mobius_state
from .scalar_bearing import scalar_from_turn, unicode_scalar_turn

__all__ = (
    "EMPTY",
    "circuit",
    "close",
    "exit_turn",
    "face",
    "glyph",
    "grow",
    "hinge",
    "line",
    "observe",
    "products_record",
    "read_products",
    "radial_products",
    "permute",
    "plane",
    "projection",
    "ribbon",
    "section",
    "sequence",
    "show",
    "split",
    "through_space",
)

ZERO, ONE, HALF = F(0), F(1), F(1, 2)
EMPTY = ((), (), ())


def require(ok, why):
    if not ok:
        raise ValueError(why)


def matrix(n, f):
    return tuple(tuple(f(i, j) for j in range(n)) for i in range(n))


def line(turn, foot2=1):
    """A unit direction u and point v with v = foot + turn*u."""
    require(
        all(type(x) in (int, F) for x in (turn, foot2)) and foot2 > 0,
        "exact turn and positive squared perpendicular distance required",
    )
    t = F(turn)
    return (((ONE,),), ((t,),), ((t * t + foot2,),))


def glyph(s):
    """Construct a unit-foot line from one exact SPACE-relative scalar bearing."""
    return line(unicode_scalar_turn(s))


def character(t, foot2):
    require(foot2 == 1 and 0 <= t < 1, "outside the unit Unicode profile")
    return scalar_from_turn(F(t))


def check_shape(G):
    require(isinstance(G, (list, tuple)) and len(G) == 3, "three Gram blocks required")
    n = len(G[0])
    require(
        all(len(A) == n and all(len(r) == n for r in A) for A in G),
        "square Gram blocks required",
    )
    require(
        all(type(x) in (F, int) for A in G for r in A for x in r),
        "exact rational coordinates required",
    )
    for A in (G[0], G[2]):
        require(
            all(A[i][j] == A[j][i] for i in range(n) for j in range(i)),
            "asymmetric self-product",
        )
    return n


def permute(G, order):
    """A basis enumeration has no physical meaning. Move both vectors together."""
    n = len(G[0])
    order = tuple(order)
    require(sorted(order) == list(range(n)), "invalid permutation")
    return tuple(matrix(n, lambda i, j, A=A: A[order[i]][order[j]]) for A in G)


def orient(B):
    """Order by a skew product, invariant under common translation along the dual."""
    n = len(B)
    O = sorted(range(n), key=lambda i: sum(B[i][j] < B[j][i] for j in range(n)))
    require(
        all(B[i][j] > B[j][i] for k, i in enumerate(O) for j in O[k + 1 :]),
        "direction is tied or cyclic",
    )
    return O


def exit_turn(G):
    require(len(G[0]), "empty geometry has no direction")
    B = G[1]
    i = orient(B)[-1]
    return F(B[i][i])


def dual(K):
    """Solve K a = 1 exactly. p = U a is the minimum-length common translator."""
    n = len(K)
    A = [list(row) + [ONE] for row in K]
    for i in range(n):
        require(A[i][i] > 0, "origin directions are not independent")
        for j in range(i + 1, n):
            if A[j][i]:
                q = F(A[j][i], A[i][i])
                for k in range(i, n + 1):
                    A[j][k] -= q * A[i][k]
    a = [ZERO] * n
    for i in reversed(range(n)):
        a[i] = (A[i][-1] - sum(A[i][k] * a[k] for k in range(i + 1, n))) / A[i][i]
    return tuple(a)


def shift(G, h):
    """Translate the entire point cloud by h*p, preserving point differences."""
    if not h:
        return G
    K, B, C = G
    n = len(K)
    a = dual(K)
    d = [sum(a[i] * B[i][j] for i in range(n)) for j in range(n)]
    w = h * h * sum(a)
    return (
        K,
        matrix(n, lambda i, j: B[i][j] + h),
        matrix(n, lambda i, j: C[i][j] + h * (d[i] + d[j]) + w),
    )


def _assemble(parts, rigid):
    """Orthogonal sum, shared normal and terminal-relative axial intervals."""
    m = len(parts)
    require(m > 0 and (not rigid or m == 2), "nonempty closure or binary hinge")
    T = [exit_turn(G) for G in parts]
    radii = [HALF, HALF] if rigid else [F(1, 2 ** (m - i)) for i in range(m)]
    delta = radii[0]
    before, after, q = ZERO, sum(T), -sum(radii)
    pieces = []
    for G, t, r in zip(parts, T, radii):
        after -= t
        q += r
        h = before if rigid else before - after
        pieces.append((shift(G, h), q))
        before += t
    # Only dot products leave the operation. The temporary direct-sum
    # coordinates are eliminated exactly, including the new common axis.
    rows = [(i, j, q) for i, (G, q) in enumerate(pieces) for j in range(len(G[0]))]

    def dot(i, j, k):
        a, x, s = rows[i]
        b, y, t = rows[j]
        return (pieces[a][0][k][x][y] if a == b else ZERO) + (
            (delta if k < 2 else s) * (delta if k == 0 else t)
        )

    return tuple(matrix(len(rows), lambda i, j, k=k: dot(i, j, k)) for k in range(3))


def close(*parts):
    """Arity n. Appending halves previous parent-local displacements."""
    return _assemble(parts, False)


def hinge(left, right):
    """Rigid terminal join. Both spans retain half a unit and the right inherits left."""
    return _assemble((left, right), True)


def sequence(s):
    """One nonempty closure of scalar lines, with no implicit cuts."""
    return close(*(glyph(c) for c in s))


def through_space(flags):
    """A candidate contact rule. A right angle closes an open run and participates.
    There are no empty groups. Takes unit-foot lines, including the scalar profile.
    """
    pending, out = [], []
    for G in flags:
        require(
            check_shape(G) == 1
            and G[0][0][0] == 1
            and G[2][0][0] == 1 + G[1][0][0] ** 2,
            "unit-foot primitive required",
        )
        if G[1][0][0] == 0:
            if pending:
                out.append(close(*pending))
                pending = []
            out.append(G)
        else:
            pending.append(G)
    if not out:
        return close(*pending) if pending else EMPTY
    if pending:
        out.append(close(*pending))
    return close(*out)


def split(G):
    """ONE inverse step. Output = operation, recovered geometries, radii, local turns.
    No constructor call, grammar, or search over possible spellings or partitions.
    """
    n = check_shape(G)
    if not n:
        return "empty", (), (), ()
    K, B, C = permute(G, orient(G[1]))
    if n == 1 and K[0][0] == 1:
        t = B[0][0]
        foot = C[0][0] - t * t
        require(foot > 0, "line passes through the common zero")
        return "line", (), (foot,), (t,)
    m = min(map(min, K))
    if n == 1 or m > HALF * HALF:
        require(
            n != 1 or (m > 1 and (4 * F(m)).denominator == 1),
            "impossible single-line depth",
        )
        return (
            "stack",
            ((matrix(n, lambda i, j: K[i][j] - HALF * HALF), B, C),),
            (HALF,),
            (B[-1][-1],),
        )
    require(m > 0, "a shared direction is missing")
    # The least shared product separates children. Verify entire partition.
    groups = []
    for i in range(n):
        if not groups or K[i][groups[-1][0]] == m:
            groups.append([])
        groups[-1].append(i)
    k = len(groups)
    require(k >= 2, "no transverse separation")
    rigid = m == HALF * HALF
    R = (HALF, HALF) if rigid else tuple(F(1, 1 << (k - i)) for i in range(k))
    require(len(R) == k and R[0] * R[0] == m, "invalid contact scale")
    d = R[0]
    Q = tuple(-sum(R[i + 1 :], ZERO) for i in range(k))
    for i, I in enumerate(groups):
        for x in I:
            for j, J in enumerate(groups):
                for y in J:
                    if i == j:
                        require(K[x][y] > m, "split in a purported subspace")
                    else:
                        require(
                            (K[x][y], B[x][y], C[x][y]) == (m, d * Q[j], Q[i] * Q[j]),
                            "inconsistent attachment",
                        )
    b = [B[I[-1]][I[-1]] - d * q for I, q in zip(groups, Q)]
    if rigid:
        T = (b[0], b[1] - b[0])
    else:
        T = ((b[0] + b[-1]) * HALF,) + tuple(
            (b[i] - b[i - 1]) * HALF for i in range(1, k)
        )
    children = []
    for I, q, z, t in zip(groups, Q, b, T):
        local = tuple(
            tuple(tuple(A[x][y] - offset for y in I) for x in I)
            for A, offset in zip((K, B, C), (m, d * q, q * q))
        )
        children.append(shift(local, t - z))
    return "hinge" if rigid else "stack", tuple(children), R, T


def products_record(G):
    """JSON-compatible exact Gram blocks, without occurrence or frame labels."""
    check_shape(G)
    return [[[[x.numerator, x.denominator] for x in row] for row in A] for A in G]


def read_products(data):
    """Read exact rational products. Use observe for recursive admissibility."""
    def rational(pair):
        require(isinstance(pair, list) and len(pair) == 2 and
                all(type(x) is int for x in pair) and pair[1] > 0, "invalid rational")
        return F(*pair)

    try:
        G = tuple(tuple(tuple(rational(x) for x in row) for row in A) for A in data)
    except TypeError as error:
        raise ValueError("malformed products") from error
    check_shape(G)
    return G


def radial_products(G):
    """Gram of simultaneous displacements from the first child's terminal mark.

    Resolve all child supports by the geometric cut. Use contextual marks in
    the common frame, never differences between unrelated local coordinates.
    This projection alone cannot recover the interiors.
    """
    kind, parts, _, _ = split(G)
    require(kind == "stack" and len(parts) >= 2, "a center and participants required")
    C = permute(G, orient(G[1]))[2]
    ends, stop = [], -1
    for part in parts:
        stop += len(part[0])
        ends.append(stop)
    a, *tips = ends
    return tuple(tuple(C[i][j] - C[i][a] - C[a][j] + C[a][a]
                       for j in tips) for i in tips)


def observe(G):
    """Recover unlabelled geometry first. The returned notation is never an input."""
    # Iterative traversal also handles deep towers of one-member closures.
    todo, out = [(G, 0)], []
    while todo:
        item, count = todo.pop()
        if count:
            result = (item, tuple(out[-count:]))
            del out[-count:]
            out.append(result)
            continue
        kind, kids, R, T = split(item)
        if kind == "line":
            out.append(("line", T[0], R[0]))
        elif kind == "empty":
            require(item is G, "empty child")
            out.append(("empty",))
        else:
            todo.append((kind, len(kids)))
            todo.extend((child, 0) for child in reversed(kids))
    return out[0]


def show(obs, plain=False):
    """Display an observed Unicode geometry, optionally omitting the grouping."""
    todo, pieces = [obs], []
    while todo:
        item = todo.pop()
        if isinstance(item, str):
            pieces.append(item)
        elif item[0] == "line":
            pieces.append(character(*item[1:]))
        elif item[0] == "empty":
            pieces.append("" if plain else "∅")
        elif plain:
            todo.extend(reversed(item[1]))
        elif item[0] == "hinge":
            left, right = item[1]
            todo.extend(("⟩", right, "⋈", left, "⟨"))
        else:
            todo.append(")")
            todo.extend(reversed(item[1]))
            todo.append("(")
    return "".join(pieces)


def face(turn):
    """Return visible phase and native transverse sign for a signed lift."""
    state = native_mobius_state(turn)
    return state.phase_turns, state.frame.sign


def _supported_shift(bare, h):
    """Parallel transport only over common support. Orthogonal parts stay orthogonal."""
    K, B, C = bare
    n = len(K)
    a = dual(K)
    depths = [sum(a[i] * B[i][j] for i in range(n)) for j in range(n)]
    weights = [sum(a[i] for i in range(n) if K[i][j] > 0) for j in range(n)]
    return (
        K,
        matrix(n, lambda i, j: B[i][j] + h if K[i][j] > 0 else B[i][j]),
        matrix(
            n,
            lambda i, j: (
                C[i][j] + h * (depths[i] + depths[j] + h * weights[j])
                if K[i][j] > 0
                else C[i][j]
            ),
        ),
    )


def grow(old, incoming, s=1):
    """Append a nonempty participant directly to a nonempty dyadic closure.

    At s=0 the two inputs are orthogonal. At s=1 the new closure is complete.
    Intermediate products describe motion and cannot serve as closed inputs.
    First remove only the old common normal. Translate only within each support
    using their duals. Contract old spans as the new span comes into contact.
    """
    require(type(s) in (int, F) and 0 <= s <= 1, "exact fraction of motion required")
    K, B, C = old
    n, m = len(K), len(incoming[0])
    require(n * m, "two nonempty geometries required")
    z = min(map(min, K))
    if n == 1:
        require(z >= 1 + HALF * HALF, "a bare line has no outer interval")
    require(n == 1 or z != HALF * HALF, "a hinge must be closed before a dyadic append")
    if n == 1 or z > HALF * HALF:
        d = HALF
        q = [ZERO] * n
    else:
        require(z > 0, "positive overlap required")
        d = F(isqrt(z.numerator), isqrt(z.denominator))
        require(d * d == z, "irrational interval")
        # A transverse inner product is the axial projection. No enumeration
        # of children is made or needed, and no word boundaries are consulted.
        q = [next(B[j][i] / d for j in range(n) if K[j][i] == z) for i in range(n)]
    bare = (
        matrix(n, lambda i, j: K[i][j] - d * d),
        matrix(n, lambda i, j: B[i][j] - d * q[j]),
        matrix(n, lambda i, j: C[i][j] - q[i] * q[j]),
    )
    A = _supported_shift(bare, -s * exit_turn(incoming))
    D = shift(incoming, s * exit_turn(old))
    a = ONE - s * HALF
    u = [a * d] * n + [s * a * d] * m
    v = [a * x - s * HALF for x in q] + [ZERO] * m

    def base(k, i, j):
        if i < n and j < n:
            return A[k][i][j]
        if i >= n and j >= n:
            return D[k][i - n][j - n]
        return ZERO

    return tuple(
        matrix(n + m, lambda i, j, k=k, x=x, y=y: base(k, i, j) + x[i] * y[j])
        for k, (x, y) in enumerate(((u, u), (u, v), (v, v)))
    )


def plane(G):
    """Return exact p and transverse w in the original (U then V) basis.
    The sphere section uses the parent normal as its third orthogonal axis.
    """
    K, B, C = G
    n = len(K)
    require(n, "empty geometry has no plane")
    j = orient(B)[-1]
    a = dual(K)
    pp = sum(a)
    pv = sum(ai * B[i][j] for i, ai in enumerate(a))
    ww = C[j][j] - pv * pv / pp
    require(pp > 0 and ww > 0, "degenerate generating plane")
    return (
        a + (F(0),) * n,
        tuple(-ai * pv / pp for ai in a) + tuple(F(i == j) for i in range(n)),
        pp,
        ww,
    )


def circuit(G):
    """Exact parent projections. Successive displacements attach at the previous tip."""
    kind, parts, R, T = split(G)
    require(kind in ("stack", "hinge"), "a closed group is required")
    lift = F(0)
    for child, r, t in zip(parts, R, T):
        frame = plane(child)
        lift += t
        yield frame, r, lift, face(lift)


def section(r, t, u=1, side=0):
    """Local orthonormal coordinates. u=1 gives the circle. side=0 fills
    a disc and the two nonzero signs lift its points onto the two hemispheres.
    """
    require(0 <= u <= 1 and side in (-1, 0, 1) and r > 0, "invalid section")
    a = tau * float(t % 1)
    return (
        float(r * u) * cos(a),
        float(r * u) * sin(a),
        side * float(r) * sqrt(1 - float(u) ** 2),
    )


def ribbon(r, t, b):
    """Möbius strip in the same plane and normal. Signed width |b|<r."""
    require(abs(b) < r, "width must be smaller than radius")
    a = pi * float(t % 2)
    radius = float(r) + float(b) * cos(a)
    return (radius * cos(2 * a), radius * sin(2 * a), float(b) * sin(a))


def projection(G):
    """Planar comparison view only. Its coordinates cannot specify the solid."""
    x = y = 0.0
    for _, r, t, _ in circuit(G):
        dx, dy, _ = section(r, t)
        yield (x, y), (x + dx, y + dy)
        x, y = x + dx, y + dy


if __name__ == "__main__":
    import random
    import sys

    source = sys.argv[1] if len(sys.argv) > 1 else "st sl"
    geometry = through_space(map(glyph, source))
    order = list(range(len(geometry[0])))
    random.SystemRandom().shuffle(order)
    geometry = permute(geometry, order)
    print("Recovered", show(observe(geometry)))
    if order:
        print("Visible turn and face", face(exit_turn(geometry)))
# ratios: loc_comments=395:81 imports_exports=6:29 calls_definitions=184:33
