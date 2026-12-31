# Clique family — closure map

**Ali Sheikh — co-authored Humanity**

The family is closed by theorems and a tool. Every cell below is
either a polynomial island the tool recognises and routes to, a
theorem that decides the cell's status, a dual of another cell by
complementation, or a cell the exact branch-and-bound engine solves
inside its declared scope. The unasked cells were built first; the
asked cell (maximum clique, once only a lower-bound engine inside
the graph-colouring family) re-enters through the same tool as
cell 21.

| # | Cell | Status | Route in the tool |
|---:|---|---|---|
| 1 | k-clique decision | NP-complete | colouring-bound certificate when it excludes k, else exact search with witness |
| 2 | maximum independent set | NP-hard, complement dual | maximum clique of the complement |
| 3 | minimum vertex cover | NP-hard; polynomial bipartite | complement of MIS; König constructive on bipartite (matching + alternating reachability) |
| 4 | weighted maximum clique | NP-hard | branch and bound, colouring bound by class maxima |
| 5 | weighted MIS / min weight vertex cover | NP-hard duals | complement; total weight minus weighted MIS |
| 6 | maximal clique enumeration | output can be 3^(n/3) (Moon–Moser) | Bron–Kerbosch with pivot, degeneracy ordering |
| 7 | counting / listing maximum cliques | #P-hard in general | maximal enumeration filtered at ω |
| 8 | minimum clique cover | NP-hard | exact colouring of the complement (DSATUR) |
| 9 | edge clique cover | NP-hard | exact set cover over maximal cliques, branch on an uncovered edge |
| 10 | chordal graphs | polynomial | MCS perfect elimination ordering; ω and maximal cliques read off the ordering |
| 11 | interval graphs | polynomial | sweep line; ω is the maximum overlap |
| 12 | split graphs | polynomial | Hammer–Simeone degree-sequence recognition, constructive partition |
| 13 | bipartite graphs | polynomial, ω ≤ 2 | edge witness; MIS/VC by König |
| 14 | bounded degeneracy | polynomial in the degeneracy | search only inside later-neighbour sets (Eppstein) |
| 15 | k-clique counting, fixed k | polynomial for fixed k, parameterised | degeneracy orientation, each k-clique rooted once |
| 16 | reductions | clique ≡ independent set ≡ vertex cover; k-clique to SAT | complement; non-edge clauses plus cardinality clauses, verified assignment by assignment |
| 17 | Ramsey R(3,3), R(3,4) | theorem cell: 6 and 9 | construction plus exhaustive search with degree bounds from smaller Ramsey numbers |
| 18 | clique percolation | polynomial for fixed k | k-cliques sharing k−1 vertices, components by union–find |
| 19 | heuristic clique | no constant-factor approximation unless P = NP | greedy + 1-swap local search, always beside the certified colouring upper bound and δ_cert |
| 20 | Turán / Mantel bounds | theorem cell | edge-count certificates both ways: Turán lower bound by density, upper bound by clique edge count; Mantel extremal attains the lower bound |
| 21 | maximum clique ω | NP-hard | exact Tomita-style branch and bound, greedy colouring bound, bitsets |
| 22 | random G(n,p) ω | measured law | exact ω at n = 50 vs first-moment prediction (see report) |
| 23 | planted clique door | measured law | heuristic then exact within budget; find rate vs planted size |
| 24 | islands at scale | polynomial | chordal / interval / split / bipartite VC / sparse degeneracy timed at large n; dense exact G(100, 0.5) timed |

Named next steps, not hidden: a bit-parallel MaxClique (BBMC-style
colouring on machine words) or MaxCliqueDyn-style dynamic bounds
for larger dense instances; the Ramsey numbers beyond the small
table (R(4,5) = 25 is the next search the tool's propagation can
attempt, R(5,5) is open mathematics, not a tool gap); clique cover
and edge clique cover at medium n through the same branch and
bound with stronger lower bounds; weighted clique on sparse large
graphs through the degeneracy route. Each is a step with a name,
not a hole in the map.

Reservation, once: exactness outside the islands is bought with
search, so a large hard instance can exceed any fixed budget; the
tool then returns the certified interval [lower, upper] with
δ_cert beside the censored flag and never approximates silently.
In the other direction, a timeout moves no cell: the map stands.
Try it on your own graphs and return with what you find.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
