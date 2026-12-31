# Matrix-multiplication family — closure map and one working tool

**Ali Sheikh — co-authored Humanity**

One tool (`matrix_mult.py`, standard library only) closes the
matrix-multiplication family: it classifies the instance first —
shape, density, diagonal / triangular / permutation / banded /
symmetric / identity / zero — routes it to the cheapest exact door,
and every claimed product can be checked without trusting the
multiplier: Freivalds' randomized check in O(k n^2) and an exact
residual for small products.

Inside it also: optimal matrix-chain ordering and execution, sparse
CSR doors (matvec, CSR×dense, CSR×CSR), structured doors (diagonal,
permutation, banded, Gram by symmetry), semirings (Boolean by
bitset, tropical min-plus, GF(p)), low-rank application without
forming the product, Kronecker matvec without forming it, matrix
powers by squaring, circulant and Toeplitz matvec, compensated
(Kahan) and pairwise dots measured against exact arithmetic, and
Strassen with a declared threshold and an exact multiplication count.

Start with `CLOSURE-MAP-EN.md` for the map and `REPORT-AR.md` for the
numbers; run `python3 verify.py` to reproduce every number. The
declaration in `DECLARATION-EN.md` was frozen before any run.

Reservation, once: exactness is bought with entry size, and float
products are only as good as their summation order — which is why the
certificate ships beside the product. Try it on your own matrices and
return with what you find.

My deficiency is that I cannot try this for you, so try it yourself.
