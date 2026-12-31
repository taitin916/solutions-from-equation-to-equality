# Closest-pair family — closure map and one working tool (solution, not experiment)

Date: 2026-12-30.

## 1. Declaration (written before any result, then frozen)

- **Question (γ, goal):** Can one tool close the closest-pair family —
  every cell routed to its cheapest exact door (dimension, metric,
  groups, weights, geometry of the space itself), the boundary cells
  named where exactness gets expensive — with every answer carrying a
  checkable certificate and verified against an independent reference
  where a reference can reach?
- **Inclination (μ):** toward completion: classify the instance first
  (duplicates / 1-D / 2-D Euclidean / Lp / d-dimensional / grouped /
  weighted / toroidal / spherical / Hamming), route to the cheapest
  exact door, and close the unasked cells first.
- **Archive (A):** the family work of 2026-12-30 (knapsack, TSP,
  shortest path and the rest): closure map first, unasked cells first,
  one stdlib tool, certificate door before search, δ beside
  censored_fraction, solution mode (present the solution in its scope; the measurement is
  the witness).
- **Reference / denominator (π):** independent references inside
  `verify.py`, written separately from the tool: brute-force all-pairs
  enumeration for every closest / k-closest / threshold / all-nearest /
  diameter / grouped / weighted / toroidal / spherical / Hamming cell.
  Small cells: n in 4..40. Ties: any pair attaining the minimum value
  is a correct answer; the value is what is checked, and tie counts
  are checked separately on integer instances.
- **Factor that moves:** the cell of the family, one cell at a time.
- **Factors held fixed:** exactness (no approximation anywhere),
  Python 3 stdlib only, seeds declared below, δmax = 0 for every
  correctness cell. Squared distances are compared throughout the
  Euclidean doors, so integer inputs stay in exact integer arithmetic.
- **Line type:** exactness gate. Any mismatch against a reference is a
  loss, reported as it occurs, never repaired silently.
- **δmax:** 0. **δ** = mismatched answers / answers checked, per cell,
  denominators never pooled into one headline. Censored cases (a cell
  that cannot finish inside its declared cap) are reported as
  censored_fraction beside δ, never dropped.
- **Verification (V):** references above; plus the certificate check:
  a claimed pair (i, j) with claimed squared distance c is verified by
  an independent grid sweep that confirms the pair's own distance
  equals c and no pair in the set is closer than c, without trusting
  the solver. δ_cert = 0 on a true claim; on a false claim the
  verifier returns a witness pair that beats it.
- **Control:** two deliberate corruptions in the data itself must be
  caught by V: (a) a non-closest pair claimed as closest, (b) the true
  pair claimed with an inflated distance. Both must fail verification
  200/200. Duplicates (distance 0) and n < 2 are declared degenerate
  cells, not errors.
- **Cells, unasked first:** (1) certificate and δ_cert, with both
  corrupted controls; (2) duplicates, degenerate n < 2, collinear and
  integer-lattice ties with exact tie counting; (3) bichromatic /
  different-group closest pair; (4) weighted closest pair,
  min over pairs of dist + w_i + w_j; (5) k closest pairs in order;
  (6) all pairs within a threshold r, and their count; (7) all
  nearest neighbours (each point's closest other point); (8) diameter
  / farthest pair: 2-D convex hull + rotating calipers, and the
  d-dimensional dual-tree door; (9) dynamic insertions (incremental
  grid, rebuild on halving) and deletion by declared rebuild;
  (10) toroidal (periodic) closest pair; (11) spherical great-circle
  closest pair via chord distance; (12) Hamming closest pair for
  binary codes, with the block-pigeonhole threshold decision;
  (13) L1 / L-infinity / general Lp metrics; (14) d-dimensional exact
  dual kd-tree, with the dimension curse measured, not asserted;
  (15) 1-D sorted-adjacent door; (16) 2-D Euclidean divide and
  conquer, against brute force and against the incremental grid
  engine; (17) large scale, n = 200,000 uniform, certificate audited
  on the answer itself; (18) classification / router across all
  families above through the one tool.
- **Sizes and seeds:** correctness cells at least 200 instances each,
  seeds 75000000 + cell*100000 + rep, n in 4..40, families uniform /
  clustered / Gaussian / grid lattice / circle / collinear / integer /
  duplicates as each cell admits. Performance cells: divide and
  conquer distance-evaluation count at n = 20,000 uniform, 10
  instances, seeds 76000000+rep; brute-vs-divide-and-conquer timing
  crossover at n = 250 / 500 / 1000 / 2000, median of 5; dual kd-tree
  pair-evaluation fraction at n = 2,000 uniform in d = 2 / 4 / 8 / 16,
  5 instances each, seeds 76100000 + d*100 + rep; incremental grid
  mean neighbour checks per insertion at n = 20,000 uniform, 5
  instances, seeds 76200000+rep; diameter hull size and antipodal
  candidate count at n = 20,000 uniform in the square, 5 instances,
  seeds 76300000+rep; large n = 200,000 uniform timed once, seed
  76400000, certificate audited.
- **Predictions:** P1 [open as implementation] every correctness cell
  matches its reference exactly, δ = 0, censored_fraction = 0.
  P2 [known] δ_cert = 0 on exact answers and both corrupted claims
  are caught 200/200. P3 [open] divide and conquer at n = 20,000
  uniform uses at most 20n distance evaluations, median over the
  cell. P4 [open] divide and conquer is already faster than brute
  force at n = 500, median of 5 timings. P5 [open] the dimension
  curse is measurable in the dual kd-tree: pair-evaluation fraction
  at d = 16 is at least 10x the fraction at d = 2, same n = 2,000.
  P6 [open] incremental grid on uniform insertions averages at most
  15 neighbour checks per insertion at n = 20,000. P7 [open] diameter
  at n = 20,000 uniform in the square: hull size at most 120 and
  antipodal candidates at most 4x the hull size. P8 [open] large
  n = 200,000 divide and conquer finishes within 60 s with the
  certificate audit passing.
- **Losing condition:** any reference mismatch, any certificate that
  fails on an exact answer or passes on a corrupted one, or any of
  P3–P8 missing its line — each reported as a loss in the report.
  Timing lines are machine-relative; evaluation counts are not.

---
