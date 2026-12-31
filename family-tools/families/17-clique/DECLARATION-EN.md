# Clique family — closure map and one working tool (solution, not experiment)

Date: 2026-12-30.

## 1. Declaration (written before any result, then frozen)

- **Reservation, first line, both directions:** exact clique outside
  the polynomial islands is bought with search, so a large hard
  instance can exceed any fixed budget; the tool then returns a
  certified interval [lower, upper] with δ_cert beside the censored
  flag and says so, never a silent approximation. In the other
  direction, a timeout on one instance does not move any cell of the
  map: every cell below is decided by a theorem, by a polynomial
  island route, or by the exact engine inside its declared scope.
- **Question (γ, goal):** Can one tool close the whole clique family
  — maximum clique, k-clique, the complement duals (maximum
  independent set, minimum vertex cover), weighted forms, maximal
  clique enumeration and counting, clique cover and edge clique
  cover, the polynomial islands (chordal, interval, split,
  bipartite, bounded degeneracy), parameterised k-clique counting,
  reductions, small Ramsey numbers, clique percolation, and a
  heuristic that always carries its certified gap — with every
  answer verified against brute force where brute force can reach?
- **Inclination (μ):** toward completion: classify first (which
  island, which dual, which bound), route each instance to the
  cheapest exact route, spend search only where the map says search
  is the price, and build the unasked cells before re-entering the
  asked one (maximum clique itself, measured as a lower-bound engine
  inside the graph-colouring family).
- **Archive (A):** prior work: the graph-colouring family closure
  (maximum clique as cell 4, the ω lower-bound engine; clique cover
  is colouring of the complement, so that engine returns here as a
  dual), the SAT family closure (the k-clique SAT encoding is cell
  17 here), and the knapsack family closure (certified δ beside
  censored fraction) are the form this work follows. Solution
  mode: present the result as a solution in its scope, the
  measurement as its witness.
- **Reference / denominator (π):** brute-force enumeration in
  `verify.py`, written independently of the tool: all subsets for
  clique / independent set / vertex cover / weighted forms, subset
  DP for clique cover, set-cover DP for edge clique cover, all
  assignments for the SAT encoding, an independently ordered
  backtrack for the Ramsey non-existence cell. Denominators are per
  cell, never pooled.
- **Factor that moves:** the cell of the family (one cell at a time).
- **Factors held fixed:** exactness (no approximation anywhere; a
  heuristic clique is only ever a lower bound beside a certified
  colouring upper bound), verification route, seeds declared below,
  Python 3 standard library only, one tool file `clique.py`.
- **Line type:** exactness gate, δmax = 0 for every correctness cell.
  The certified gap δ_cert = (upper − lower)/upper is reported beside
  censored_fraction at equal size wherever a budget can censor.
- **δmax:** 0. Any mismatch against brute force is a loss, reported.
- **Verification (V):** independent brute force; every returned
  clique re-checked edge by edge; every ω confirmed by brute ω;
  every enumeration compared as a set against brute maximal cliques;
  Ramsey constructions re-checked pair by pair and non-existence
  re-searched with a different variable order; heuristic gaps
  re-derived from the returned colouring partition.
- **Control:** a deliberately corrupted instance in the data itself —
  one edge removed from a K5 (ω must drop 5 to 4) and one edge added
  back (ω must return to 5), and one edge added to a bipartite graph
  to create a triangle (ω 2 to 3, bipartite route must refuse) —
  must change the answer, and V must see each change. Known-easy
  instances (empty graph, complete graph, tree, even cycle) must
  succeed; if they do not, the tool itself is broken.
- **Cells, unasked first:** (1) k-clique decision with witness, and
  a colouring-bound certificate when the bound already excludes k;
  (2) maximum independent set exact (complement dual); (3) minimum
  vertex cover exact, with the König bipartite route constructive
  (maximum matching, alternating reachability); (4) weighted maximum
  clique exact (non-negative weights declared; empty clique allowed);
  (5) weighted maximum independent set and minimum weight vertex
  cover; (6) maximal clique enumeration (Bron–Kerbosch with pivot,
  degeneracy ordering); (7) counting maximum cliques and listing all
  of them; (8) minimum clique cover exact (colouring the
  complement); (9) edge clique cover exact at small n (set cover
  over maximal cliques); (10) chordal island (MCS perfect
  elimination ordering, ω from the ordering, maximal cliques from
  the ordering); (11) interval island (sweep line, ω is the maximum
  overlap); (12) split island (degree-sequence recognition,
  constructive partition, ω from the partition); (13) bipartite
  island (ω at most 2 with the edge as witness, MIS/VC by König);
  (14) bounded-degeneracy route (degeneracy ordering, search only
  inside later-neighbour sets); (15) parameterised k-clique counting
  and enumeration for k = 3, 4, 5 by degeneracy orientation;
  (16) reductions verified as equivalences (clique / independent set
  / vertex cover by complement, k-clique to SAT clauses);
  (17) small Ramsey numbers R(3,3) = 6 and R(3,4) = 9 (construction
  plus exhaustive non-existence search one vertex above);
  (18) clique percolation communities for k = 3 (3-cliques sharing
  an edge are adjacent; components returned); (19) heuristic clique
  (greedy plus 1-swap local search) always beside its certified
  colouring upper bound and δ_cert; (20) Turán/Mantel bound
  certificates (edge-count upper bound on ω, triangle-free check
  with the Mantel extremal graph attaining the bound). Then the
  asked cell re-enters through the same tool: (21) maximum clique
  exact (Tomita-style branch and bound, greedy colouring bound,
  bitsets), no longer only a lower-bound engine inside colouring.
  Measured doors: (22) random G(n,p) ω against the first-moment
  prediction; (23) planted clique door (find rate against planted
  size); (24) the polynomial islands and the sparse degeneracy route
  at large n, timed, plus dense exact instances timed.
- **Sizes and seeds:** brute-force cells n in 6..13 (clique cover
  n at most 12, edge clique cover n at most 8, SAT assignments
  n at most 11), at least 200 instances per cell, seeds
  74000000 + cell*100000 + rep. Ramsey: R(3,3) construction on 5
  vertices and non-existence on 6; R(3,4) construction on 8 and
  non-existence on 9. Random ω: n = 50, p in {0.3, 0.5, 0.7, 0.9},
  50 instances each, exact. Planted door: n = 80, p = 0.5, planted
  k in {8, 11, 14, 17}, 30 instances each, heuristic first then
  exact search with a node budget of 2,000,000 (censored counted,
  never dropped); a find is a returned clique of size at least k.
  Large islands: chordal n = 5000, interval n = 5000, bipartite
  vertex cover 1000+1000 vertices, split n = 5000, sparse degeneracy
  route n = 20000 with average degree about 6 and a planted
  12-clique, each timed; dense exact: G(100, 0.5), 20 instances,
  exact, timed.
- **Calibration:** this is a solution work, not a
  discovery-governed experiment: the correctness cells are [known]
  theorems whose implementation is what is measured, so the
  calibration clause does not gate the freeze; the two genuinely
  [open] measurements are cells (22) and (23), declared with losing
  lines below. Given facts supply the theorems, not the
  implementation.
- **Predictions:** P1 [known theorem, open as implementation] every
  correctness cell matches brute force exactly, δ = 0, censored = 0.
  P2 [open] each polynomial island and the sparse degeneracy route
  at large n finishes in under 2 seconds through its polynomial
  route, not search; dense exact G(100, 0.5) median under 5 seconds
  per instance. P3 [open] random G(50,p) exact ω: median ratio to
  the first-moment prediction α₁ (largest k with
  C(n,k) p^{C(k,2)} at least 1) inside [0.8, 1.35] at every p.
  P4 [open] planted door: find rate (heuristic or exact within
  budget) at k = 17 at least 90%, and the censored fraction is
  reported beside it at every k; no prediction is made for k at most
  11 beyond reporting. P5 [known] control: the corrupted instances
  change the answer and V catches every change; R(3,3) = 6 and
  R(3,4) = 9 constructions verify and the searches one vertex above
  exhaust; Petersen ω = 2, α = 4, vertex cover 6.
- **Losing condition:** any brute-force mismatch, any island routed
  to search or over its time line, a random-ω median ratio outside
  the declared band, a planted k = 17 find rate under 90%, or a
  control not caught — each reported as a loss in the report, not
  repaired silently. Censored cases count as censored_fraction
  beside δ, never dropped.

---
