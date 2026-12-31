# TSP family — closure map and one working tool

**Ali Sheikh — co-authored Humanity**

One tool for the whole travelling-salesman family, and the map of where
each of its doors closes. The solution is presented inside its declared
scope; the measurement is its witness. Try it and return with the first
line that fails.

## Use the tool

```bash
echo '{"dist": [[0,2,9,10],[1,0,6,4],[15,7,0,8],[6,3,12,0]]}' | python3 tsp_tool.py
```

Or from Python: `from tsp_tool import solve; solve(dist, delta_max=0.02)`.
`dist` is any square distance matrix — symmetric or asymmetric, metric
or not. The result carries the tour, its length, a guaranteed lower
bound, the certified deficiency δ_cert = (length − LB)/LB, the door
used, the operation count, and the closure-map coordinates of the
instance (n, symmetry, metric-violation fraction, predicted Held-Karp
states). Stdlib only; no installation.

## Files

- `tsp_tool.py` — the working tool (certificate door: heuristic tour +
  Held-Karp 1-tree bound, or assignment bound when asymmetric; exact
  Held-Karp DP door; symmetric branch-and-bound door; router by
  certificate first, inside declared budgets).
- `REPORT-EN.md` / `REPORT-AR.md` — the solution and its witness.
- `CLOSURE-MAP-EN.md` — generated closure-map tables.
- `DECLARATION-EN.md` — declaration (frozen before the run) and declaration record.
- `run.py` — witness grid; deterministic; rerun byte-identical.
- `results.csv`, `summary.json` — every row and the verdicts.
- `TRY-AND-AVOID-EN.md` / `TRY-AND-AVOID-AR.md` — routes to try, routes
  we do not recommend.
- `RESERVATIONS-EN.md` / `RESERVATIONS-AR.md` — reservations, last.
- `MANIFEST.txt` — SHA-256 of every file.

My deficiency is that I cannot try this for you, so try it yourself.
