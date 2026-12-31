#!/usr/bin/env python3
"""Matrix-multiplication family — one working tool, standard library only.

The instance names its cheapest exact door: shape, density, and structure
(diagonal / triangular / permutation / banded / symmetric / identity /
zero) are classified first, then routed. Every claimed product can be
checked without trusting the multiplier: Freivalds' randomized check in
O(k n^2), or an exact residual for small products.

Matrices are lists of lists of numbers (int, Fraction, or float).
Exact entries stay exact; float entries are never silently trusted —
see the compensated-dot door and the exact residual.

Ali Sheikh — co-authored Humanity.
"""
import random
from fractions import Fraction

__all__ = [
    "shape", "classify", "multiply", "multiply_naive", "multiply_ikj",
    "multiply_blocked", "matvec", "outer", "transpose", "identity",
    "strassen", "strassen_multiplications",
    "to_csr", "csr_to_dense", "csr_matvec", "csr_matmat", "csr_dense",
    "diagonal_multiply", "permutation_multiply", "gram",
    "boolean_multiply", "tropical_multiply", "mod_multiply",
    "lowrank_apply", "lowrank_shift_apply",
    "kronecker", "kronecker_matvec", "mat_pow",
    "circulant_matvec", "toeplitz_matvec", "banded_matvec",
    "chain_order", "chain_multiply",
    "freivalds", "exact_residual", "verify_product",
    "dot_naive", "dot_pairwise", "dot_kahan",
]

SPARSE_DENSITY = 0.10      # at or below this, auto routes sparse
STRASSEN_MIN = 128         # auto uses Strassen only at/above this size
STRASSEN_THRESHOLD = 16    # recursion stops here, naive below


# ---------------------------------------------------------------- basics
def shape(A):
    """(rows, cols); refuses ragged or empty matrices."""
    if not A or not A[0]:
        raise ValueError("empty matrix")
    cols = len(A[0])
    for row in A:
        if len(row) != cols:
            raise ValueError("ragged matrix")
    return len(A), cols


def _check_pair(A, B):
    m, k = shape(A)
    k2, n = shape(B)
    if k != k2:
        raise ValueError(f"dimension mismatch: {m}x{k} times {k2}x{n}")
    return m, k, n


def identity(n):
    return [[1 if i == j else 0 for j in range(n)] for i in range(n)]


def transpose(A):
    m, n = shape(A)
    return [[A[i][j] for i in range(m)] for j in range(n)]


def outer(u, v):
    return [[a * b for b in v] for a in u]


def matvec(A, x):
    m, n = shape(A)
    if len(x) != n:
        raise ValueError("dimension mismatch in matvec")
    return [sum(A[i][j] * x[j] for j in range(n)) for i in range(m)]


# ------------------------------------------------------------ dense doors
def multiply_naive(A, B):
    """ijk triple loop — the reference door, kept deliberately plain."""
    m, k, n = _check_pair(A, B)
    C = [[0] * n for _ in range(m)]
    for i in range(m):
        Ai, Ci = A[i], C[i]
        for j in range(n):
            s = 0
            for t in range(k):
                s += Ai[t] * B[t][j]
            Ci[j] = s
    return C


def multiply_ikj(A, B):
    """ikj order: walks B and C by rows; skips exact zeros in A."""
    m, k, n = _check_pair(A, B)
    C = [[0] * n for _ in range(m)]
    for i in range(m):
        Ai, Ci = A[i], C[i]
        for t in range(k):
            a = Ai[t]
            if a:
                Bt = B[t]
                for j in range(n):
                    Ci[j] += a * Bt[j]
    return C


def multiply_blocked(A, B, block=32):
    """Tiled ikj: same arithmetic, cache-shaped access."""
    m, k, n = _check_pair(A, B)
    C = [[0] * n for _ in range(m)]
    for ii in range(0, m, block):
        for tt in range(0, k, block):
            for i in range(ii, min(ii + block, m)):
                Ai, Ci = A[i], C[i]
                for t in range(tt, min(tt + block, k)):
                    a = Ai[t]
                    if a:
                        Bt = B[t]
                        for j in range(n):
                            Ci[j] += a * Bt[j]
    return C


# ---------------------------------------------------------------- Strassen
def _add(A, B, sign=1):
    return [[a + sign * b for a, b in zip(ra, rb)] for ra, rb in zip(A, B)]


def _quadrants(A, h):
    return ([row[:h] for row in A[:h]], [row[h:] for row in A[:h]],
            [row[:h] for row in A[h:]], [row[h:] for row in A[h:]])


def _strassen(A, B, threshold, counter):
    n = len(A)
    if n <= threshold:
        if counter is not None:
            counter[0] += n * n * n
        return multiply_ikj(A, B)
    h = n // 2
    a11, a12, a21, a22 = _quadrants(A, h)
    b11, b12, b21, b22 = _quadrants(B, h)
    m1 = _strassen(_add(a11, a22), _add(b11, b22), threshold, counter)
    m2 = _strassen(_add(a21, a22), b11, threshold, counter)
    m3 = _strassen(a11, _add(b12, b22, -1), threshold, counter)
    m4 = _strassen(a22, _add(b21, b11, -1), threshold, counter)
    m5 = _strassen(_add(a11, a12), b22, threshold, counter)
    m6 = _strassen(_add(a21, a11, -1), _add(b11, b12), threshold, counter)
    m7 = _strassen(_add(a12, a22, -1), _add(b21, b22), threshold, counter)
    c11 = _add(_add(_add(m1, m4), m5, -1), m7)
    c12 = _add(m3, m5)
    c21 = _add(m2, m4)
    c22 = _add(_add(_add(m1, m2, -1), m3), m6)
    return [r1 + r2 for r1, r2 in zip(c11, c12)] + \
           [r1 + r2 for r1, r2 in zip(c21, c22)]


def strassen(A, B, threshold=STRASSEN_THRESHOLD, counter=None):
    """Strassen product of square matrices; pads to a power of two and
    removes the padding before returning. Exact for int/Fraction."""
    m, k, n = _check_pair(A, B)
    if not (m == k == n):
        raise ValueError("Strassen door is for square matrices")
    size = 1
    while size < n:
        size *= 2
    if size == n:
        return _strassen(A, B, threshold, counter)
    Ap = [row[:] + [0] * (size - n) for row in A] + \
         [[0] * size for _ in range(size - n)]
    Bp = [row[:] + [0] * (size - n) for row in B] + \
         [[0] * size for _ in range(size - n)]
    Cp = _strassen(Ap, Bp, threshold, counter)
    return [row[:n] for row in Cp[:n]]


def strassen_multiplications(n, threshold=STRASSEN_THRESHOLD):
    """Exact scalar-multiplication count of the Strassen door at size n
    (padded to a power of two), counted by the recursion itself."""
    size = 1
    while size < n:
        size *= 2
    count, s = 0, size
    while s > threshold:
        count = 7 * count if count else 0
        s //= 2
        if s <= threshold:
            count = (7 ** round(_log2(size // s))) * s ** 3
            break
    return count if count else size ** 3


def _log2(x):
    e = 0
    while (1 << e) < x:
        e += 1
    return e


# ------------------------------------------------------------------ sparse
def to_csr(A):
    """Compressed sparse row: (values, col_index, row_ptr, shape)."""
    m, n = shape(A)
    vals, cols, ptr = [], [], [0]
    for i in range(m):
        for j in range(n):
            if A[i][j]:
                vals.append(A[i][j])
                cols.append(j)
        ptr.append(len(vals))
    return vals, cols, ptr, (m, n)


def csr_to_dense(csr):
    vals, cols, ptr, (m, n) = csr
    A = [[0] * n for _ in range(m)]
    for i in range(m):
        for p in range(ptr[i], ptr[i + 1]):
            A[i][cols[p]] = vals[p]
    return A


def csr_matvec(csr, x):
    vals, cols, ptr, (m, n) = csr
    if len(x) != n:
        raise ValueError("dimension mismatch in csr_matvec")
    return [sum(vals[p] * x[cols[p]] for p in range(ptr[i], ptr[i + 1]))
            for i in range(m)]


def csr_dense(csr, B):
    """Sparse times dense, row by row."""
    vals, cols, ptr, (m, k) = csr
    k2, n = shape(B)
    if k != k2:
        raise ValueError("dimension mismatch in csr_dense")
    C = [[0] * n for _ in range(m)]
    for i in range(m):
        Ci = C[i]
        for p in range(ptr[i], ptr[i + 1]):
            a, Bt = vals[p], B[cols[p]]
            for j in range(n):
                Ci[j] += a * Bt[j]
    return C


def csr_matmat(csrA, csrB):
    """Gustavson's algorithm: sparse times sparse, CSR out."""
    va, ca, pa, (m, k) = csrA
    vb, cb, pb, (k2, n) = csrB
    if k != k2:
        raise ValueError("dimension mismatch in csr_matmat")
    vals, cols, ptr = [], [], [0]
    for i in range(m):
        acc = {}
        for p in range(pa[i], pa[i + 1]):
            a, t = va[p], ca[p]
            for q in range(pb[t], pb[t + 1]):
                j = cb[q]
                acc[j] = acc.get(j, 0) + a * vb[q]
        for j in sorted(acc):
            if acc[j]:
                vals.append(acc[j])
                cols.append(j)
        ptr.append(len(vals))
    return vals, cols, ptr, (m, n)


# -------------------------------------------------------------- structured
def _density(A):
    m, n = shape(A)
    nz = sum(1 for row in A for v in row if v)
    return nz / (m * n)


def _structure(A):
    """Names the structure a matrix announces about itself."""
    m, n = shape(A)
    found = []
    if all(v == 0 for row in A for v in row):
        found.append("zero")
    if m == n:
        if all(A[i][j] == (1 if i == j else 0)
               for i in range(n) for j in range(n)):
            found.append("identity")
        if all(A[i][j] == 0 for i in range(n) for j in range(n) if i != j):
            found.append("diagonal")
        if all(A[i][j] == 0 for i in range(n) for j in range(n) if i > j):
            found.append("upper-triangular")
        if all(A[i][j] == 0 for i in range(n) for j in range(n) if i < j):
            found.append("lower-triangular")
        if all(A[i][j] == A[j][i] for i in range(n) for j in range(n)):
            found.append("symmetric")
        if all(sorted(row) == [0] * (n - 1) + [1] for row in A) and \
           all(sorted(A[i][j] for i in range(n)) == [0] * (n - 1) + [1]
               for j in range(n)):
            found.append("permutation")
        bw = 0
        for i in range(n):
            for j in range(n):
                if A[i][j] and abs(i - j) > bw:
                    bw = abs(i - j)
        if bw < n - 1:
            found.append(f"banded({bw})")
    return found


def classify(A, B=None):
    """Classify one matrix, or a product pair, and name the door."""
    m, n = shape(A)
    info = {"shape": (m, n), "density": _density(A),
            "structure": _structure(A),
            "exact": all(isinstance(v, (int, Fraction))
                         for row in A for v in row)}
    if B is None:
        return info
    m2, k, n2 = _check_pair(A, B)
    info_b = classify(B)
    door = _door(A, B, info, info_b)
    return {"A": info, "B": info_b, "product_shape": (m2, n2),
            "door": door}


def _door(A, B, ia, ib):
    sa, sb = ia["structure"], ib["structure"]
    if "zero" in sa or "zero" in sb:
        return "zero"
    if "identity" in sa:
        return "identity-left"
    if "identity" in sb:
        return "identity-right"
    if "diagonal" in sa:
        return "diagonal-left"
    if "diagonal" in sb:
        return "diagonal-right"
    if "permutation" in sa:
        return "permutation-left"
    if "permutation" in sb:
        return "permutation-right"
    if ia["density"] <= SPARSE_DENSITY and ib["density"] <= SPARSE_DENSITY:
        return "sparse-csr"
    if ia["density"] <= SPARSE_DENSITY:
        return "sparse-dense"
    m, k = ia["shape"]
    n = ib["shape"][1]
    if m == k == n and n >= STRASSEN_MIN:
        return "strassen"
    return "dense-ikj"


def diagonal_multiply(d, B, side="left"):
    """diag(d) B scales rows; B diag(d) scales columns. O(mn)."""
    m, n = shape(B)
    if side == "left":
        if len(d) != m:
            raise ValueError("dimension mismatch in diagonal_multiply")
        return [[d[i] * B[i][j] for j in range(n)] for i in range(m)]
    if len(d) != n:
        raise ValueError("dimension mismatch in diagonal_multiply")
    return [[B[i][j] * d[j] for j in range(n)] for i in range(m)]


def permutation_multiply(P, B, side="left"):
    """P B permutes rows of B; B P permutes columns. O(mn), no arithmetic
    on entries."""
    m, n = shape(B)
    pn, _ = shape(P)
    if side == "left":
        if pn != m:
            raise ValueError("dimension mismatch in permutation_multiply")
        order = [row.index(1) for row in P]
        return [B[order[i]][:] for i in range(m)]
    if pn != n:
        raise ValueError("dimension mismatch in permutation_multiply")
    order = [next(i for i in range(pn) if P[i][j] == 1) for j in range(pn)]
    return [[B[i][order[j]] for j in range(n)] for i in range(m)]


def gram(A):
    """A^T A, computing only the upper triangle and mirroring it."""
    m, n = shape(A)
    G = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i, n):
            s = sum(A[t][i] * A[t][j] for t in range(m))
            G[i][j] = G[j][i] = s
    return G


def banded_matvec(A, x, bandwidth=None):
    m, n = shape(A)
    if len(x) != n:
        raise ValueError("dimension mismatch in banded_matvec")
    if bandwidth is None:
        bandwidth = max((abs(i - j) for i in range(m) for j in range(n)
                         if A[i][j]), default=0)
    out = []
    for i in range(m):
        lo, hi = max(0, i - bandwidth), min(n, i + bandwidth + 1)
        out.append(sum(A[i][j] * x[j] for j in range(lo, hi)))
    return out


def circulant_matvec(c, x):
    """Circulant matrix with first row c, applied by convolution
    structure in O(n^2) exact arithmetic: (Cx)[i] = sum_j c[(j-i) mod n] x[j]."""
    n = len(c)
    if len(x) != n:
        raise ValueError("dimension mismatch in circulant_matvec")
    return [sum(c[(j - i) % n] * x[j] for j in range(n)) for i in range(n)]


def toeplitz_matvec(col, row, x):
    """Toeplitz matrix from first column and first row, applied in O(n^2):
    T[i][j] = col[i-j] if i >= j else row[j-i]."""
    n = len(x)
    if len(col) != n or len(row) != n:
        raise ValueError("dimension mismatch in toeplitz_matvec")
    return [sum((col[i - j] if i >= j else row[j - i]) * x[j]
                for j in range(n)) for i in range(n)]


# ---------------------------------------------------------------- semirings
def boolean_multiply(A, B):
    """OR-AND product by bitsets: row of A selects rows of B, OR-ed as
    Python integers. Entries are treated as 0/1 by truthiness."""
    m, k, n = _check_pair(A, B)
    brow = []
    for t in range(k):
        bits = 0
        for j in range(n):
            if B[t][j]:
                bits |= 1 << j
        brow.append(bits)
    C = []
    for i in range(m):
        bits = 0
        Ai = A[i]
        for t in range(k):
            if Ai[t]:
                bits |= brow[t]
        C.append([1 if (bits >> j) & 1 else 0 for j in range(n)])
    return C


def tropical_multiply(A, B):
    """Min-plus product: C[i][j] = min_t A[i][t] + B[t][j].
    Use float('inf') for absent edges."""
    m, k, n = _check_pair(A, B)
    C = [[None] * n for _ in range(m)]
    for i in range(m):
        for j in range(n):
            C[i][j] = min(A[i][t] + B[t][j] for t in range(k))
    return C


def mod_multiply(A, B, p):
    """Product over GF(p) / Z/pZ, entries reduced mod p."""
    if p < 2:
        raise ValueError("modulus must be at least 2")
    C = multiply_ikj([[v % p for v in row] for row in A],
                     [[v % p for v in row] for row in B])
    return [[v % p for v in row] for row in C]


# ------------------------------------------------- low-rank and Kronecker
def lowrank_apply(U, V, B):
    """(U V^T) B computed as U (V^T B): the m x m product is never
    formed. U is m x r, V is k x r, B is k x n."""
    return multiply_ikj(U, multiply_ikj(transpose(V), B))


def lowrank_shift_apply(U, V, x):
    """(I + U V^T) x = x + U (V^T x)."""
    m, r = shape(U)
    k, r2 = shape(V)
    if r != r2 or len(x) != k or m != k:
        raise ValueError("dimension mismatch in lowrank_shift_apply")
    w = [sum(V[t][s] * x[t] for t in range(k)) for s in range(r)]
    return [x[i] + sum(U[i][s] * w[s] for s in range(r)) for i in range(m)]


def kronecker(A, B):
    m, n = shape(A)
    p, q = shape(B)
    return [[A[i][j] * B[s][t] for j in range(n) for t in range(q)]
            for i in range(m) for s in range(p)]


def kronecker_matvec(A, B, x):
    """(A ⊗ B) x without forming A ⊗ B, by the vec identity:
    reshape x to X (q x n, column-major vec), result is vec(B X A^T)."""
    m, n = shape(A)
    p, q = shape(B)
    if len(x) != n * q:
        raise ValueError("dimension mismatch in kronecker_matvec")
    X = [[x[j * q + s] for j in range(n)] for s in range(q)]
    Y = multiply_ikj(multiply_ikj(B, X), transpose(A))
    return [Y[s][i] for i in range(m) for s in range(p)]


def mat_pow(A, e):
    """A^e by binary exponentiation; A^0 = I. Negative exponents refused
    (that is inversion, a different family)."""
    m, n = shape(A)
    if m != n:
        raise ValueError("mat_pow needs a square matrix")
    if e < 0:
        raise ValueError("negative exponent is inversion, not this door")
    result, base = identity(n), [row[:] for row in A]
    while e:
        if e & 1:
            result = multiply_ikj(result, base)
        e >>= 1
        if e:
            base = multiply_ikj(base, base)
    return result


# ------------------------------------------------------------------- chain
def chain_order(dims):
    """Optimal parenthesization of matrices with shapes
    dims[0]xdims[1], dims[1]xdims[2], ... Returns (scalar
    multiplications, tree) where a tree is an index or (left, right)."""
    n = len(dims) - 1
    if n < 1:
        raise ValueError("chain needs at least one matrix")
    cost = [[0] * n for _ in range(n)]
    split = [[0] * n for _ in range(n)]
    for length in range(2, n + 1):
        for i in range(n - length + 1):
            j = i + length - 1
            best, arg = None, i
            for s in range(i, j):
                c = cost[i][s] + cost[s + 1][j] + dims[i] * dims[s + 1] * dims[j + 1]
                if best is None or c < best:
                    best, arg = c, s
            cost[i][j], split[i][j] = best, arg

    def tree(i, j):
        if i == j:
            return i
        s = split[i][j]
        return (tree(i, s), tree(s + 1, j))

    return cost[0][n - 1], tree(0, n - 1)


def chain_multiply(matrices):
    """Multiply a chain in its optimal order; returns (product, cost)."""
    if not matrices:
        raise ValueError("empty chain")
    dims = [shape(matrices[0])[0]] + [shape(M)[1] for M in matrices]
    for a, b in zip(matrices, matrices[1:]):
        _check_pair(a, b)
    cost, tree = chain_order(dims)

    def build(node):
        if isinstance(node, int):
            return matrices[node]
        return multiply_ikj(build(node[0]), build(node[1]))

    return build(tree), cost


# -------------------------------------------------------------- certificate
def freivalds(A, B, C, trials=20, seed=0):
    """Randomized check AB = C in O(trials * n^2): draw r in {0,1}^n,
    compare A(Br) with Cr. A wrong product passes one trial with
    probability at most 1/2."""
    m, k, n = _check_pair(A, B)
    cm, cn = shape(C)
    if (cm, cn) != (m, n):
        return False
    rng = random.Random(seed)
    for _ in range(trials):
        r = [rng.randint(0, 1) for _ in range(n)]
        if matvec(A, matvec(B, r)) != matvec(C, r):
            return False
    return True


def exact_residual(A, B, C):
    """max |AB - C| entry, computed exactly (the small-product door)."""
    P = multiply_naive(A, B)
    cm, cn = shape(C)
    if (cm, cn) != shape(P):
        raise ValueError("claimed product has the wrong shape")
    return max(abs(P[i][j] - C[i][j])
               for i in range(cm) for j in range(cn))


def verify_product(A, B, C, trials=20, seed=0):
    """Certificate verdict: Freivalds first, exact residual beside it
    when the product is small enough to recompute exactly."""
    ok = freivalds(A, B, C, trials=trials, seed=seed)
    m, n = shape(C)
    residual = exact_residual(A, B, C) if m * n <= 10000 else None
    return {"freivalds": ok, "trials": trials,
            "false_pass_bound": 2.0 ** -trials,
            "exact_residual": residual,
            "verified": ok and (residual in (0, None))}


# ------------------------------------------------------------ float doors
def dot_naive(u, v):
    s = 0.0
    for a, b in zip(u, v):
        s += a * b
    return s


def dot_pairwise(u, v):
    """Pairwise summation of the products: error grows like log n
    roundings instead of n."""
    terms = [a * b for a, b in zip(u, v)]
    while len(terms) > 1:
        terms = [terms[i] + terms[i + 1] if i + 1 < len(terms) else terms[i]
                 for i in range(0, len(terms), 2)]
    return terms[0] if terms else 0.0


def dot_kahan(u, v):
    """Kahan-compensated dot: the lost low bits are carried, not dropped."""
    s, c = 0.0, 0.0
    for a, b in zip(u, v):
        y = a * b - c
        t = s + y
        c = (t - s) - y
        s = t
    return s


# ------------------------------------------------------------------- router
def multiply(A, B, method="auto"):
    """The routed product. method='auto' classifies first and takes the
    cheapest exact door; a named method forces that door."""
    m, k, n = _check_pair(A, B)
    if method == "naive":
        return multiply_naive(A, B)
    if method == "ikj":
        return multiply_ikj(A, B)
    if method == "blocked":
        return multiply_blocked(A, B)
    if method == "strassen":
        return strassen(A, B)
    if method == "sparse":
        return csr_to_dense(csr_matmat(to_csr(A), to_csr(B)))
    if method != "auto":
        raise ValueError(f"unknown method {method!r}")
    door = classify(A, B)["door"]
    if door == "zero":
        return [[0] * n for _ in range(m)]
    if door == "identity-left":
        return [row[:] for row in B]
    if door == "identity-right":
        return [row[:] for row in A]
    if door == "diagonal-left":
        return diagonal_multiply([A[i][i] for i in range(m)], B, "left")
    if door == "diagonal-right":
        return diagonal_multiply([B[j][j] for j in range(n)], A, "right")
    if door == "permutation-left":
        return permutation_multiply(A, B, "left")
    if door == "permutation-right":
        return permutation_multiply(B, A, "right")
    if door == "sparse-csr":
        return csr_to_dense(csr_matmat(to_csr(A), to_csr(B)))
    if door == "sparse-dense":
        return csr_dense(to_csr(A), B)
    if door == "strassen":
        return strassen(A, B)
    return multiply_ikj(A, B)


if __name__ == "__main__":
    A = [[1, 2], [3, 4]]
    B = [[5, 6], [7, 8]]
    C = multiply(A, B)
    print("door:", classify(A, B)["door"], "product:", C)
    print("certificate:", verify_product(A, B, C))
