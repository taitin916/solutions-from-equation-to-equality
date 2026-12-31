# Try these routes / we do not recommend these routes

## Try these routes

- **Ask which cut question you actually have, first.** Minimum s-t and
  global minimum cut are polynomial doors — exact at n = 800 dense in
  this witness. If your question is one of those, do not approximate it.
- **Check the bipartite island before searching maximum cut.** It closed
  135/216 rows instantly. Trees, grids, paths, and bipartite networks
  are exact for free.
- **For multiway cut, trust the isolating certificate.** Median
  certificate δ 0.032, heuristic median true δ 0, router exact or
  certified 216/216. Declare δmax first; if δ_cert ≤ δmax, stop.
- **For bisection and maximum cut, budget the branch and bound and read
  its bound.** Exact on 210/216 and 213/216 rows; the closures are
  dense n = 32 without planted structure. Planted structure is a
  coordinate, not a detail: bisection exact 9/9 planted, 3/9 dense at
  n = 32.
- **Write the δ pair.** Achievement δ beside censored_fraction, equal
  size, denominator named: here 1,160/1,296 exact or certified beside
  censored 136/1,296, of which 127 are sparsest rows.
- **Verify the certificate, and corrupt it once on purpose.** A bound
  scaled by 0.99 / 1.01 must be caught by the verifier (here
  1,440/1,440) before any result stands.

## We do not recommend these routes

- **Brute force for sparsest cut past n ≈ 18.** Predicted cost 2^(n−1)
  crosses a 200,000 budget between n = 12 and n = 20; exact fell from
  72/72 to 9/72. A failed route to avoid, not a problem: the next door
  is a stronger lower bound or a ratio branch and bound.
- **Certifying bisection with the global minimum cut.** Median
  certificate δ 0.81 — the bound ignores balance, so it certifies
  almost nothing. Use it as a floor in a report, not as a closer.
- **Expecting the spectral bound to close maximum cut at δmax = 0.01.**
  Median δ 0.151 dense, 0.171 sparse at n = 32 unit weights; it closed
  no non-island row. It is an honest witness bound; the answer comes
  from the island or the search.
- **Treating "cut" as one problem with one difficulty.** Inside this
  family the doors close on different axes — size, density without
  structure, never — and a pooled success rate without the per-question
  map hides exactly that.
- **Reading a censored exact reference as a failed answer.** On the
  censored maximum-cut rows the heuristic was within δ_cert 0.11–0.16
  of a guaranteed bound; record which door closed and which did not.
