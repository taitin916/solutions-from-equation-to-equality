# Matching family — closure map and one working tool (solution, not experiment)

Date: 2026-12-30.

## 1. Declaration (written before the verification run, then frozen)

- **Question (γ, goal):** Can one tool close the whole matching
  family — every cell routed to its exact algorithm with a checkable
  certificate where the theory gives one — with every answer verified
  against brute force where brute force can reach?
- **Inclination (μ):** toward completion: name the door each instance
  lives behind (bipartite / general / weighted / stable / counting /
  online), route to that door's exact algorithm, and return the
  certificate (vertex cover, Hall set, dual potentials, Tutte set)
  beside the matching, not the matching alone.
- **Archive (A):** the two family work finished today (knapsack
  closure map with a certified δ door; SAT closure map by Schaefer's
  dichotomy) set the form: map, one tool, unasked cells first,
  δ = 0 gate on exact cells, measured lines declared before the run.
  No matching cell was asked before in this work; the random-graph
  perfect-matching door is the family's known threshold, re-entered
  last through the same tool.
- **Reference / denominator (π):** brute-force enumeration over
  matchings for n at most 12 (subset DP reference, independent code
  path in verify.py); exact counts, optima and allowed-edge sets
  from it.
- **Factor that moves:** the cell of the family (one cell at a time).
- **Factors held fixed:** exactness on every exact cell (no silent
  approximation), verification route, seeds declared below,
  Python 3.12 standard library only.
- **Line type:** exactness gate, δmax = 0 for every correctness cell;
  declared measured lines for the approximation, online and door
  cells, stated below before any number exists.
- **δmax:** 0. Any mismatch against brute force is a loss, reported.
- **Verification (V):** independent brute force; every returned
  matching re-checked edge by edge; every certificate re-checked
  (cover size equals matching size, Hall deficiency equals the
  shortfall, dual potentials feasible with equal objective, Tutte
  odd-component count gives the deficiency); stable matching checked
  for blocking pairs and proposer-optimality against all stable
  matchings at small n.
- **Control:** a deliberately corrupted instance in the data itself
  (one edge removed from a path whose maximum matching must shrink)
  must change the answer and V must see the change; a planted perfect
  matching must be found; a deliberately corrupted certificate
  (a vertex cover with one vertex dropped) must be rejected by V.
- **Cells, unasked first:** (1) bipartite maximum cardinality with
  König vertex-cover certificate, (2) Hall deficiency witness,
  (3) bipartite weighted assignment, rectangular with forbidden
  edges, Hungarian with dual certificate, (4) general-graph maximum
  cardinality, Edmonds blossom, (5) Tutte–Berge deficiency witness,
  (6) stable matching, Gale–Shapley, proposer-optimal,
  (7) counting perfect matchings, bipartite and general,
  (8) counting all matchings (Hosoya) and limit-aware enumeration,
  (9) allowed and essential edges, (10) forced/forbidden extension,
  (11) bipartite edge-colouring / regular decomposition,
  (12) weighted general matching, exact subset DP,
  (13) greedy maximal matching, measured ratio against optimum,
  (14) online bipartite matching, Ranking against greedy,
  (15) grid domino counting by Kasteleyn's Pfaffian,
  (16) matching polynomial coefficients,
  (17) factor-critical and matching-covered recognition.
  Then the known door re-entered through the tool:
  (18) random-graph perfect-matching threshold.
- **Sizes and seeds:** brute-force cells n in 4..12, at least 200
  instances per cell, seeds 81000000 + cell*100000 + rep. Large
  doors timed: Hopcroft–Karp 2000+2000 vertices, 20000 edges;
  blossom n=600, p=0.02; Hungarian n=120. Door: G(n=60,
  p=(ln n + c)/n), c in {-1, 0, 1, 2}, 400 graphs each, fresh
  seeds 82000000+. Online: 400 instances, n=40 per side.
- **Predictions:** P1 [open as implementation] every exact cell
  matches brute force exactly, δ=0. P2 [open] each large door
  finishes inside its line: Hopcroft–Karp under 1 second, blossom
  under 2 seconds, Hungarian under 2 seconds. P3 [known theorem,
  measured] greedy ratio never below 0.5 against the optimum.
  P4 [known guarantee, measured] Ranking's mean ratio at least 0.60
  and above greedy's mean on the same instances. P5 [known theorem,
  fresh seeds] door frequency of a perfect matching within 0.15 of
  exp(-e^{-c}) at every c. P6 [known] control: the removed edge
  shrinks the maximum and V sees it; the dropped cover vertex is
  rejected.
- **Losing condition:** any brute-force mismatch, any certificate
  that does not re-check, any large door over its time line, a
  greedy ratio below 0.5, Ranking below its line, or a door
  frequency outside its band — each reported as a loss in the
  report, not repaired silently. Censored cases (timeouts) count as
  censored_fraction beside δ, never dropped.

---
