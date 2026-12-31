# Try these / we do not recommend these

## Try these

- Ask for the certificate before the search: degree, connectivity,
  bipartite imbalance, and a toughness set decide most random sparse
  instances (81% at n=30, p=0.15) without opening a search tree.
- Recognise the sufficient conditions: Dirac, Ore, Bondy–Chvátal
  closure, tournament, balanced complete bipartite — construction
  beats search whenever one holds.
- Route by sparsity, not just size: pruned backtracking beat subset
  DP by three orders of magnitude on sparse planted n=20; DP is the
  door for dense and for counting/weighted cells.
- Ship the answer with its check: a cycle verifies in O(n), an
  impossibility certificate re-derives from the graph alone.
- Report censored_fraction beside δ whenever a cap can bite, and
  name the cap (subset size, node budget, enumeration k).

## We do not recommend these

- Calling a heuristic failure "no Hamiltonian cycle": rotation–
  extension failing is censored, not a decision.
- Running subset DP on a sparse instance because it is exact —
  exactness has cheaper doors when the graph is sparse.
- Treating bipartite imbalance or a cut vertex as a search failure
  instead of the certificate it is.
- Pooling denominators across cells into one headline percentage.
- Approximating the weighted door silently; it is TSP, and its
  exact scope (n ≤ 22 here) should be declared, not hidden.
