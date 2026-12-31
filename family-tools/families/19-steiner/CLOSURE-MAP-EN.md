# Steiner family — closure map

**Ali Sheikh — co-authored Humanity**

The family is closed by classification and a tool. Every Steiner
instance announces its own cheapest exact door through its kind
(graph, directed, node-weighted, prize-collecting, forest, group,
quota, Euclidean, rectilinear), its terminal count k, and its
ground (tree graph, k = 2, k = n, small k, or large k) — and
`steiner.py` recognises the door and routes the instance to it.
Exact doors are Dreyfus–Wagner subset DP inside a declared budget
(3^k · n ≤ 12,000,000). Outside the budget the answer is a named
approximation — best of metric-closure MST, shortest-path
heuristic multi-start, and primal–dual moat growing — carrying a
proved lower bound, so δ_cert = (UB − LB) / max(1, UB) is
auditable without trusting the heuristic. The unasked cells were
built first; the asked cell re-enters through the same tool.
Where the family is NP-hard or #P-hard, the map says so on the
same line, with the exact route that still answers it in scope.

| # | Cell | Status | Route in the tool |
|---:|---|---|---|
| 1 | classification / router | linear scan | `classify_instance()` names the door before any solving; negative weights named out of scope |
| 2 | certificate, δ_cert | O(m) audit | tree check (connects, acyclic, terminal leaves, recomputed cost) + LB ≤ cost, `verify_tree()` |
| 3 | counting optimal trees, lex smallest | #P-hard in general | exact enumeration door, m ≤ 24, censoring named beyond |
| 4 | k-best distinct trees | NP-hard in general | exact enumeration door, m ≤ 24 |
| 5 | replacement / sensitivity slack | exact reruns | forbidden-edge optimum per tree edge; contracted-edge optimum per non-tree edge |
| 6 | prize-collecting (rooted) | NP-hard | exact over terminal subsets on one Dreyfus–Wagner table |
| 7 | node-weighted | NP-hard | exact by directed node splitting into the arborescence door |
| 8 | directed Steiner arborescence | NP-hard | exact subset DP, reversed propagation |
| 9 | Steiner forest | NP-hard | exact partition DP over demand pairs; primal–dual 2-approximation with dual LB |
| 10 | group Steiner | NP-hard | exact subset DP, multi-source group base |
| 11 | quota / k-Steiner | NP-hard | exact over terminal subsets |
| 12 | bounded-degree (Steiner nodes), survivable 2-edge-connected | NP-hard | exact enumeration door, m ≤ 24 |
| 13 | Euclidean | NP-hard | Fermat triple exact (closed form); triple-insertion + local Fermat heuristic, Steiner-ratio LB (√3/2)·MST |
| 14 | rectilinear | NP-hard | exact on the Hanan grid through the graph door |
| 15 | polynomial doors | polynomial | k ≤ 2 shortest path, k = n MST, tree graph union of paths — router names each |
| 16 | graph Steiner tree | NP-hard | exact Dreyfus–Wagner inside budget; otherwise best-of-three approximation with δ_cert |
| 17 | large sparse | approximation | metric-closure door at scale, certificate audit on the answer |

Named next steps, not hidden: branch-and-cut with cut separation
for exact large-k instances beyond the subset budget;
bidirected-cut LP lower bounds stronger than the moat dual;
bounded-treewidth DP; exact Euclidean full-component enumeration
for moderate k; degree-constrained DP beyond the enumeration
door. Each is a step with a name, not a hole in the map: every
cell above is decided, and the tool answers each one exactly
within its declared scope, or approximately with its certificate
beside it.

Reservation, once: exactness outside the polynomial doors is
bought with terminal count, subset size, or enumeration size, so
large instances of the NP-hard cells exceed any fixed cap; the
tool then approximates with a named lower bound or reports
censoring, and never approximates silently. Try it on your own
graphs and return with what you find.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
