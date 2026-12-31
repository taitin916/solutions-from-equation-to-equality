# Graph colouring family — closure map and one working tool (solution, not experiment)

Date: 2026-12-30.

## 1. Declaration (written before any result, then frozen)

- **Reservation, first line, both directions:** exact colouring outside
  the polynomial islands is bought with search, so a large hard
  instance can exceed any fixed budget; the tool then returns certified
  bounds and says so (censored), never a silent approximation. In the
  other direction, a timeout on one instance does not move any cell of
  the map: every cell below is decided by a theorem or by the exact
  engine inside its declared scope.
- **Question (γ, goal):** Can one tool close the whole graph-colouring
  family — every cell routed to its polynomial island (bipartite,
  chordal, 2-list, bipartite edge colouring by König), decided by its
  theorem (Brooks, Vizing, four colours, perfect graphs), or solved
  exactly by the general DSATUR engine — with every answer verified
  against brute force where brute force can reach?
- **Inclination (μ):** toward completion: classify first (which island,
  which theorem), route each instance to the cheapest exact route,
  spend search only where the map says search is the price, and build
  the unasked cells before re-entering the asked one (3-colouring as
  SAT, measured in an earlier work).
- **Archive (A):** prior work: graph colouring encoded as SAT
  (stage 19, 3-colouring original vs SAT encoding); the SAT family
  closure (Schaefer islands, exact engine, δ=0 over 18 cells) and the
  knapsack family closure (certified δ beside censored fraction) are
  the form this work follows. Solution mode: present the result as
  a solution in its scope, the measurement as its witness.
- **Reference / denominator (π):** brute-force enumeration in
  `verify.py`, written independently of the tool: all k^n assignments
  for colourings, all subsets for cliques and independent sets, all
  assignments of colours to edges for edge colouring. Denominators are
  per cell, never pooled.
- **Factor that moves:** the cell of the family (one cell at a time).
- **Factors held fixed:** exactness (no approximation anywhere; a
  heuristic colouring is only ever an upper bound beside a certified
  lower bound), verification route, seeds declared below, Python 3
  standard library only, one tool file `graph_coloring.py`.
- **Line type:** exactness gate, δmax = 0 for every correctness cell.
  The certified gap δ_cert = (upper − lower)/upper is reported beside
  censored_fraction at equal size wherever a budget can censor.
- **δmax:** 0. Any mismatch against brute force is a loss, reported.
- **Verification (V):** independent brute force; every returned
  colouring re-checked edge by edge; every χ confirmed by brute χ;
  fractional colouring confirmed by its LP certificates (primal
  weights on independent sets covering every vertex, dual weights
  with every independent set summing to at most 1, both sums equal to
  the value) and by known values (odd cycle 5/2, Petersen 5/2).
- **Control:** a deliberately corrupted instance in the data itself —
  one edge added to a bipartite graph to force an odd cycle, and one
  edge added to a 3-colourable instance to make it 4-chromatic — must
  change the answer, and V must see the change. Known-easy instances
  (trees, even cycles, complete graphs) must succeed; if they do not,
  the tool itself is broken.
- **Cells, unasked first:** (1) bipartite 2-colouring with odd-cycle
  certificate; (2) chordal recognition (MCS / perfect elimination
  ordering) and optimal colouring; (3) degeneracy, greedy and DSATUR
  heuristic bounds; (4) maximum clique exact (lower-bound engine);
  (5) chromatic number exact (DSATUR branch and bound); (6)
  k-colourability and precolouring extension; (7) list colouring
  exact, with the 2-list polynomial island (reduction to 2-SAT);
  (8) counting colourings and the chromatic polynomial (subset DP,
  coefficients by interpolation); (9) fractional chromatic number
  (LP over maximal independent sets, both certificates returned);
  (10) edge colouring exact and Vizing class (Δ or Δ+1); (11)
  bipartite edge colouring with Δ colours (König, constructive:
  regularise, peel perfect matchings); (12) total colouring exact;
  (13) equitable colouring exact; (14) square (distance-2) colouring;
  (15) perfect graphs (χ = ω on every induced subgraph, exact test at
  small n; split, bipartite and chordal generators as positives, odd
  hole and antihole as negatives); (16) Mycielski construction
  (triangle-free, χ = 3, 4, 5 with ω = 2) and Brooks' bound on random
  connected graphs; (17) reconfiguration of k-colourings (components,
  frozen colourings); (18) critical graphs (vertex- and edge-critical
  tests); (19) planar instances coloured with 4 colours (grids with
  diagonals, wheels; the four-colour theorem is the map entry, the
  tool's exact engine is the route); (20) random G(n,p) chromatic
  number measured against the first-moment independence prediction;
  (21) planted 3-colouring door (find rate vs average degree);
  (22) the polynomial islands at large n, timed. Then the asked cell
  re-enters through the same tool: 3-colourability is cell (6) at
  k = 3, no longer routed through SAT.
- **Sizes and seeds:** brute-force cells n in 6..14 (edge colouring
  m at most 11, total colouring n at most 7), at least 200 instances
  per cell, seeds 73000000 + cell*100000 + rep. Mycielski up to M5
  (23 vertices, χ = 5). Random χ: n = 28, p in {0.1, 0.3, 0.5, 0.7},
  50 instances each, exact. Planted door: n = 60, balanced planted
  3-colouring, average degree c in {4, 6, 8, 10}, 50 instances each,
  DSATUR heuristic first then exact search with a node budget of
  200,000 (censored counted, never dropped). Large islands:
  bipartite n = 2000, chordal n = 1000, 2-list n = 500, bipartite
  edge colouring 150+150 vertices, degeneracy n = 2000, each timed.
- **Calibration:** this is a solution work, not a discovery-governed
  experiment: the correctness cells are [known] theorems whose
  implementation is what is measured, so the calibration clause does
  not gate the freeze; the two genuinely [open] measurements are
  cells (20) and (21), declared with losing lines below. Given facts
  supply the theorems, not the implementation.
- **Predictions:** P1 [known theorem, open as implementation] every
  correctness cell matches brute force exactly, δ = 0, censored = 0.
  P2 [open] each polynomial island at large n finishes in under
  1 second through its polynomial route, not search. P3 [open] random
  G(28,p) exact χ: median ratio to the first-moment prediction
  n/α₁ (α₁ = largest k with C(n,k)(1−p)^{C(k,2)} ≥ 1) inside
  [0.8, 1.6] at every p. P4 [open] planted door: find rate (heuristic
  or exact within budget) at c = 4 at least 90%, and the censored
  fraction is reported beside it at every c; no prediction is made
  for c ≥ 8 beyond reporting. P5 [known] control: the corrupted
  instances change the answer and V catches both changes; Mycielski
  M5 has χ = 5 and ω = 2; Petersen χ = 3, χ_f = 5/2, edge-chromatic
  number 4 (class 2).
- **Losing condition:** any brute-force mismatch, any island routed to
  search or over its time line, a random-χ median ratio outside the
  declared band, a planted c = 4 find rate under 90%, or a control
  not caught — each reported as a loss in the report, not repaired
  silently. Censored cases count as censored_fraction beside δ,
  never dropped.

---
