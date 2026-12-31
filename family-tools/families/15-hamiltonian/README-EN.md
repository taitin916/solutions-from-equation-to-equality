# Hamiltonian family — closure map and one working tool

**Ali Sheikh — co-authored Humanity**

One tool (`hamiltonian.py`, standard library only) closes the
Hamiltonian family: cycle and path, directed and undirected,
existence, counting, lexicographically smallest, longest, weighted
(min/max/bottleneck — the TSP door), precedence and forced/forbidden
edges, bipartite and grid graphs, tournaments. The order is fixed:
an impossibility certificate first (degree, disconnected, not
strongly connected, bipartite imbalance, toughness set — each
re-derivable from the graph alone), then a sufficient-condition
construction (Dirac, Ore, Bondy–Chvátal closure, Rédei/Camion
tournament, complete bipartite), then exact search (subset DP to
n = 22, pruned backtracking for sparse, rotation–extension at scale).
A found cycle checks edge by edge in O(n); heuristic failure is
reported censored, never impossible.

Start with `CLOSURE-MAP-EN.md` for the map and `REPORT-AR.md` for the
numbers; run `python3 verify.py` to reproduce every number (about
90 seconds; the reference is an independent DFS enumeration). The
declaration in `DECLARATION-EN.md` was frozen before any run.

Reservation, once: existence is NP-complete, so outside the
certificate and construction doors exactness is bought with subset
size, node budget, or output size, and the tool reports censoring
rather than approximating silently. Try it on your own graphs and
return with what you find.

My deficiency is that I cannot try this for you, so try it yourself.
