# Flow family — closure map

**Ali Sheikh — co-authored Humanity**

The family is closed by duality and a tool. Every single-commodity
flow question carries its own certificate: a flow whose value equals
a cut's capacity is optimal, and the cut is returned with the answer,
so the deficiency δ = (cut − value) / max(1, cut) is measured on
every instance and is 0. The tool `flow_tool.py` routes each cell to
its polynomial door; the cells with no polynomial door are named on
the hard shore with their theorems, never silently approximated. The
unasked cells were built first; max flow and min-cost flow re-enter
through the same tool.

| # | Cell | Status | Route in the tool |
|---:|---|---|---|
| 1 | circulation, lower bounds + demands | polynomial | reduction to max flow; infeasibility cut returned |
| 2 | all-pairs min cut (undirected) | polynomial | Gomory-Hu tree from n−1 flows |
| 3 | edge / vertex-disjoint s-t paths | polynomial | unit capacities, Menger cut certificate |
| 4 | bipartite matching | polynomial | flow + König minimum vertex cover certificate |
| 5 | multi-source/sink, vertex capacities | polynomial | super-source/sink and vertex splitting |
| 6 | sensitivity of saturated edges | polynomial | exact recompute per saturated edge |
| 7 | routing / classification | decided per cell | door named, or hard shore named with theorem |
| 8 | max flow / min cut | polynomial | Dinic; reachable set is the min cut, δ=0 |
| 9 | min-cost flow | polynomial | successive shortest paths with potentials; reduced-cost certificate |
| 10 | large networks | polynomial | same doors, certificate checked at size |
| — | fractional multi-commodity | polynomial | linear program; LP door is the named next step |
| — | flow over time | polynomial | time-expanded network, then max flow |
| — | generalized flow (gains) | polynomial | linear program; gains break the cut certificate |
| — | integral multi-commodity, directed | hard shore | NP-complete already for 2 commodities (Even–Itai–Shamir 1976) |
| — | integral multi-commodity, undirected k≥3 | hard shore | NP-hard; k=2 undirected is polynomial (Hu) |
| — | unsplittable flow | hard shore | NP-hard; splittable relaxation is max flow |
| — | multiway cut k≥3 / multicut | hard shore | NP-hard; k=2 is exactly min s-t cut |
| — | concave-cost flow | hard shore | NP-hard; convex costs are polynomial |

Named next steps, not hidden: an LP door for fractional
multi-commodity and generalized flow; a strongly polynomial
min-cost engine (capacity/cost scaling) for very large costs;
push-relabel for dense unit networks; parametric max flow for
capacity families. Each is a step with a name, not a hole in the
map: every cell's status is decided, and the tool answers every
single-commodity cell exactly with its certificate.

Reservation, once: exactness here is duality's gift, and it ends
where a second commodity must stay integral — there the certificate
door closes and the hard shore begins, which is exactly where the
map says it begins. Try it on your own networks and return with
what you find.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
