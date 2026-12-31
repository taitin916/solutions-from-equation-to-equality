# Bin Packing family — closure map

**Ali Sheikh — co-authored Humanity**

The family is closed by a certificate and a router. Every bin-packing
answer carries both sides of its own proof: a packing above (UB bins)
and a proven lower bound below (LB), so δ_cert = (UB − LB) / LB is
checkable without trusting the solver, and UB = LB is optimality
itself. `bin_packing.py` opens the certificate door first — heuristics
with bin-elimination local search, randomized restarts, large-
neighbourhood search and fixed-K annealing above; a lower-bound ladder
(volume, counting, Martello–Toth style L2, dual-feasible weighting,
and the optimised dual-feasible weighting of the configuration LP)
below — and only when the two sides do not meet does it spend search:
configuration DP when few sizes repeat, subset DP when n is small,
bin-completion branch-and-bound when few items fit in a bin. The
unasked cells were built first; the asked cell re-enters through the
same tool. Where the family stops being polynomial, the map says so
on the same line, with the exact route that still answers it in its
scope.

| # | Cell | Status | Route in the tool |
|---:|---|---|---|
| 1 | certificate, δ_cert | O(n + bins) check, plus bound recomputation | `verify_certificate()`; corrupted packing/bound caught |
| 2 | lower-bound ladder | polynomial; configuration LP by cutting planes | L1 volume, counting, L2, dual-feasible, `config_lp_bound()` |
| 3 | decision: fits in K bins? | NP-complete in general | bound first, heuristic second, exact door last; censored named |
| 4 | online doors | NF/FF/BF/Harmonic, order is the instance | `next_fit`, `first_fit`, `best_fit`, `harmonic` |
| 5 | variable-sized bins, min cost | NP-hard | exact subset DP (n ≤ 20), greedy + volume-cost bound beyond |
| 6 | cardinality ≤ k per bin | NP-hard | exact assignment search upward from the bound |
| 7 | conflicts (incompatible pairs) | NP-hard (colouring inside) | exact assignment search; clique + volume bound |
| 8 | interval bin packing | polynomial island | sweep line; optimum = maximum overlap |
| 9 | divisible / dyadic sizes | polynomial island | decreasing best fit, verified against brute force |
| 10 | splittable items | trivial island | ceil(total/C) bins, fragments listed |
| 11 | bin covering (the dual) | NP-hard | exact subset DP (n ≤ 20), greedy beyond |
| 12 | rejection: most items in K bins | NP-hard | exact subset DP (n ≤ 20), smallest-first beyond |
| 13 | few distinct sizes | polynomial for fixed #sizes | configuration DP over the count vector |
| 14 | large items > C/2, > C/3 | pairing structure | counting bound + bin completion (≤ 3 items/bin) |
| 15 | the witness: 8 families × n = 24/48/96 | NP-hard core, certified | router; exact or within one bin of the proven bound |

Named next steps, not hidden: branch-and-price with the configuration
LP solved to integrality (the LP bound is already in the tool; the
pricing loop is its other half); two-dimensional and vector bin
packing, which are neighbouring families with their own maps; strip
packing; bin packing with bin-opening times and other scheduling
cousins. Each is a step with a name, not a hole in the map: every cell
above is decided, and the tool answers each one exactly or with a
certified gap inside its declared scope.

Reservation, once: exactness in the NP-hard core is bought with search
budget, so an instance can return censored — but never silently: the
certified packing and its δ_cert come back with it, and
censored_fraction is reported beside δ. Try it on your own items and
return with what you find.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
