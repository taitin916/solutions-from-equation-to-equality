# Matrix-multiplication family — closure map

**Ali Sheikh — co-authored Humanity**

The family is closed by classification and a tool. Every product
announces its own cheapest exact door through three questions — what
shape, how dense, and what structure (diagonal, triangular,
permutation, banded, symmetric, identity, zero) — and
`matrix_mult.py` recognises the door and routes the instance to it.
Every claimed product carries its own check: Freivalds' randomized
verification in O(k n^2), with a wrong product passing k = 20 trials
with probability at most 2^-20, and an exact residual for small
products. The unasked cells were built first; the asked cells re-enter
through the same tool. Where the family stops being a plain product —
a chain, a semiring, a structure that should never be formed — the map
says so on the same line, with the exact route that still answers it
in its scope.

| # | Cell | Status | Route in the tool |
|---:|---|---|---|
| 1 | classification / router | linear scan | `classify()` names the door before any multiplying |
| 2 | certificate | O(k n^2) randomized; exact for small | `freivalds()`, `exact_residual()`, `verify_product()` |
| 3 | matrix chain ordering | polynomial DP | `chain_order()` optimal parenthesization, `chain_multiply()` executes it |
| 4 | sparse | output-sensitive | CSR matvec, CSR×dense, CSR×CSR (Gustavson) |
| 5 | structured | O(mn) or better | diagonal, permutation, banded matvec, Gram A^T A by symmetry |
| 6 | semirings | polynomial | Boolean by bitset, tropical min-plus, GF(p) modular |
| 7 | low-rank application | never forms m×m | `(UV^T)B = U(V^T B)`, `(I + UV^T)x = x + U(V^T x)` |
| 8 | Kronecker | matvec without forming | vec identity `(A⊗B)x = vec(B X A^T)` |
| 9 | matrix powers | O(log e) products | binary exponentiation, A^0 = I, negative refused as inversion |
| 10 | circulant / Toeplitz | O(n^2) by structure | convolution-form matvec, exact entries |
| 11 | float stability | measured, never trusted | naive vs pairwise vs Kahan dot against exact Fraction |
| 12 | Strassen | n^log2(7) multiplications | declared threshold, padding removed, count exact |
| 13 | blocked / ikj order | same arithmetic | row-walking and tiled loop orders |
| 14 | dense rectangular, matvec, outer | polynomial | routed product, exact int/Fraction entries stay exact |
| 15 | large dense / sparse | polynomial | timed cells; sparse crossover measured, not assumed |

Named next steps, not hidden: FFT-based circulant/Toeplitz matvec for
float entries at large n; Winograd's variant and sparse Strassen
hybrids; distributed / GPU tiling, which is a hardware door, not an
arithmetic one; approximate low-rank truncation with a declared error
budget, beside the exact low-rank door already here. Each is a step
with a name, not a hole in the map: every cell above is decided, and
the tool answers each one exactly within its declared scope.

Reservation, once: exactness is bought with entry size — integer and
Fraction products stay exact but their entries grow, and float
products are only as good as their summation order, which is why the
certificate and the compensated door ship beside the product. Try it
on your own matrices and return with what you find.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
