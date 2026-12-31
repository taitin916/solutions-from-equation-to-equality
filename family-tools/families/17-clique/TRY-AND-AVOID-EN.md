# Clique family — try these ways / we do not recommend these ways

**Ali Sheikh — co-authored Humanity**

## Try these ways

- Classify before searching: chordal, interval, split, bipartite
  and bounded-degeneracy instances have polynomial routes; spend
  search only where the map says search is the price.
- Take the dual when it is cheaper: independent set and vertex
  cover are the same problem on the complement, and clique cover
  is colouring the complement.
- Always carry the certified interval: a heuristic clique beside
  the colouring upper bound, δ_cert beside the censored flag. A
  lower bound with its gap is a result; a lower bound alone is a
  claim.
- For k-clique, check the colouring bound first: when it excludes
  k, the partition itself is the certificate, no search needed.
- Enumerate maximal cliques with pivot and degeneracy ordering;
  count fixed-k cliques by orientation so each is rooted once.
- On bipartite graphs, return the matching beside the cover: equal
  sizes certify both optimal (König), no trust required.
- Freeze the declaration before the run: cells, sizes, seeds,
  budgets, predictions with losing lines. Measure, then report
  both ways.

## We do not recommend these ways

- Presenting a heuristic clique as "the" maximum without its
  certified upper bound: clique has no constant-factor
  approximation unless P = NP, so the gap is part of the answer.
- Searching a polynomial island: exact branch and bound on a
  chordal or interval graph buys with exponential time what the
  ordering or the sweep gives directly.
- Dropping censored cases from the denominator: a budget-exceeded
  instance counts as censored_fraction beside δ, never disappears.
- Pooling denominators across cells: each cell keeps its own
  count, its own reference, its own verdict.
- Reading a timeout as a verdict about the family: it moves no
  cell of the map; it prices one instance.
- Proving a Ramsey number with a bound that uses itself: degree
  bounds must come from smaller parameters only.
