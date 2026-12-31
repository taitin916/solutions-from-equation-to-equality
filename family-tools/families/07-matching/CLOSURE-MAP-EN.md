# Matching family — closure map

**Ali Sheikh — co-authored Humanity**

The family is closed by its theorems and one tool. Matching has no
unknown-status cell at the level of this map: bipartite doors are
sealed by König and Hall, the general door by Tutte–Berge and
Edmonds' blossom, assignment by Hungarian duality, stability by
Gale–Shapley, planar counting by Kasteleyn's Pfaffian. The tool
`matching_tool.py` recognises which door an instance lives behind,
routes it to that door's exact algorithm, and returns the
certificate beside the matching — vertex cover, Hall set, dual
potentials, Tutte set — so optimality is checkable without trusting
the solver. The unasked cells were built first; the family's known
threshold door re-enters last through the same tool.

| # | Cell | Status | Route in the tool |
|---:|---|---|---|
| 1 | bipartite maximum cardinality | polynomial | Hopcroft–Karp + König cover certificate |
| 2 | Hall deficiency | polynomial | alternating reachability names the exact shortfall set |
| 3 | bipartite weighted assignment | polynomial | Hungarian, rectangular, forbidden edges, dual certificate |
| 4 | general maximum cardinality | polynomial | Edmonds blossom |
| 5 | Tutte–Berge deficiency | polynomial | Gallai–Edmonds barrier as witness |
| 6 | stable matching | polynomial | Gale–Shapley, proposer-optimal |
| 7 | counting perfect matchings | #P-complete in general | exact subset DP, bipartite and general |
| 8 | counting all matchings / enumeration | #P-hard counting | Hosoya count + limit-aware enumeration |
| 9 | allowed / essential edges | polynomial | exact re-solving per edge |
| 10 | forced / forbidden extension | polynomial | forced edges fixed, blossom on the rest |
| 11 | bipartite edge-colouring | polynomial, Δ colours | König regularisation + repeated perfect matching |
| 12 | weighted general matching | polynomial (Edmonds) | exact subset DP in declared scope n ≤ 22 |
| 13 | greedy maximal matching | 1/2 approximation | measured ratio, never below 1/2 |
| 14 | online bipartite matching | 1 − 1/e guarantee (Ranking) | Ranking vs greedy, adversarial and random models split |
| 15 | grid domino counting | polynomial (planar) | Kasteleyn Pfaffian, exact integer determinant |
| 16 | matching polynomial | #P-hard coefficients | subset DP coefficients |
| 17 | factor-critical / matching-covered | polynomial | exposed-vertex and allowed-edge tests |
| 18 | random-graph perfect-matching door | measured threshold | frequency vs exp(−e^{−c}) at n = 60 |

Named next steps, not hidden: a weighted-blossom implementation to
lift cell 12 beyond the subset-DP scope; approximate counting of
perfect matchings (Jerrum–Sinclair) beyond exact reach; stable
roommates (Irving) and popular matching; induced and rainbow
matching; 3-dimensional matching, which is NP-complete and enters
only through an exact search door. Each is a step with a name, not a
hole in the map: the map's cells are all decided, and the tool
answers every one of them exactly within its declared scope.

Reservation, once: exact counting is bought with subset DP, so
counting cells stop where 2^n stops, and the weighted general door
is exact only inside its declared n ≤ 22 scope; the tool says so
instead of approximating silently. Try it on your own instances and
return with what you find.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
