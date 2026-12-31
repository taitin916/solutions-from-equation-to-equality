# ILP family — closure map and one working tool (solution, not experiment)

Date: 2026-12-30.

## 1. Declaration

- **Reservation, once, both directions:** this package presents
  itself correct and complete in its declared scope; try it,
  discuss it with scientists, researchers or trusted sources, and
  return with what you find. A partial error, if found, is kept
  beside the work with the flawed line named.
- **Question (γ, goal):** Can one tool close the whole ILP family —
  LP, binary ILP, general integer, and mixed-integer; infeasible
  and unbounded told apart honestly; the polynomial islands
  (totally unimodular structure, single knapsack constraint,
  assignment) routed to their cheap doors; and the unasked cells
  (certificates, duals, Farkas, IIS, cuts, presolve, heuristics
  with a gap certificate, solution pool, counting optima,
  lexicographic second objective, decision with cutoff,
  alternative optima) answered beside the optimum — every answer
  exact (rational arithmetic) and verified against brute force or
  an independent LP solver where those can reach?
- **Inclination (μ):** toward completion: classify the instance
  first (structure decides the route), spend search only where the
  map says search is the price, and never return a number without
  its certificate — primal solution checked exactly, bound beside
  it, gap named.
- **Archive (A):** the family's known map, stated in the closure
  map: LP is polynomial (simplex in practice, ellipsoid /
  interior-point in theory); binary and general ILP are NP-hard
  even for feasibility, one knapsack constraint already; MILP
  NP-hard; totally unimodular matrices with integral right-hand
  sides give integral LP vertices (network matrices, interval
  matrices, bipartite incidence — assignment and transportation
  live there); knapsack has pseudo-polynomial DP in the capacity
  and meet-in-the-middle in n; branch-and-bound with LP bounds,
  cover cuts, presolve bound-tightening and probing, rounding /
  feasibility-pump heuristics, and dual / Farkas certificates are
  the standard exact machinery. Prior family closures 2026-12-30
  (SAT, knapsack, set cover, shortest path, scheduling, TSP, flow,
  matching, graph colouring, partitioning, factoring) set the
  form: map, one tool, frozen declaration, brute-force witness,
  
- **Reference / denominator (π):** brute-force enumeration over all
  integer assignments inside the declared bounds (continuous
  remainder, when present, settled by an independent LP solver,
  SciPy/HiGHS, used only inside `verify.py`, never by the tool);
  pure-LP cells against that same independent solver. Every ratio
  names this denominator.
- **Factor that moves:** the cell of the family (one cell at a
  time).
- **Factors held fixed:** exactness in every exact cell (rational
  arithmetic, no floating tolerance in the tool's verdicts),
  verification route, seeds declared below, Python 3 standard
  library only in the tool.
- **Line type:** exactness gate, δmax = 0 for every correctness
  cell. Heuristic cells: the returned incumbent must be exactly
  feasible and its gap certificate must bound the true optimum.
  Scale cells: declared time lines below.
- **δmax:** 0. Any mismatch against brute force is a loss,
  reported.
- **Verification (V):** independent brute force; every returned
  solution re-checked exactly (constraints, bounds, integrality,
  objective recomputed); every infeasible / unbounded verdict at
  small size confirmed by enumeration or the independent solver;
  dual certificates checked algebraically (dual feasibility,
  complementary slackness, objective equality); Farkas
  certificates checked algebraically; IIS checked by removing
  each member in turn; cuts checked valid on every brute-force
  feasible point; tightened bounds checked to contain every
  brute-force feasible point.
- **Control:** a deliberately corrupted instance (one right-hand
  side tightened in the data itself, and separately one objective
  coefficient raised) must change the optimum, and V must see the
  change; a planted feasible integer point must be matched or
  beaten; a corrupted certificate (one dual value perturbed, one
  solution coordinate perturbed) must be rejected by the checker.
- **Cells, unasked first:** (1) pure LP, min and max, all three
  senses, finite / infinite / free bounds; (2) binary ILP;
  (3) general bounded integer; (4) mixed-integer (integer +
  continuous); (5) infeasible — LP-infeasible, and
  LP-feasible-but-integer-infeasible; (6) unbounded — with an
  integer feasible point, and LP-unbounded with no integer point
  (verdict must be infeasible, not unbounded); (7) TU islands —
  network incidence, interval rows, bipartite incidence —
  integral answer from the LP door, route named; (8) single
  knapsack constraint by capacity DP and by meet-in-the-middle;
  (9) assignment by the Hungarian door, auto-detected and by
  helper; (10) cover cuts — validity on all feasible points and
  root-bound movement; (11) presolve bound-tightening and binary
  probing — tightened bounds contain all feasible points,
  infeasibility detected; (12) solution pool, all optima, and
  counting optima; (13) k best distinct solutions (binary);
  (14) lexicographic second objective; (15) decision with an
  objective cutoff — witness or proof of none; (16) LP duals,
  shadow prices and reduced costs with an algebraic certificate;
  (17) Farkas certificate for LP infeasibility; (18) IIS by
  deletion filter; (19) rounding / feasibility-pump heuristic
  with gap certificate; (20) alternative optima detection;
  (21) exact rational coefficients (fractions and decimal
  strings, no float drift). Then scale: (22) knapsack DP
  n=300, capacity 20000; assignment 120×120 Hungarian; sparse
  binary ILP n=60 with 30 constraints by branch-and-bound;
  each timed against its line.
- **Sizes and seeds:** brute-force cells n in 4..10 variables,
  m in 2..8 constraints, at least 200 instances per main cell
  (LP, binary, integer, MILP, TU, knapsack, pool / counting,
  lexicographic, decision, duals, cuts, presolve, heuristic),
  at least 100 for the verdict cells (infeasible, unbounded,
  Farkas, IIS, alternative optima, rational), seeds
  91000000 + cell·100000 + rep. Scale lines: knapsack DP under
  5 seconds, assignment under 5 seconds, sparse binary ILP
  under 30 seconds with the exact optimum or a named gap if the
  node budget is hit (censored, never hidden). Fresh-seed rerun
  of three cells with seeds 92000000+ must reproduce δ=0.
- **Predictions:** P1 [open as implementation] every exact cell
  matches brute force exactly, δ=0. P2 [open] the TU, knapsack
  and assignment instances take their named doors, not search,
  and return integral optima. P3 [open] the scale cells finish
  inside their lines. P4 [known theorem, open as implementation]
  dual and Farkas certificates verify algebraically; cover cuts
  are valid on every feasible point; tightened bounds contain
  every feasible point; the heuristic gap certificate bounds the
  true optimum. P5 [known] control: corrupted instances change
  the optimum and V catches it; corrupted certificates are
  rejected.
- **Losing condition:** any brute-force mismatch, any island
  routed to search, any scale cell over its line, any
  certificate that does not verify, any heuristic incumbent
  infeasible or gap certificate violated — each reported as a
  loss in the report, not repaired silently. Censored cases
  (node / time budget) count as censored_fraction beside δ,
  never dropped.

---
