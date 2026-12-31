# Shortest-path family — closure map and one working tool (solution, not experiment)

Date: 2026-12-30.

## 1. Declaration (written before any result, then frozen)

- **Question (γ, goal):** Can one tool close the shortest-path family —
  every cell routed to its cheapest exact algorithm, the boundary
  cells named where the family stops being polynomial — with every
  answer carrying a checkable certificate and verified against an
  independent reference where a reference can reach?
- **Inclination (μ):** toward completion: classify the instance first
  (unweighted / 0–1 / small-integer / non-negative / DAG / negative /
  negative cycle), route to the cheapest exact door, and close the
  unasked cells first.
- **Archive (A):** the SAT and knapsack family work of 2026-12-30:
  closure map first, unasked cells first, one stdlib tool, certificate
  door before search, δ beside censored_fraction, solution mode (present the solution in
  its scope; the measurement is the witness).
- **Reference / denominator (π):** independent references inside
  `verify.py`: Floyd–Warshall written separately, Bellman–Ford written
  separately, and brute-force enumeration of simple paths for the
  path-set cells (k shortest, replacement, disjoint pair, widest,
  Pareto, constrained, longest simple). Small cells: n in 5..11.
- **Factor that moves:** the cell of the family, one cell at a time.
- **Factors held fixed:** exactness (no approximation anywhere),
  Python 3 stdlib only, seeds declared below, δmax = 0 for every
  correctness cell.
- **Line type:** exactness gate. Any mismatch against a reference is a
  loss, reported as it occurs, never repaired silently.
- **δmax:** 0. **δ** = mismatched answers / answers checked, per cell,
  denominators never pooled into one headline. Censored cases (a cell
  that cannot finish inside its declared cap) are reported as
  censored_fraction beside δ, never dropped.
- **Verification (V):** references above; plus the certificate check:
  distance labels d with d[s] = 0 and d[v] ≤ d[u] + w on every edge,
  and a tight s–t path of cost d[t], prove optimality in O(m) without
  trusting the solver. δ_cert = (path cost − d[t]) / max(1, |d[t]|).
- **Control:** a deliberately corrupted distance label (one label
  lowered in the data itself) must be caught by V; a planted negative
  cycle reachable from s must poison exactly the nodes reachable from
  the cycle (−∞), and an unreachable negative cycle must not poison
  s at all.
- **Cells, unasked first:** (1) classification/router, (2) certificate
  and δ_cert, (3) negative cycle: witness, −∞ set, unreachable cycle,
  (4) counting shortest paths (incl. zero-cycle = infinitely many),
  (5) lexicographically smallest shortest path, (6) k shortest loopless
  paths (Yen), (7) replacement paths / edge sensitivity slack,
  (8) two disjoint paths (Suurballe), (9) widest path and minimax-edge
  path, (10) multi-source, (11) all-pairs: Johnson vs Floyd–Warshall
  vs repeated BFS, (12) bicriteria Pareto paths (label-setting, cap
  declared), (13) resource-constrained shortest path (exact
  pseudo-polynomial DP), (14) longest path: DAG route and exact
  longest simple path for small n, (15) A* and bidirectional Dijkstra
  as point-to-point doors. Then the asked cells through the same tool:
  (16) BFS / 0–1 BFS / Dial / Dijkstra / DAG-DP / Bellman–Ford
  single-source, (17) large sparse non-negative instance.
- **Sizes and seeds:** correctness cells at least 200 instances each,
  seeds 73000000 + cell*100000 + rep, n in 5..11, directed and
  undirected, disconnected instances included. Performance cells:
  grid 201×201 bidirectional vs unidirectional settled count;
  geometric random n=5000, mean degree about 8, A* (Euclidean) vs
  Dijkstra settled count, 20 instances, seeds 74000000+rep;
  all-pairs n=150 at m≈600 (sparse) and m≈11000 (dense), median of 5
  timings; 0–1 weights n=20000, m≈80000, 0–1 BFS vs heap Dijkstra,
  median of 5; large sparse n=50000, m≈200000 Dijkstra timed once.
- **Predictions:** P1 [open as implementation] every correctness cell
  matches its reference exactly, δ = 0, censored_fraction = 0.
  P2 [known] certificate gap δ_cert = 0 on exact answers and the
  corrupted label is caught 200/200. P3 [open] bidirectional Dijkstra
  settles at most 0.70× the nodes unidirectional settles on the grid
  cell. P4 [open] A* settles at most 0.50× Dijkstra's nodes, median
  over the geometric cell. P5 [open] all-pairs crossover: Johnson
  faster at m≈600, Floyd–Warshall faster at m≈11000, same n=150.
  P6 [open] 0–1 BFS faster than heap Dijkstra on the 0–1 cell,
  median of 5. P7 [known] negative-cycle control behaves as declared.
- **Losing condition:** any reference mismatch, any certificate that
  fails on an exact answer or passes on the corrupted one, or any of
  P3–P6 missing its line — each reported as a loss in the report.
  Timing lines are machine-relative; settled-node counts are not.

---
