# Try these routes / We do not recommend these routes

## Try these routes

- **Certificate first.** Greedy in density order + best single + 1-swap,
  certified by the LP bound. At δmax = 0.01 it closed 709/972 instances
  by itself, and more as n grows (296/324 at n=80). Declare δmax before
  the work; if δ_cert ≤ δmax, stop — exact effort buys nothing the goal
  asked for.
- **Read the coordinates, then pick the axis that is still open.**
  DP by capacity when capacity is small (cost n·(C+1)); meet-in-the-middle
  when n is small (2^⌈n/2⌉, budget crossing near n=46); branch-and-bound
  when correlation is low; DP by value when total value is small.
- **In the strongly-correlated large-W region, take the certified answer.**
  Exactness closes there (B&B unfinished 17/972, all in that region;
  exact reference censored 10/972), while the certificate median δ_cert
  is 0.00274. Report the δ pair: achievement δ beside censored_fraction.
- **Subset-sum inside knapsack: trust the certificate.** Core = n, yet
  the LP bound is the capacity and greedy+swap nearly fills it;
  certificate closed 95.1% of subset-sum instances.
- **Verify the certificate, and corrupt it on purpose once.** A bound
  scaled by 0.99 must be caught by your verifier (here: 300/300) before
  any result stands.

## We do not recommend these routes

- **Opening an exact door first out of habit.** On most instances the
  certificate had already closed the question at the declared δmax.
- **Predicting branch-and-bound cost from core size alone.** It lost its
  declared line (Spearman 0.410 against 0.7) and is blind where densities
  are equal. A failed route to avoid, not a problem: use family-aware
  prediction, or budget B&B and read its open-node bound.
- **Calling DP by capacity the cheap door at small W.** It was cheapest
  predicted on only 94/324 at W=10. It is the insurance door; price every
  door before opening one.
- **Reporting a deficiency without its denominator, or a success rate
  pooled across families.** Every rate here names its cell; the pooled
  972/972 stands only beside the per-family map.
- **Treating a censored exact reference as a failed solution.** The
  certified answer and the exact answer close on different axes; record
  which one closed.
