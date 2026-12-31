# Vertex Cover — try these ways / we do not recommend these ways

## Try these ways

- **Classify before you solve.** Bipartite, tree, chordal, degree
  at most 2, and bounded treewidth instances have polynomial
  routes; structure decides the price, not n alone.
- **Kernelize before branching.** The matching bound and the
  Nemhauser–Trotter core shrink a decision instance to at most 2k
  vertices before any search tree is opened.
- **Carry a certificate.** A maximal matching, a dual packing, or
  the LP optimum beside a cover states how far the cover could be
  from optimal — checkable in linear time, no trust required.
- **Use the complement.** Minimum cover = n − maximum independent
  set; when the independent side is small, branch there.
- **Branch include-v / exclude-v.** Excluding v forces all its
  neighbours in; that asymmetry is what makes the search tree
  small on sparse graphs.
- **Fix the LP's integral part.** Vertices at x=1 and x=0 in the
  half-integral optimum are settled by persistency; branch only
  on the half core.

## We do not recommend these ways

- **Degree-greedy as if it had a guarantee.** It is a heuristic
  with no constant-factor bound; measure it against a certificate
  or do not quote its ratio.
- **Maximal-matching endpoints for weighted instances.** The
  2-approximation proof is unweighted; weighted instances need
  primal–dual or LP rounding.
- **Assuming planar or cubic means easy.** Vertex cover is
  NP-hard on planar cubic graphs; those are branching regimes.
- **Branching on the whole graph when k is small.** Without the
  kernel, a planted small cover in a large sparse graph looks
  hard for no reason.
- **Reporting a ratio without its denominator.** Every δ names
  what it is divided by, and censored cases sit beside it, never
  dropped from the count.
- **Treating a timeout as a verdict.** A censored case is
  censored; it is not evidence for either side.
