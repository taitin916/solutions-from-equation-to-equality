# Try these routes / We do not recommend these routes

## Try these routes

- **Certificate first.** Heuristic tour + Held-Karp 1-tree bound with
  subgradient potentials. At δmax = 0.02 it closed 120/144 instances
  by itself, 96/96 on metric families, and proved exact optimality
  (gap zero) on 80/144. Declare δmax before the work; if
  δ_cert ≤ δmax, stop — exact effort buys nothing the goal asked for.
- **Read the ground before the size.** Metric or not, symmetric or
  not, decides closure more than n does: at n=40 median δ_cert was
  0.0020 euclidean against 0.0963 nonmetric and 0.0387 asymmetric.
  Measure the metric-violation fraction and symmetry first; they are
  coordinates on every answer this tool returns.
- **Held-Karp below its budget crossing, without apology.** Predicted
  states n·2^(n−1): open at n ≤ 16 inside 5,000,000 operations,
  closed at n ≥ 24. Where it opens it proved optimality 10/10 here,
  covering exactly the asymmetric region the assignment bound cannot
  certify.
- **Patch the assignment subtours for asymmetric starts.** The
  assignment solution plus cheapest subtour patching, then local
  search, gave tours optimal on 13/14 asymmetric instances where OPT
  is known — the tour closes even where its certificate does not.
- **Verify the certificate, and corrupt it on purpose once.** A bound
  inflated to OPT × 1.01 must be caught by your verifier (here:
  60/60) before any result stands. Report the δ pair: achievement δ
  beside censored_fraction, every table.

## We do not recommend these routes

- **Opening an exact door first out of habit.** On 120/144 instances
  the certificate had already closed the question at the declared
  δmax, and on 80/144 it had already proved optimality.
- **Path-extension branch-and-bound with an MST bound as the rescue
  door.** It opened 7 times where the certificate failed, proved
  0/7, and never improved the bound in 5,000 nodes. A failed route
  to avoid, not a problem: branch on 1-tree degree violations with
  the subgradient bound inside the search instead.
- **Trusting the assignment bound to certify asymmetric tours at
  scale.** It closed 8/24 asymmetric instances at δmax = 0.02 while
  the tours themselves were near-optimal; the gap indicts the bound,
  not the tour. Add subtour elimination, or record the row censored
  with its gap.
- **Reporting a deficiency without its denominator, or a success
  rate pooled across families.** The pooled 130/144 stands only
  beside the per-family map: 96/96 metric, 0/6 nonmetric at n=40.
- **Treating a censored certificate as a failed tour.** Certificate
  closure and tour closure are different axes; record which one
  closed, with the gap that remains.
