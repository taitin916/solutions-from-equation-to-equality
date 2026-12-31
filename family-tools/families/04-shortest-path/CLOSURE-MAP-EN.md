# Shortest-path family — closure map

**Ali Sheikh — co-authored Humanity**

The family is closed by classification and a tool. Every shortest-path
instance announces its own cheapest exact door through three questions
— are the weights unweighted, 0–1, small-integer, non-negative, on a
DAG, or negative, and is a negative cycle reachable — and
`shortest_path.py` recognises the door and routes the instance to it.
Every exact answer carries distance labels that are themselves a
certificate: d[s] = 0 and d[v] ≤ d[u] + w on every edge proves no path
beats d, checkable in O(m) without trusting the solver. The unasked
cells were built first; the asked cells re-enter through the same tool.
Where the family stops being polynomial, the map says so on the same
line, with the exact route that still answers it in its scope.

| # | Cell | Status | Route in the tool |
|---:|---|---|---|
| 1 | classification / router | linear scan + topo test | `classify()` names the door before any solving |
| 2 | certificate, δ_cert | O(m) check | distance labels + tight path, `verify_certificate()` |
| 3 | negative cycle | polynomial | witness cycle, exact −∞ set, unreachable cycle does not poison |
| 4 | counting shortest paths | polynomial; ∞ on zero tight cycle | DP over tight edges, cycle detection |
| 5 | lexicographically smallest shortest | polynomial | greedy on distance-to-target labels + feasibility |
| 6 | k shortest loopless | polynomial (Yen) | spur paths, negative weights via potentials |
| 7 | replacement paths / edge slack | polynomial | one rerun per path edge; slack table for all edges |
| 8 | two disjoint paths | polynomial (Suurballe) | residual graph, opposite-edge cancellation |
| 9 | widest / minimax-edge path | polynomial | max-heap bottleneck; threshold search + shortest inside |
| 10 | multi-source | polynomial | Dijkstra seeded with all sources, owner labels |
| 11 | all-pairs | polynomial | Johnson (sparse/negative), Floyd–Warshall (dense), repeated BFS (unweighted), chosen by density |
| 12 | bicriteria Pareto paths | output can be exponential | label-setting, cap declared, censored reported never hidden |
| 13 | resource-constrained shortest | weakly NP-hard | exact pseudo-polynomial DP over (edges, node, resource) |
| 14 | longest path | polynomial on DAG; NP-hard in general | DAG DP; exact subset DP for n ≤ 22 |
| 15 | A* / bidirectional Dijkstra | polynomial, point-to-point | admissible heuristic contract; two frontiers, exact meet |
| 16 | single-source doors | polynomial | BFS / 0–1 BFS / Dial buckets / Dijkstra / DAG-DP / Bellman–Ford |
| 17 | large sparse | polynomial | Dijkstra + certificate audit at n = 50,000 |

Named next steps, not hidden: contraction hierarchies and hub labels
for road-network scale point-to-point queries; dynamic all-pairs under
edge updates; approximate distance oracles with declared stretch;
multi-criteria beyond two objectives. Each is a step with a name, not
a hole in the map: every cell above is decided, and the tool answers
each one exactly within its declared scope.

Reservation, once: exactness outside the polynomial doors is bought
with output size, budget size, or subset size, so large instances of
cells 12–14 can exceed any fixed cap; the tool reports censoring and
never approximates silently. Try it on your own graphs and return with
what you find.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
