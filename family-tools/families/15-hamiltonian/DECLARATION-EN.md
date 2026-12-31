# Hamiltonian family — closure map and one working tool (solution, not experiment)

Date: 2026-12-30.

## 1. Declaration (written before any result, then frozen)

- **Question (γ, goal):** Can one tool close the Hamiltonian family —
  cycle and path, directed and undirected, existence, counting,
  weighted, constrained, grid, bipartite, tournament — routing every
  instance first to a checkable impossibility certificate or a
  sufficient-condition construction where one exists, and only then to
  exact search, with every answer verified against an independent
  reference where a reference can reach?
- **Inclination (μ):** toward completion: certificates before search,
  the unasked cells first, and a named exact door (subset DP or pruned
  backtracking) with censoring reported, never a silent heuristic
  answer presented as a decision.
- **Archive (A):** the family work of 2026-12-30 (SAT, knapsack,
  flow, scheduling, set cover, shortest path, TSP): closure map first,
  unasked cells first, one stdlib tool, certificate door before search,
  δ beside censored_fraction, report and package together to the main
  chat, solution mode (present the solution in its scope; the
  measurement is the witness), 
- **Reference / denominator (π):** an independent DFS enumeration
  reference inside `verify.py` (all Hamiltonian paths/cycles by direct
  extension, no DP table shared with the tool), plus direct
  certificate checkers written separately. Small cells: n in 5..9.
- **Factor that moves:** the cell of the family, one cell at a time.
- **Factors held fixed:** exactness (no approximation anywhere;
  heuristic success is a found cycle, heuristic failure is censored,
  never "impossible"), Python 3 stdlib only, seeds declared below,
  δmax = 0 for every correctness cell.
- **Line type:** exactness gate. Any mismatch against the reference is
  a loss, reported as it occurs, never repaired silently.
- **δmax:** 0. **δ** = mismatched answers / answers checked, per cell,
  denominators never pooled into one headline. Censored cases (a cell
  that cannot finish inside its declared cap) are reported as
  censored_fraction beside δ, never dropped.
- **Verification (V):** the DFS reference; plus two certificate
  checkers: a claimed cycle/path is checked edge by edge in O(n), and
  a claimed impossibility certificate (degree, disconnected,
  bipartite imbalance, toughness set, directed SCC / in-out degree)
  is re-derived from the graph alone.
- **Control:** a deliberately corrupted cycle (one vertex swapped in
  the data itself) must be caught by V; planted obstruction instances
  (a vertex of degree < 2, a bipartite imbalance, a toughness set)
  must be certified impossible without search, and the reference must
  confirm no Hamiltonian cycle exists in each.
- **Cells, unasked first:** (1) classification/router, (2) certificates
  both ways: cycle check and impossibility certificates with
  δ_cert-style audit, (3) counting Hamiltonian cycles and paths,
  (4) lexicographically smallest cycle/path, (5) path with specified
  endpoints (and free endpoints), (6) longest path and longest cycle
  (maximum vertices), (7) sufficient conditions with constructions:
  Dirac, Ore, Bondy–Chvátal closure, strongly connected tournament
  (Camion), Rédei tournament path, complete bipartite balance,
  (8) bipartite Hamiltonian with parity obstruction, (9) grid graphs
  with obstacles, (10) weighted: minimum/maximum weight cycle and
  path (the TSP door) and bottleneck cycle, (11) constraints:
  precedence-constrained path, forced and forbidden edges,
  (12) enumeration of k cycles under a declared cap, (13) pruned
  backtracking door for sparse instances beyond DP size,
  (14) rotation–extension construction for large dense/Dirac
  instances. Then the asked cells through the same tool:
  (15) existence decision, directed and undirected, by subset DP,
  (16) large planted instance solved and certificate-audited.
- **Sizes and seeds:** correctness cells at least 200 instances each,
  seeds 75000000 + cell*100000 + rep, n in 5..9, directed and
  undirected, densities spanning empty to complete, disconnected and
  planted-cycle instances included. Performance cells: rotation–
  extension on 50 Dirac instances n=120 (random graph conditioned on
  minimum degree at least n/2), seeds 76000000+rep; backtracking vs
  subset DP on 20 sparse planted instances n=20, mean degree about 4,
  seeds 76100000+rep, median times; counting DP vs DFS reference
  counting at n=12, 10 instances, median times; router certificate
  door on 200 random instances n=30, p=0.15, seeds 76200000+rep;
  large planted n=500 cycle with chords, certificate-audited.
- **Predictions:** P1 [open as implementation] every correctness cell
  matches its reference exactly, δ = 0, censored_fraction = 0.
  P2 [known] corrupted cycles are caught 200/200 and every issued
  impossibility certificate is sound against the reference.
  P3 [open] rotation–extension finds a Hamiltonian cycle in at least
  90% of the Dirac n=120 instances. P4 [open] pruned backtracking is
  faster than subset DP, median over the sparse planted n=20 cell.
  P5 [open] counting by subset DP is at least 20× faster than DFS
  reference counting at n=12, median. P6 [open] the certificate door
  alone decides at least 70% of the random n=30, p=0.15 instances
  (no search opened). P7 [known] sufficient-condition constructions
  (Dirac/Ore/tournament/complete bipartite) always verify.
- **Losing condition:** any reference mismatch, any certificate that
  fails on a true answer or passes on the corrupted one, any
  impossibility certificate issued for an instance that has a cycle,
  or any of P3–P6 missing its line — each reported as a loss in the
  report. Timing lines are machine-relative; counts are not.

---
