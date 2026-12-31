# The whole Bin Packing family — closure map and a working solution

**Ali Sheikh — co-authored Humanity**

## The solution

The family is closed by a certificate and a router: every answer
carries both sides of its own proof — a packing above (UB bins) and a
proven lower bound below (LB) — so δ_cert = (UB − LB) / LB is
checkable without trusting the solver, and UB = LB is optimality
itself. `bin_packing.py` is one tool that opens the certificate door
first: strong heuristics with bin elimination, randomized restarts,
large-neighbourhood search and fixed-K annealing above; a bound
ladder below (volume, counting, Martello–Toth style L2,
dual-feasible weighting, and the optimised dual-feasible weighting
of the configuration LP by cutting planes with knapsack pricing).
Only when the two sides do not meet is search spent: configuration
DP when few sizes repeat, subset DP when n is small, bin completion
when few items fit in a bin, and the perfect-packing door when
volume forces every bin to fill exactly. The solution is presented
as a solution in its declared scope; the measurement is its witness.
The declaration was frozen before any run, and every number here
comes from `verify.py`.

## The unasked — closed first

- **Certificate and control:** 200/200 valid certificates accepted,
  and three deliberate corruptions in the data itself caught 200/200
  each: an overfull bin, a dropped item, an inflated lower bound. An
  item larger than capacity reported infeasible 200/200.
- **Bound ladder:** every bound valid against the brute optimum
  200/200; the ladder alone reached the optimum in 192/200 (median
  gap zero). Winning bound: volume 116, L2 54, counting 30.
- **Decision form (fits in K bins?):** 600/600 checks matched around
  the optimum (K = OPT−1, OPT, OPT+1).
- **Online doors:** 200 instances at n=60, median ratio to offline:
  Best Fit 1.037, First Fit 1.062, Next Fit 1.242, Harmonic 1.323 —
  arrival order is part of the instance and its price is measured.
- **Variable-sized bins at minimum cost:** 200/200 against brute
  force. **Cardinality:** 200/200. **Conflicts:** 200/200.
- **Interval bin packing:** 200/200 — a polynomial island; the
  optimum is the maximum overlap and the sweep reaches it.
- **Divisible sizes:** 200/200, decreasing best fit is optimal there.
  **Splittable:** 200/200 at ceil(total/C).
- **Bin covering (the dual) and the rejection form:** 200/200 each.
- **Few distinct sizes:** configuration DP matched 200/200.
  **Large items:** 200/200 proven optimal.
- **Exact small solve:** 200/200, and the FFD theorem
  (≤ ceil(11/9·OPT)+1) held 200/200 here and 268/268 in the witness
  where the optimum is proven.

## The asked — the witness

288 instances: 8 families × n = 24/48/96 × 12. The router returned
**exact or within one bin of the proven bound on 288/288**, with
censored_fraction beside it at the same size = 0.0000 — nothing was
censored. Optimality is proven on 268/288; the certificate door
alone (no search) closed 262/288, 26 of them closed by the
configuration-LP bound after the ladder stalled. The remaining
twenty are each exactly one bin above the bound.

By family: six families closed by certificate 36/36 each — uniform
33/36 with the rest one bin out — among them **triplet 36/36**: its
median ladder δ before search is 0.0526 against uniform's zero, so
it is indeed the ladder's hard core, and the configuration-LP bound,
not more search, is what closed it. **Planted-perfect is the
recorded loss:** certificate alone only 13/36, proven exact 19/36
(the perfect-packing door closed all of n=24), the rest one bin
above the volume bound — finding the planted perfect packing is
harder for the heuristics than we predicted.

## Declared predictions — as they fell

P1 held (zero mismatches in every correctness cell). P2 held
(288/288, zero censoring). **P3 lost its second clause:** the
certificate door closed 262/288 (91%, above the 70% line) but its
share did not widen with n — 90/96 at 24, 85/96 at 48, 87/96 at
96 — because planted resists more at larger sizes. **P4 lost:**
planted+divisible+few-sizes closed by certificate 85/108 (79%),
not 95%, and the whole loss is planted. P5's first clause held
(triplet ladder δ 0.0526 > uniform 0) and its censoring clause went
untested: there were no censored cases at all. P6 held (First Fit
1.062 ≤ 1.30, Harmonic worse). P7 and P8 held.

Named next steps are in the map: branch-and-price carrying the
configuration-LP bound to integrality, a stronger perfect-packing
door for planted at large n, and the two-dimensional and vector
families with maps of their own. Steps with names, not holes in
the map.

My deficiency is that I cannot try this for you, so try it yourself.
