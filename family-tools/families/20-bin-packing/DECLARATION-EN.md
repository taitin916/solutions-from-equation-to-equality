# Bin Packing family — closure map and one working tool (solution, not experiment)

Date: 2026-12-30.

## 1. Declaration (written before any result, then frozen)

- **Question (γ, goal):** Can one tool close the bin-packing family —
  every cell routed to its cheapest exact door, the polynomial islands
  named, the NP-hard core answered exactly inside a declared budget or
  with a certified gap — with every answer carrying a checkable
  certificate (a packing above, a lower bound below) and verified
  against an independent reference where a reference can reach?
- **Inclination (μ):** toward completion: certificate door first
  (heuristics + bin-elimination local search above, lower-bound ladder
  below; if they meet, optimality is proven without search), then the
  cheapest exact door the instance announces (few distinct sizes →
  configuration DP; small n → subset DP; otherwise bin-completion
  branch-and-bound), and close the unasked cells first.
- **Archive (A):** the SAT, knapsack, TSP and shortest-path family
  work of 2026-12-30: closure map first, unasked cells first, one
  stdlib tool, certificate door before search, δ beside
  censored_fraction, solution mode (present the solution in its scope; the measurement is
  the witness).
- **Reference / denominator (π):** independent references inside
  `verify.py`: set-partition DP over subsets written separately from
  the tool (optimal bins, decision K, variable-size cost, cardinality,
  conflicts, covering, max-packed), interval overlap count by direct
  sweep of endpoints, and planted instances whose optimum is known by
  construction. Correctness cells: n in 4..12.
- **Factor that moves:** the cell of the family, one cell at a time;
  in the witness, the instance family and n.
- **Factors held fixed:** integer sizes, capacity C = 100 in the
  witness (C = 128 for the divisible family), Python 3 stdlib only,
  seeds declared below, exactness δmax = 0 for every correctness cell.
- **Line type:** exactness gate for correctness cells; certified-gap
  line for the witness. Any mismatch against a reference is a loss,
  reported as it occurs, never repaired silently.
- **δmax:** 0 for correctness. For the witness the declared solution
  line is δ_cert ≤ max(0.02, 1/LB) — exact, or within one bin of the
  proven lower bound — where δ_cert = (UB − LB) / LB, UB the bins the
  tool returns, LB its proven lower bound. Denominators are never
  pooled into one headline across cells. Censored cases (exact door
  exhausting its declared node budget; the certified packing is still
  returned) are reported as censored_fraction beside δ, never dropped.
- **Verification (V):** references above; plus the certificate check:
  a packing is valid iff every item appears exactly once and no bin
  exceeds C, and the bound is valid iff it is one of the declared
  lower bounds recomputed from the sizes — so UB = LB proves
  optimality checkable in O(n + bins) without trusting the solver.
- **Control:** three deliberate corruptions in the data itself must be
  caught by V: an overfull bin, a dropped item, and an inflated lower
  bound (LB replaced by UB + 1). An item larger than C must be
  reported infeasible, never packed.
- **Cells, unasked first:** (1) certificate and δ_cert with the
  corrupted-certificate control, (2) lower-bound ladder (volume L1,
  Martello–Toth L2, counting bounds, dual-feasible weighting),
  (3) decision form: does it fit in K bins, (4) online doors (Next
  Fit, First Fit, Best Fit, Harmonic) against the offline optimum,
  (5) variable-sized bins at minimum cost, (6) cardinality constraint
  (at most k items per bin), (7) conflicts (incompatible pairs),
  (8) interval bin packing (minimum resources, polynomial island),
  (9) divisible/dyadic sizes (polynomial island), (10) splittable
  items (fragmentation allowed), (11) bin covering (the dual: bins
  reaching at least C), (12) rejection form (most items packed into
  K bins), (13) few distinct sizes (configuration DP), (14) large
  items above C/2 and C/3 (pairing structure). Then the asked cell
  through the same tool: (15) the witness — eight families
  (uniform, small, large, bimodal, planted-perfect, triplet,
  few-sizes, divisible) at n = 24 / 48 / 96, 12 instances per cell,
  router with a declared node budget of 200,000 bin-completion nodes
  per instance.
- **Sizes and seeds:** correctness cells at least 200 instances each,
  seeds 75000000 + cell*100000 + rep, n in 4..12. Witness seeds
  76000000 + family*10000 + n*100 + rep. Online cell: 200 instances,
  n = 60, uniform sizes, arrival order as generated.
- **Predictions:** P1 [known as implementation] every correctness
  cell matches its reference exactly, δ = 0, censored_fraction = 0.
  P2 [open] the witness router returns exact-or-within-one-bin
  (δ_cert ≤ max(0.02, 1/LB)) on at least 98% of the 288 instances,
  with censored_fraction at most 0.10. P3 [open] the certificate door
  alone (UB = LB, no search) closes at least 70% of witness instances
  and its share widens with n. P4 [open] planted-perfect, divisible
  and few-sizes families close by certificate alone on at least 95%
  of their instances. P5 [open] the triplet family is the hard core:
  its median δ_cert before search exceeds the uniform family's, and
  censored cases, if any, concentrate there or in large. P6 [open]
  online First Fit median ratio to the offline optimum is at most
  1.30 on the online cell, and Harmonic is worse than First Fit
  there. P7 [known] the three corrupted certificates are caught
  200/200 and the oversize item is reported infeasible 200/200.
  P8 [known theorem, checked] First-Fit-Decreasing never exceeds
  ceil(11/9 · OPT) + 1 on any correctness or witness instance.
- **Losing condition:** any reference mismatch, any certificate that
  fails on a valid answer or passes on a corrupted one, or any of
  P2–P6 missing its line — each reported as a loss in the report,
  as it occurs.

---
