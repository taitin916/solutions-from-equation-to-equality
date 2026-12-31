# Vertex Cover family — closure map

The family in one line: choose vertices so every edge has an end
chosen — then every question you can ask about that choice, and
where each one lives. The tool `vertex_cover.py` classifies the
instance first, routes it to its island when it has one, kernelizes
before search, and solves the rest exactly; approximation answers
carry a lower-bound certificate.

## The questions (cells) and their price

| Cell | Question | Price in general | Tool route |
|---|---|---|---|
| Weighted minimum | cheapest cover | NP-hard | island DP or branch and bound |
| Unweighted minimum | fewest vertices | NP-hard | same, unit weights |
| Decision | cover with ≤ k vertices / within budget, witness | NP-complete | bounded search tree (k) / exact optimum (budget) |
| Maximum independent set | most vertices, no edge inside | NP-hard; minimum cover = n − α | complement of a minimum cover |
| Maximum clique on complement | same α, other side | NP-hard | Tomita colouring bound, independent route |
| Partial cover | most edges with k vertices; fewest vertices for t edges | NP-hard | exact branch and bound |
| Connected cover | cheapest cover inducing a connected subgraph | NP-hard | exact superset search; infeasible across components |
| Total cover | every vertex has a neighbour in the cover | NP-hard | exact requirement branching; isolated vertex is infeasible |
| Edge cover | fewest edges touching every vertex | polynomial: n − maximum matching | bipartite matching / subset DP; maximal matching beyond |
| Counting | covers, minimum covers, independent sets, maximal independent sets | #P-hard in general | memoised branching / Bron–Kerbosch on complement |
| Hypergraph cover | cheapest vertices hitting every hyperedge | NP-hard from uniformity 3 (uniformity 2 is this family) | branch on a hyperedge, packing bound |
| Approximation | fast cover with a guarantee | 2-approximation, and no (2−ε) unless the Unique Games Conjecture fails | maximal matching / primal–dual / LP rounding, each with certificate |
| LP relaxation | fractional cover | polynomial, half-integral optimum | bipartite double cover minimum cut; Nemhauser–Trotter persistency |
| Parameterized | decision for small k | FPT; kernel with at most 2k vertices | matching bound, NT core, bounded search tree |

## The polynomial islands (structure decides the route)

| Structure | Why it is easy | Route |
|---|---|---|
| Bipartite | König: minimum cover = maximum matching | `bipartite-konig` (Hopcroft–Karp + alternating reachability) |
| Bipartite, weighted | minimum cut | `bipartite-mincut` (Dinic) |
| Tree / forest | DP: take the vertex or all its children | `tree-dp` |
| Maximum degree ≤ 2 | components are paths and cycles | `degree2-dp` |
| Chordal, hence interval | perfect elimination ordering; clique bags form a decomposition | `chordal-peo-dp` |
| Bounded treewidth | DP over decomposition bags; price exponential in width, polynomial in n | `treewidth-dp` (min-fill ordering) |
| Small k (decision) | kernel first, then branch include-v / exclude-v | `kernel` + `fpt-bounded-search` |
| Small n | subset DP (edge cover matching) | `edge-cover-subset-dp` |

Planar graphs are *not* an island: vertex cover stays NP-hard on
planar cubic graphs, and the map says so rather than routing them
to a polynomial route that does not exist. Bounded degree 3 is
likewise NP-hard exactly; it is an approximation and branching
regime, not an island.

## Reductions that run before search

Isolated vertices (never needed), leaves (the neighbour is in some
minimum cover when it costs no more than the leaf), zero-weight
vertices (take them), dominance (a vertex costing at least all its
neighbours together is excluded and the neighbours taken),
degree above k in decision (forced in), self-loops (forced in),
duplicate edges (merged), and the Nemhauser–Trotter fixings from
the LP: vertices at x=1 are in some minimum cover, vertices at
x=0 are in none, and only the half-integral core is branched on.

## The bounds that make exact search honest

Three checkable lower bounds: a **matching bound** (disjoint edges
need distinct vertices), a **dual packing bound** (edge weights
y_e with Σ_{e∋v} y_e ≤ w_v for every vertex bound OPT from below),
and the **LP bound** (half-integral optimum by minimum cut). When
a certificate meets a cover, optimality is proven without search;
when it does not, the gap is the reported number, beside the
censored fraction, never hidden inside it.

## What the map does not claim

No polynomial algorithm for the general cells, and no
approximation below 2 − ε without refuting Unique Games — the map
says where branching is the price and pays it exactly, with the
certificate stating how far a fast answer could be from the
truth. Exact edge cover beyond bipartite / n ≤ 24 needs a general
matching (blossom) implementation, and counting at large n needs
inclusion–exclusion or transfer-matrix routes; both are named
next steps in the reservations, not holes in the map.

*Reservation, once: this map is presented correct and complete in
its declared scope; try it, discuss it with scientists, researchers
or trusted sources, and return with what you find.*
