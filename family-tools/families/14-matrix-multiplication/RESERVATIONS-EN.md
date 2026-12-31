# Reservations — last, symmetric

These reservations are the experiment's memory, kept last. They do not
negate the solution in its declared scope, and the solution does not
negate them. Try it first; if part of it is wrong, keep the part that
works and name the flawed line.

- Correctness cells are small (dimensions ≤ 14, Strassen ≤ 33)
  because the references are brute force; the large cells are timed
  and certificate-checked, not reference-checked entry by entry. The
  certificate is what carries exactness to scale, and it was itself
  control-tested (corrupted product caught 200/200).
- The first run failed the Strassen cell 57/220: an implementation
  bug in the M3 term (B12−B21 for B12−B22). It was fixed, the cell
  reran 220/220, and the failure is recorded in the report rather
  than buried. P1 therefore held on the rerun, not the first run.
- Three declared lines lost and stay lost: P4 (ikj ≤ 0.60× ijk at
  n = 180; measured 0.749 then 0.800 — in pure Python the loop-order
  gain is smaller than declared), P5 (sparse crossover at density
  0.50 flipped between runs, 1.43 then 0.92 — the doors are within
  load noise there), and P6 (chain ratio on the declared dims was
  0.34, not ≤ 0.20; the optimum is still 2.94× cheaper than
  left-to-right, but the declared line was wrong arithmetic about
  the declared dims).
- Timing lines are machine- and load-relative medians of 5; counted
  lines (Strassen multiplications, chain cost) are not. The Boolean
  baseline is a dense ikj product thresholded to 0/1, named as such.
- The router's sparse threshold (density ≤ 0.10) and Strassen
  threshold (auto at n ≥ 128, recursion to 16) are heuristics of
  this tool, not laws; instances near them may run faster through
  another door, which `method=` can force.
- Float entries: the tool measures summation error against exact
  arithmetic on the declared cell; it does not promise a bound for
  arbitrary float products. Strassen on floats changes rounding;
  exact entries are the safe door there.
- Exact integer/Fraction products grow entry size with dimension and
  exponent (A^1000 on a diagonal is exact and enormous); exactness
  is bought with size, declared once in the map.

The equation is neither claimed 100% right here nor 100% wrong:
declare the scope, try it, compare, and return with what you find.
