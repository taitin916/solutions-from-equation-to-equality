# Shortest-path family — closure map and one working tool

**Ali Sheikh — co-authored Humanity**

One tool (`shortest_path.py`, standard library only) closes the
shortest-path family: it classifies the instance first — unweighted /
0–1 / small-integer / non-negative / DAG / negative / negative cycle —
routes it to the cheapest exact door, and every answer carries a
distance-label certificate checkable in O(m) without trusting the
solver.

Inside it also: all-pairs (Johnson / Floyd–Warshall / repeated BFS by
density), k shortest paths (Yen), replacement paths and edge slack,
two disjoint paths (Suurballe), widest and minimax-edge paths,
multi-source, counting shortest paths, lexicographically smallest
shortest path, bicriteria Pareto paths, resource-constrained shortest
path, longest path (DAG and small general), A* and bidirectional
Dijkstra, and a negative-cycle witness with the exact −∞ set.

Start with `CLOSURE-MAP-EN.md` for the map and `REPORT-AR.md` for the
numbers; run `python3 verify.py` to reproduce every number. The
declaration in `DECLARATION-EN.md` was frozen before any run.

Reservation, once: outside the polynomial doors exactness is bought
with output size, budget size, or subset size, and the tool reports
censoring rather than approximating silently. Try it on your own
graphs and return with what you find.

My deficiency is that I cannot try this for you, so try it yourself.
