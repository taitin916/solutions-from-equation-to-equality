# Try these / we do not recommend these

## Try these

- Ship the certificate with the answer: a packing (UB) beside a proven
  lower bound (LB). UB = LB is optimality, checkable without trusting
  the solver; δ_cert = (UB − LB) / LB prices every remaining doubt.
- Open the certificate door before search: strong heuristics above
  (FFD/BFD, bin elimination, randomized restarts, fixed-K annealing),
  the bound ladder below. Most instances close without branching.
- When the ladder stalls one or two bins short, optimise the
  dual-feasible weighting itself (configuration LP by cutting planes,
  knapsack pricing). On the triplet family this bound, not more
  search, is what closes the gap.
- Route by shape: few distinct sizes → configuration DP; small n →
  subset DP; few items per bin → bin completion; intervals →
  sweep line; dyadic sizes → decreasing best fit.
- Ask the unasked cells first: decision form, online doors,
  variable-sized bins, cardinality, conflicts, covering, rejection —
  the tool answers each in its scope.
- Report censored_fraction beside δ whenever a budget can bite.

## We do not recommend these

- Reporting a heuristic bin count as "the optimum" with no lower
  bound beside it. A count without its certificate is a claim.
- Branching first. Exact search on an instance the certificate door
  would have closed is effort spent proving what a bound already knew.
- Trusting FFD alone on triplet-shaped items (sizes just above C/4):
  that is exactly where greedy wastes bins and the volume bound
  under-counts — the hard core of the family.
- Treating online and offline as the same problem: arrival order is
  part of the instance, and the online doors pay for it measurably.
- Approximating the NP-hard cells silently instead of declaring the
  budget, the certified gap, and the censoring.
- Pooling denominators across cells into one headline percentage.
