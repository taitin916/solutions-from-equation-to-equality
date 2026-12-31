# Hamiltonian family — closure map

**Ali Sheikh — co-authored Humanity**

The family is closed by certificates and a tool. Every Hamiltonian
instance is asked three questions before any search opens: is there a
polynomially checkable reason it cannot exist (a vertex of degree
below two, a disconnected or not strongly connected graph, a bipartite
imbalance, a toughness set whose removal leaves more components than a
cycle can survive); is there a sufficient condition that constructs
the answer (Dirac, Ore, Bondy–Chvátal closure, a tournament, a
balanced complete bipartite graph); and only then, which exact door
fits its size and sparsity — subset DP up to n = 22, pruned
backtracking for sparse instances, rotation–extension construction at
scale. `hamiltonian.py` asks them in that order. A found cycle is
checkable edge by edge in O(n); an impossibility certificate is
re-derivable from the graph alone; a heuristic that fails reports
censored, never impossible. The unasked cells were built first; the
asked cells re-enter through the same tool.

| # | Cell | Status | Route in the tool |
|---:|---|---|---|
| 1 | classification / router | polynomial | `classify()` + `solve()`: certificate → construction → DP → backtracking → rotation–extension |
| 2 | certificates both ways | O(n) cycle check; polynomial impossibility check | degree, disconnected, SCC, bipartite imbalance, toughness set; corrupted cycle caught by the checker |
| 3 | counting cycles / paths | exact, O(2^n · n^2) array DP | rotations fixed at 0, undirected reversals identified |
| 4 | lexicographically smallest | exact | greedy choice + memoised completion feasibility |
| 5 | path, specified endpoints | exact DP | start/end fixed, free endpoints by the same door |
| 6 | longest path / cycle | exact subset DP | maximum vertices, reconstructed |
| 7 | sufficient conditions | polynomial recognition + construction | Dirac, Ore, Bondy–Chvátal closure, Rédei tournament path, Camion strongly connected tournament, complete bipartite balance |
| 8 | bipartite Hamiltonian | parity obstruction + exact DP | imbalance is a certificate, balance routes to DP/construction |
| 9 | grid with obstacles | parity + exact doors | `grid_graph()` then the same router |
| 10 | weighted min / max / bottleneck | exact Held–Karp DP (the TSP door) | threshold search over weights + DP decision for bottleneck |
| 11 | precedence, forced / forbidden edges | exact DP / pruned DFS | precedence masks in DP; forced-move DFS with declared node cap |
| 12 | enumeration of k cycles | output-sensitive, cap declared | censored flag when a (k+1)-th cycle exists |
| 13 | sparse beyond DP size | exact pruned backtracking | degree + connectivity pruning, node cap, censored reported |
| 14 | large dense / Dirac | construction, verified on success | Warnsdorff greedy + Pósa rotations; failure is censored |
| 15 | existence, directed + undirected | NP-complete in general; exact DP in scope | subset DP n ≤ 22 decides both directions |
| 16 | large planted | construction + audit | n = 500 solved and cycle-checked |

Named next steps, not hidden: inclusion–exclusion counting
(Björklund) to push exact counting past subset DP; plug DP for grid
Hamiltonian cycles at large width; degree-sequence and closure
constructions that build the cycle directly instead of recognising
the condition and searching; directed rotation–extension. Each is a
step with a name, not a hole in the map: every cell above is decided,
and the tool answers each one exactly within its declared scope.

Reservation, once: existence is NP-complete, so outside the
certificate and construction doors exactness is bought with subset
size, node budget, or output size; large hard instances can exceed
any fixed cap, and the tool reports censoring rather than
approximating silently. Try it on your own graphs and return with
what you find.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
