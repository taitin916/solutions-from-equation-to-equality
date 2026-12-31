# Try these / we do not recommend these

## Try these

- Classify before you solve: unweighted, 0–1, small-integer,
  non-negative, DAG, negative — the instance names its cheapest door.
- Ship the certificate with the answer: distance labels d with
  d[s] = 0 and d[v] ≤ d[u] + w on every edge prove optimality in O(m).
- Ask the unasked cells first: counting, lexicographic, replacement,
  disjoint, widest, slack — most are polynomial and already in the tool.
- Choose all-pairs by density: Johnson sparse, Floyd–Warshall dense;
  the crossover is real and measurable.
- Treat a reachable negative cycle as an answer, not an error: the
  witness cycle and the exact −∞ set are the result.
- Report censored_fraction beside δ whenever a cap can bite.

## We do not recommend these

- Running Dijkstra on negative edges because it usually works.
- Running Bellman–Ford on everything because it always works — you
  pay O(nm) for a door the instance already named cheaper.
- Trusting a distance without its labels; a corrupted label is exactly
  what the O(m) check exists to catch.
- Calling a negative cycle "no solution" without saying which nodes
  are −∞, which are finite, and whether the cycle is even reachable.
- Approximating the NP-hard cells (longest simple, constrained,
  bicriteria) silently instead of declaring the cap and the censoring.
- Pooling denominators across cells into one headline percentage.
