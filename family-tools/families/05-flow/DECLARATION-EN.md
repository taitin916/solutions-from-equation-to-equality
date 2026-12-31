# Flow family — closure map and one working tool (solution, not experiment)

Date: 2026-12-30.

## 1. Declaration (written before any result, then frozen)

- **Question (γ, goal):** Can one tool close the whole flow family —
  every cell either routed to its polynomial door with a certificate
  that proves the answer on the spot, or named on the hard shore with
  its theorem — with every answer verified against brute force where
  brute force can reach?
- **Inclination (μ):** toward completion: the certificate is the
  door. A flow whose value equals a cut's capacity needs no trust in
  the solver; route each instance to the cheapest exact door and let
  the certificate (cut, cover, potentials, Gomory-Hu tree) carry the
  proof.
- **Archive (A):** prior family work in the same form: subset-sum
  family tool, SAT closure map (Schaefer), knapsack closure map
  (certificate door first at declared δmax, exact doors behind it).
  Flow is the family where the certificate door is exact at δ=0:
  max-flow/min-cut duality is the deficiency equation with the
  deficiency measured and found zero.
- **Reference / denominator (π):** brute-force enumeration at small n:
  all s-t cuts (2^(n-2)), all integral edge-flow assignments within
  capacities, all matchings by subset DP, all-pairs cuts by
  enumeration. Denominators are stated per cell in the results.
- **Factor that moves:** the cell of the family (one cell at a time).
- **Factors held fixed:** exactness (no approximation anywhere),
  verification route, seeds declared below, Python 3.12 stdlib only.
- **Line type:** exactness gate, δmax = 0 for every correctness cell.
  δ for a flow answer is (cut capacity − flow value) / max(1, cut
  capacity); the certificate makes δ observable, not assumed.
- **δmax:** 0. Any mismatch against brute force, or any certificate
  that does not close at δ=0, is a loss, reported.
- **Verification (V):** independent brute force per cell; every
  returned flow re-checked for capacity and conservation; every
  optimum re-proved by its certificate (cut equality for max flow,
  non-negative reduced costs on the residual graph for min-cost flow,
  König cover equality for matching, Menger cut equality for disjoint
  paths, tree cut equality for Gomory-Hu).
- **Control:** a deliberately corrupted capacity in the data itself
  must change the max-flow value and V must see the change; a flow
  with one unit added past capacity must fail the certificate check;
  a planted unit-capacity path network must return its planted value.
- **Cells, unasked first:** (1) circulation with lower bounds and node
  demands (feasibility, with infeasibility cut), (2) Gomory-Hu tree:
  all-pairs minimum cuts from n−1 flows, (3) edge- and
  vertex-disjoint s-t paths (Menger), (4) bipartite matching with
  König minimum vertex cover certificate, (5) multi-source/multi-sink
  and vertex capacities by splitting, (6) sensitivity: which
  saturated edges, given one more unit of capacity, raise the value
  (exact recompute, classified against brute force), (7) router:
  single-commodity cells to their doors; integral multi-commodity,
  unsplittable flow, multiway cut named on the hard shore with their
  theorems, never silently approximated. Then the asked cells
  re-entered through the same tool: (8) max flow / min cut (Dinic),
  (9) min-cost flow (successive shortest paths with potentials,
  negative edge costs allowed, no negative cycles), (10) large
  networks timed with certificates checked at size.
- **Sizes and seeds:** brute-force cells n in 6..8, at least 200
  instances per cell, seeds 73000000 + cell*100000 + rep. Large:
  grid 30x30, random directed n=500 m=5000, unit bipartite 200+200
  with p=0.02, each timed once with certificate checked.
- **Predictions:** P1 [open as implementation] every cell matches
  brute force exactly, δ=0, censored_fraction=0. P2 [known theorem,
  open as implementation] every max-flow answer carries a cut of
  equal capacity; every min-cost answer carries potentials with
  non-negative residual reduced costs. P3 [open] each large network
  solves in under 5 seconds in pure Python with its certificate
  closing at δ=0. P4 [known] control: corrupted capacity changes the
  value and V catches it; over-capacity flow fails certification.
  P5 [open] sensitivity classification (raises / does not raise)
  matches brute-force recomputation on every saturated edge tested.
- **Losing condition:** any brute-force mismatch, any certificate not
  closing, any large network over its time line, or any hard-shore
  cell answered with a silent approximation — each reported as a
  loss in the report, not repaired silently. Censored cases
  (timeouts) count as censored_fraction beside δ, never dropped.

---
