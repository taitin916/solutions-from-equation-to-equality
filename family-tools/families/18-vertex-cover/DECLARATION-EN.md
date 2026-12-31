# Vertex Cover family — closure map and one working tool (solution, not experiment)

Date: 2026-12-30.

## 1. Declaration (written before any result, then frozen)

- **Question (γ, goal):** Can one tool close the whole Vertex Cover
  family — every cell either routed to its polynomial island
  (bipartite, tree/forest, chordal/interval, bounded treewidth,
  maximum degree at most 2) or solved exactly by the general
  engine, with approximation and LP cells carrying a checkable
  lower-bound certificate — and every answer verified against
  brute force where brute force can reach?
- **Inclination (μ):** toward completion: classify the instance
  first (structure decides the route), kernelize before search,
  spend branching only where the map says branching is the price,
  and never return an approximation without a matching or dual
  certificate beside it.
- **Archive (A):** the family's known map, stated in the closure
  map: NP-hard in general (unweighted, weighted, decision,
  partial, connected, total, counting, hypergraph hitting set for
  uniformity at least 3); complement is maximum independent set
  (minimum cover = n − α), and maximum clique on the complement;
  polynomial islands above (König for bipartite, weighted
  bipartite by minimum cut, tree DP, chordal weighted independent
  set by perfect elimination ordering, treewidth DP, paths/cycles
  for degree at most 2); edge cover = n − maximum matching when
  no vertex is isolated; LP relaxation half-integral with
  Nemhauser–Trotter persistency, rounding and primal–dual and
  maximal-matching 2-approximations, and the Unique Games
  threshold that no (2−ε)-approximation exists unless UGC fails;
  parameterized decision FPT in k with a 2k-vertex kernel from a
  maximal matching. Prior work: set-cover family closure
  2026-12-30 (vertex cover entered there as frequency 2; here it
  is a family of its own), matching and graph-colouring family
  closures 2026-12-30 (same form).
- **Reference / denominator (π):** brute-force enumeration over all
  2^n vertex subsets for n at most 15; exact optima, counts and
  verdicts from it. Every ratio names this denominator.
- **Factor that moves:** the cell of the family (one cell at a time).
- **Factors held fixed:** exactness in every exact cell (no
  approximation smuggled in), verification route, seeds declared
  below, Python 3 standard library only, weights non-negative
  integers in verification (the tool accepts non-negative numbers),
  simple graph after deduplication, a self-loop forcing its vertex
  into every cover.
- **Line type:** exactness gate, δmax = 0 for every correctness
  cell. Approximation cells: the declared theorem bound is the
  line (matching and primal–dual and LP rounding at most
  2 · OPT; every certificate lower bound at most OPT; kernel
  decision verdict identical to the original verdict).
- **δmax:** 0. Any mismatch against brute force is a loss, reported.
- **Verification (V):** independent brute force; every returned
  cover re-checked edge by edge (coverage, connectivity where
  claimed, totality where claimed, budget, cardinality); every
  infeasible verdict at small n confirmed by enumeration;
  certificates checked against the brute-force optimum; island
  routes checked to be the route actually taken, not search.
- **Control:** a deliberately corrupted instance (one edge added
  in the data itself, and separately one weight raised) must move
  the optimum in the declared direction, and V must see the
  change; a planted cover must be found at its planted size or
  below; a total-cover instance with an isolated vertex must be
  reported infeasible, never covered.
- **Cells, unasked first:** (1) weighted minimum, (2) unweighted
  minimum, (3) decision — at most k vertices / within budget,
  with witness, (4) maximum independent set by complement and
  maximum clique on the complement graph, (5) bipartite
  unweighted by König (maximum matching), (6) bipartite weighted
  by minimum cut, (7) tree/forest DP weighted and unweighted,
  (8) chordal and interval graphs by perfect elimination
  ordering, weighted, (9) bounded treewidth by decomposition DP
  (grids and random graphs), (10) maximum degree at most 2
  (paths and cycles), (11) kernelization (isolated and leaf
  rules, maximal-matching 2k kernel) plus parameterized decision
  by bounded search tree for small k, (12) LP relaxation:
  half-integral optimum, lower bound, persistency, rounding,
  (13) approximations with certificates: maximal matching,
  primal–dual weighted, LP rounding, and degree-greedy measured
  without a guarantee claimed, (14) counting vertex covers,
  minimum covers, independent sets and maximal independent sets,
  (15) partial vertex cover — most edges covered by k vertices,
  and fewest vertices covering at least t edges, (16) connected
  vertex cover, (17) total vertex cover, (18) edge cover,
  (19) hypergraph vertex cover (hitting set, uniformity 3 and 4),
  (20) reductions and edge cases: isolated vertices, leaves,
  self-loops, duplicate edges, zero weights, empty graph,
  complete graph, infeasible total cover. Then scale: (21) large
  islands timed (bipartite, tree, chordal, LP by flow), a large
  sparse graph with a planted small cover decided by kernel plus
  bounded search, grids by treewidth DP, and the general exact
  engine on random graphs beyond brute-force reach, its optimum
  cross-checked against the LP/matching lower bound and a second
  independent exact route (complement maximum-clique branch and
  bound) on the same instance.
- **Sizes and seeds:** brute-force cells n in 6..15, at least 200
  instances per cell, seeds 83000000 + cell·100000 + rep. Islands
  at scale: bipartite n=2000, m≈6000; tree n=20000; chordal
  n=5000; LP n=1000, m≈4000; each timed, line 5 seconds. Planted
  kernel instance: n=5000 sparse with planted cover k=12, line
  5 seconds. Grid 12×12 by treewidth DP, line 10 seconds.
  General engine: 20 random graphs n=70, edge probability 0.06,
  line 10 seconds each, optimum cross-checked by the second
  route; if the second route cannot reach, the certificate gap
  is reported as the number, not hidden. Fresh-seed rerun of
  three cells with seeds 84000000+ must reproduce δ=0.
- **Predictions:** P1 [open as implementation] every exact cell
  matches brute force exactly, δ=0. P2 [open] island routes are
  taken (not search) and finish the large islands under their
  time lines. P3 [open] the general engine solves all 20 random
  n=70 instances under the 10-second line and the second route
  agrees on all 20. P4 [known theorem, open as implementation]
  no 2-approximation exceeds 2 · OPT, no certificate lower bound
  exceeds OPT, LP optimum is half-integral and at most OPT, and
  the kernel preserves the decision verdict. P5 [known] control:
  the corrupted instances move the optimum as declared and V
  catches it; the isolated-vertex total cover is infeasible.
  P6 [open] the planted k=12 cover in n=5000 is decided by
  kernel plus bounded search under the 5-second line, and the
  12×12 grid is solved by treewidth DP under 10 seconds.
- **Losing condition:** any brute-force mismatch, any island
  routed to search or over its time line, any random instance
  unsolved within its line or disagreed on by the second route,
  any theorem bound violated — each reported as a loss in the
  report, not repaired silently. Censored cases (timeouts) count
  as censored_fraction beside δ, never dropped.

---
