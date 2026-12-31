# Set Cover family — closure map and one working tool (solution, not experiment)

Date: 2026-12-30.

## 1. Declaration (written before any result, then frozen)

- **Question (γ, goal):** Can one tool close the whole Set Cover
  family — every cell either routed to its polynomial island
  (interval sets, laminar family, set size at most 1, frequency 1,
  small universe) or solved exactly by the general engine, with the
  approximation cells carrying a checkable certificate — and every
  answer verified against brute force where brute force can reach?
- **Inclination (μ):** toward completion: classify the instance
  first (structure decides the route), spend search only where the
  map says search is the price, and never return an approximation
  without a lower-bound certificate beside it.
- **Archive (A):** the family's known map, stated in the closure
  map: NP-hard in general (decision, weighted, exact cover,
  hitting set, maximum coverage, partial cover, multicover);
  polynomial islands above; greedy H_n approximation and the
  (1−o(1))·ln n inapproximability threshold; frequency-f gives an
  f-approximation by LP rounding; set size at most 2 is edge
  cover, polynomial by matching (the tool still solves it exactly
  through its engine and says so); parameterized branching on an
  element for small k. Prior work: graph colouring / exact
  cover / Sudoku deficiency work 2026-12-22 (exact cover entered
  there as a guest; here it is a cell of its own family), SAT and
  knapsack family closures 2026-12-30 (same form).
- **Reference / denominator (π):** brute-force enumeration over all
  2^m subfamilies for m at most 16; exact optima, counts and
  verdicts from it. Every ratio names this denominator.
- **Factor that moves:** the cell of the family (one cell at a time).
- **Factors held fixed:** exactness in every exact cell (no
  approximation smuggled in), verification route, seeds declared
  below, Python 3.12 standard library only, costs non-negative
  integers in verification (the tool accepts non-negative numbers).
- **Line type:** exactness gate, δmax = 0 for every correctness
  cell. Approximation cells: the declared theorem bound is the
  line (greedy at most H_n · OPT; maximum-coverage greedy at
  least (1−1/e) · OPT; certificate lower bound at most OPT).
- **δmax:** 0. Any mismatch against brute force is a loss, reported.
- **Verification (V):** independent brute force; every returned
  cover re-checked element by element (covers, exactness,
  disjointness, demands, budget); every infeasible verdict at
  small m confirmed by enumeration; certificates checked against
  the brute-force optimum.
- **Control:** a deliberately corrupted instance (one set emptied
  in the data itself, and separately one cost raised) must change
  the optimum, and V must see the change; a planted cover must be
  found at its planted cost or below; an instance with an
  uncoverable element must be reported infeasible, never covered.
- **Cells, unasked first:** (1) weighted minimum cost, (2)
  unweighted minimum cardinality, (3) decision — at most k sets /
  within budget, with witness, (4) exact cover, weighted and
  existence, (5) hitting set (the dual), (6) budgeted maximum
  coverage, by sets and by cost, (7) partial cover — cover at
  least t elements at minimum cost, (8) set multicover — every
  element at least r times, (9) counting covers and counting
  minimum covers, (10) greedy approximation with dual-fitting /
  packing lower-bound certificate, and maximum-coverage greedy,
  (11) interval sets — polynomial DP route, (12) laminar family —
  polynomial DP route, (13) set size at most 2 (edge cover) and
  at most 1, (14) bounded frequency, frequency 1 and 2 (vertex
  cover), (15) small-universe subset DP route, (16) reductions —
  essential, dominated, duplicate, empty and zero-cost sets,
  infeasible instances, (17) parameterized decision for small k
  by branching on an element. Then scale: (18) large islands and
  greedy timed; general exact engine on random instances beyond
  brute-force reach, cross-checked by an independent second route
  (subset DP where the universe allows, certificate bounds
  everywhere).
- **Sizes and seeds:** brute-force cells n in 5..13, m in 6..16,
  at least 200 instances per cell, seeds 81000000 + cell·100000 +
  rep. Islands at scale: interval n=2000, m=2000; laminar n=2000;
  greedy n=5000, m=5000; each timed, line 2 seconds. General
  engine: 20 random instances n=40, m=80, set size 5..8, line
  10 seconds each, optimum cross-checked against the packing /
  dual lower bound and a second independent exact route on the
  same instance with the universe restricted where needed — if
  the second route cannot reach, the certificate gap is reported
  as the number, not hidden. Fresh-seed rerun of three cells with
  seeds 82000000+ must reproduce δ=0.
- **Predictions:** P1 [open as implementation] every exact cell
  matches brute force exactly, δ=0. P2 [open] interval and
  laminar routes are taken (not search) and finish the large
  islands under the 2-second line; greedy likewise. P3 [open]
  the general engine solves all 20 random n=40 instances under
  the 10-second line. P4 [known theorem, open as implementation]
  greedy never exceeds H_n · OPT, its certificate lower bound
  never exceeds OPT, maximum-coverage greedy never falls below
  (1−1/e) · OPT. P5 [known] control: the corrupted instances
  change the optimum and V catches it; the uncoverable instance
  is infeasible.
- **Losing condition:** any brute-force mismatch, any island
  routed to search or over its time line, any random instance
  unsolved within its line, any theorem bound violated — each
  reported as a loss in the report, not repaired silently.
  Censored cases (timeouts) count as censored_fraction beside δ,
  never dropped.

---
