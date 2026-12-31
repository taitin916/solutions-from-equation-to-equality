# Matrix-multiplication family — closure map and one working tool (solution, not experiment)

Date: 2026-12-30.

## 1. Declaration (written before any result, then frozen)

- **Question (γ, goal):** Can one tool close the matrix-multiplication
  family — every cell routed to its cheapest exact door by shape,
  density, and structure, the boundary cells named where the family
  stops being a plain product — with every claimed product checkable
  without trusting the multiplier, and verified against an independent
  reference where a reference can reach?
- **Inclination (μ):** toward completion: classify the instance first
  (shape, density, diagonal / triangular / permutation / banded /
  symmetric / identity / zero, exact vs float entries, chain vs single
  product, semiring), route to the cheapest exact door, and close the
  unasked cells first.
- **Archive (A):** the family work of 2026-12-30 (SAT, knapsack,
  flow, matching, shortest path, and the rest): closure map first,
  unasked cells first, one stdlib tool, certificate door before speed,
  δ beside censored_fraction, report and package together to the main
  chat, solution mode (present the solution in its scope; the
  measurement is the witness). 
- **Reference / denominator (π):** independent references inside
  `verify.py`: a naive triple loop written separately, brute-force
  enumeration of all parenthesizations for the chain cell, exact
  `Fraction` arithmetic for the float-stability cell, and direct
  definitions for the semiring, Kronecker, low-rank, and structured
  cells. Small cells: dimensions in 1..14.
- **Factor that moves:** the cell of the family, one cell at a time.
- **Factors held fixed:** exactness (integer and Fraction entries are
  never rounded; float entries are measured against the exact value,
  never silently trusted), Python 3 stdlib only, seeds declared below,
  δmax = 0 for every correctness cell.
- **Line type:** exactness gate. Any mismatch against a reference is a
  loss, reported as it occurs, never repaired silently.
- **δmax:** 0. **δ** = mismatched answers / answers checked, per cell,
  denominators never pooled into one headline. Censored cases (a cell
  that cannot finish inside its declared cap) are reported as
  censored_fraction beside δ, never dropped.
- **Verification (V):** references above; plus the certificate door:
  Freivalds' randomized check AB = C in O(k n^2) for k trials (a wrong
  product passes one trial with probability at most 1/2 over {0,1}
  vectors, so k = 20 bounds a false pass by 2^-20), and an exact
  residual check for small claimed products. δ_cert = max |AB − C|
  entry over the exact reference, 0 on exact answers.
- **Control:** a deliberately corrupted product (one entry of C changed
  in the data itself) must be caught by Freivalds at k = 20 and by the
  exact residual; a dimension mismatch must be refused, never padded
  silently outside the declared Strassen padding, which is removed
  before returning.
- **Cells, unasked first:** (1) classification/router, (2) certificate:
  Freivalds + exact residual + corrupted-product control, (3) matrix
  chain ordering (optimal parenthesization DP) and executing the plan,
  (4) sparse doors: CSR matvec, CSR×dense, CSR×CSR (Gustavson),
  (5) structured doors: diagonal, permutation, triangular, banded,
  identity, zero, Gram A^T A by symmetry, (6) semirings: Boolean
  (bitset), tropical min-plus, GF(p) modular, (7) low-rank application
  (UV^T)B and (I + UV^T)x without forming the product, (8) Kronecker
  product and Kronecker matvec without forming it, (9) matrix powers
  by squaring, incl. power 0 and large exponents, (10) circulant and
  Toeplitz matvec by convolution structure, (11) float stability:
  naive vs pairwise vs Kahan-compensated dot against exact Fraction,
  (12) Strassen with declared threshold and multiplication count,
  (13) blocked / ikj loop order. Then the asked cells through the same
  tool: (14) dense rectangular product, matvec, outer product, (15)
  large dense and large sparse timing cells.
- **Sizes and seeds:** correctness cells at least 200 instances each,
  seeds 75000000 + cell*100000 + rep, dimensions in 1..14, integer
  entries in −9..9 unless a cell declares otherwise, rectangular and
  degenerate shapes included. Performance cells: dense n = 180, ijk
  vs ikj vs blocked, median of 5; sparse n = 300 at density 0.01 and
  density 0.50, CSR×CSR vs dense ikj, median of 5; Boolean n = 400 at
  density 0.10, bitset vs naive, median of 5; Kronecker 30×30 ⊗ 30×30
  matvec, formed vs unformed, median of 5; Strassen multiplication
  count at n = 64, threshold 16, counted not timed; chain cell on
  declared skewed dimensions [200, 2, 200, 2, 200] counted, not timed.
- **Predictions:** P1 [open as implementation] every correctness cell
  matches its reference exactly, δ = 0, censored_fraction = 0.
  P2 [known] Freivalds at k = 20 accepts every true product and
  catches the corrupted product 200/200; δ_cert = 0 on exact answers.
  P3 [open] Strassen at n = 64, threshold 16, uses at most 0.80× the
  scalar multiplications of the naive product, counted exactly.
  P4 [open] ikj is at most 0.60× the ijk time at dense n = 180,
  median of 5. P5 [open] sparse crossover: CSR×CSR beats dense ikj at
  density 0.01 and loses to it at density 0.50, same n = 300, median
  of 5. P6 [open] optimal chain cost on [200, 2, 200, 2, 200] is at
  most 0.20× the left-to-right cost, counted exactly, and never worse
  than left-to-right on any correctness instance. P7 [open] Boolean
  bitset product is at most 0.20× the naive Boolean time at n = 400,
  density 0.10, median of 5. P8 [open] unformed Kronecker matvec is
  at most 0.30× the formed-product matvec time at 30×30 ⊗ 30×30,
  median of 5. P9 [open] on the declared ill-conditioned dot cell
  (one huge term, many tiny terms, exact Fraction reference), the
  Kahan-compensated error is at most the naive error in median.
- **Losing condition:** any reference mismatch, any certificate that
  fails on a true product or passes on the corrupted one, or any of
  P3–P9 missing its line — each reported as a loss in the report.
  Timing lines are machine-relative; counted lines (P3, P6) are not.

---

Results live in `REPORT-AR.md`; every number there comes from
`verify.py`, which also writes `results.json` and `results.csv`.
