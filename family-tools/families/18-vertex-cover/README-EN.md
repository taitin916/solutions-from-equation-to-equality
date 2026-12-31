# Vertex Cover family — closure map and one working tool

**Ali Sheikh — co-authored Humanity**

One tool, `vertex_cover.py`, closes the Vertex Cover family in its
declared scope: it classifies the instance first, routes bipartite,
tree, chordal/interval, degree-at-most-2 and bounded-treewidth
instances to their polynomial islands, kernelizes decision
instances before branching, solves the rest exactly by branch and
bound, and never returns an approximation without a lower-bound
certificate beside it.

Start with `CLOSURE-MAP-EN.md` for the family map: every cell, its
price, and its route. `REPORT-EN.md` / `REPORT-AR.md` present the
solution with its measurement as witness. `DECLARATION-EN.md` was
frozen before any run. `verify.py` reproduces
every number in the report against brute force; `results.json` and
`results.csv` are its deterministic output, `timings.json` the
measured times. `TRY-AND-AVOID-EN.md` / `TRY-AND-AVOID-AR.md` say
which ways to try and which to avoid. Reservations are last, in
`RESERVATIONS-EN.md` / `RESERVATIONS-AR.md`.

Run it:

```
python3 vertex_cover.py
python3 verify.py
```

Python 3 standard library only. Nothing here is published; this
package is delivered locally.

*Reservation, once: this solution is presented correct and complete
in its declared scope; try it, discuss it with scientists,
researchers or trusted sources, and return with what you find.*
