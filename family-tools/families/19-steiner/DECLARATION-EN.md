# Steiner family — closure map and one working tool (solution, not experiment)

Date: 2026-12-30.

## 1. Declaration (written before any result, then frozen)

- **Reservation, first line, both directions:** exactness here is
  bought with terminal count, subset size, or enumeration size, and
  the approximation certificate is only as strong as its lower bound;
  the tool names its door and its censoring, and the measurement
  below is the witness, not a promise beyond the declared scope.
- **Question (γ, goal):** Can one tool close the Steiner family —
  graph, directed, node-weighted, prize-collecting, forest, group,
  quota, Euclidean, rectilinear, bounded-degree and survivable
  cells — each routed to its cheapest exact door where one is
  reachable, and otherwise to a named approximation carrying a
  lower-bound certificate, with every answer verified against an
  independent reference where a reference can reach?
- **Inclination (μ):** toward completion: classify the instance
  first (kind, terminal count k, n, m, weight sign, tree graph,
  terminal fraction), route to the cheapest exact door, and close
  the unasked cells first.
- **Archive (A):** the SAT, knapsack, TSP, shortest-path, matching,
  flow, cuts, colouring and sibling family work of 2026-12-30:
  closure map first, unasked cells first, one stdlib tool,
  certificate door before search, δ beside censored_fraction,
  solution mode
  (present the solution in its scope; the measurement is the
  witness). No publishing, no commit, no push.
- **Reference / denominator (π):** independent references inside
  `verify.py`: brute-force enumeration of edge subsets (undirected
  connectivity, directed reachability, node-weighted cost, forest
  demands, group hitting, quota profit, degree bound, bridgeless
  survivable check), analytic Fermat cost plus an independent
  numeric Weber optimisation for Euclidean triples, and brute force
  on the Hanan grid for rectilinear. Small cells: n in 6..11,
  m at most 16 for subset references. Denominators are per cell,
  never pooled into one headline.
- **Factor that moves:** the cell of the family, one cell at a time.
- **Factors held fixed:** exactness inside every exact door (no
  approximation anywhere it is not named), Python 3 stdlib only,
  non-negative weights in graph cells (negative weights are named
  out of scope by the router, not solved silently), integer weights
  1..20 in exact graph cells, seeds declared below, δmax = 0 for
  every correctness cell.
- **Line type:** exactness gate. Any mismatch against a reference
  is a loss, reported as it occurs, never repaired silently.
- **δmax:** 0. **δ** = mismatched answers / answers checked, per
  cell. Censored cases (a cell that cannot finish inside its
  declared cap: exact budget 3^k·n ≤ 12,000,000 for Dreyfus–Wagner,
  enumeration m ≤ 24) are reported as censored_fraction beside δ,
  never dropped. For approximation answers δ_cert =
  (UB − LB) / max(1, UB), with LB a proved lower bound (dual-ascent
  moat dual, metric-closure MST bound, or Euclidean Steiner-ratio
  bound), auditable without trusting the heuristic.
- **Verification (V):** references above; plus the certificate
  check: a returned tree must connect every terminal, be acyclic
  after pruning, have leaves only at terminals, and its recomputed
  cost must equal the claimed cost, with LB ≤ cost. A corrupted
  tree (one tree edge deleted in the data itself, or cost
  understated) must be caught by V.
- **Control:** corrupted-tree control above, 200 instances;
  disconnected terminals must return infeasible, never a tree;
  negative-weight instance must be named out of scope by the
  router; an instance with k ≤ 1 costs 0.
- **Cells, unasked first:** (1) classification/router, (2)
  certificate LB/UB and δ_cert with corrupted control, (3)
  counting optimal trees and lexicographically smallest optimal
  edge set (enumeration door, #Steiner is #P-hard in general),
  (4) k-best distinct trees (enumeration door), (5) replacement
  cost per tree edge and sensitivity slack per non-tree edge
  (forbidden-edge and contracted-edge exact reruns), (6)
  prize-collecting rooted Steiner tree, exact over terminal
  subsets, (7) node-weighted Steiner tree, exact by node
  splitting, (8) directed Steiner arborescence, exact subset DP,
  (9) Steiner forest, exact by partition DP over demand pairs,
  plus primal–dual (Goemans–Williamson moat) approximation with
  dual lower bound, (10) group Steiner tree, exact subset DP,
  (11) quota / k-Steiner tree, exact over terminal subsets,
  (12) bounded-degree and survivable 2-edge-connected Steiner
  tree (enumeration door, both NP-hard), (13) Euclidean Steiner
  tree: Fermat triple exact, triple-insertion heuristic with
  Steiner-ratio lower bound for general k, (14) rectilinear
  Steiner tree, exact on the Hanan grid, (15) polynomial doors:
  k ≤ 2 shortest path, k = n MST, tree graph union of paths,
  router must name each. Then the asked cell through the same
  tool: (16) graph Steiner tree: exact Dreyfus–Wagner inside its
  budget, otherwise best of metric-closure MST, shortest-path
  heuristic multi-start, and primal–dual, with δ_cert measured;
  exact scaling timed. (17) large sparse approximation with
  certificate audit.
- **Sizes and seeds:** correctness cells at least 200 instances
  each, seeds 75000000 + cell·100000 + rep, n in 6..11, k in
  2..min(n,7), disconnected instances included where the cell
  admits them. Approximation-gap cell: random geometric graph
  n=80, mean degree about 8, k=10, 40 instances, seeds
  76000000+rep, exact optimum by Dreyfus–Wagner inside budget or
  the instance is censored and counted. Euclidean cell: k=30
  random points in the unit square, 20 instances, seeds
  76100000+rep. Exact scaling: n=120, m≈480, k=10, median of 5
  timings, seeds 76200000+rep. Large sparse: n=10000, m≈40000,
  k=100, approximation timed once, seed 76300000.
- **Predictions:** P1 [open as implementation] every correctness
  cell matches its reference exactly, δ = 0, censored_fraction = 0
  inside declared caps. P2 [known] corrupted tree caught 200/200;
  LB ≤ OPT ≤ UB on every approximation instance checked against
  exact OPT; metric-closure MST cost at most 2(1−1/k)·OPT.
  P3 [open] median δ_cert of the best-of approximation on the
  geometric gap cell at most 0.25. P4 [open] median primal–dual
  dual gap (OPT−LB)/OPT at most 0.15 on the same cell.
  P5 [open] Euclidean insertion heuristic improves on Euclidean
  MST cost by at least 3% at the median on the k=30 cell, and
  median δ_cert at most 0.10. P6 [open] exact Dreyfus–Wagner at
  n=120, k=10 finishes in at most 5 seconds at the median.
  P7 [open] large sparse approximation at n=10000, k=100 finishes
  in at most 30 seconds with a valid certificate audit.
  P8 [known] Euclidean triple cost equals the analytic Fermat
  cost; rectilinear Hanan optimum at most rectilinear MST cost.
- **Calibration:** not applicable as discovery — this is a
  solution work; the open predictions are performance and gap
  lines that can lose, marked [open] above, and every [known]
  line is a theorem or a control, not measured as discovery.
- **Losing condition:** any reference mismatch, any certificate
  that fails on an exact answer or passes on the corrupted one,
  any LB above OPT, or any of P3–P7 missing its line — each
  reported as a loss in the report. Timing lines are
  machine-relative; gap ratios are not.

---
