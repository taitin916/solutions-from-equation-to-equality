# Steiner family — closure map and one working tool

**Ali Sheikh — co-authored Humanity**

One tool (`steiner.py`, standard library only) closes the Steiner
family: it classifies the instance first — kind, terminal count,
ground — routes it to its cheapest exact door (Dreyfus–Wagner
subset DP inside a declared budget, polynomial doors for k ≤ 2,
k = n and tree graphs), and outside the budget answers with a
named approximation carrying a proved lower bound, so every
answer ships with δ_cert beside it.

Inside it also: counting optimal trees and the lexicographically
smallest, k-best trees, replacement cost and sensitivity slack
per edge, prize-collecting, node-weighted, directed Steiner
arborescence, Steiner forest (exact partition DP and primal–dual
2-approximation with dual bound), group Steiner, quota/k-Steiner,
bounded-degree and survivable trees, Euclidean Steiner trees
(Fermat triple exact, insertion heuristic with Steiner-ratio
bound), and rectilinear Steiner trees exact on the Hanan grid.

Start with `CLOSURE-MAP-EN.md` for the map and `REPORT-AR.md` for
the numbers; run `python3 verify.py` to reproduce every number.
The declaration in `DECLARATION-EN.md` was frozen before any run.

Reservation, once: outside the polynomial doors exactness is
bought with terminal count, subset size, or enumeration size; the
tool reports censoring or approximates with a named lower bound,
never silently. Try it on your own graphs and return with what
you find.

My deficiency is that I cannot try this for you, so try it yourself.
