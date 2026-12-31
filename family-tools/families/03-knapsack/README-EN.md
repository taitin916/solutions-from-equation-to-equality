# Knapsack family — closure map and one working tool

**Ali Sheikh — co-authored Humanity**

One tool for the whole 0/1 knapsack family, and the map of where each of
its doors closes. The solution is presented inside its declared scope;
the measurement is its witness. Try it and return with the first line
that fails.

## Use the tool

```bash
python3 knapsack_tool.py --capacity 10 --items 3:4,5:7,2:3,4:5,6:9
python3 knapsack_tool.py --capacity 1000 --items 120:300,450:900,80:150 --delta-max 0.01
```

Or from Python: `from knapsack_tool import solve; solve([(3,4),(5,7)], 10)`.
Items are `(weight, value)` positive integers. The result carries the
chosen set, its value, a guaranteed upper bound, the certified deficiency
δ_cert, the door used, the operation count, and the closure-map
coordinates of the instance. Stdlib only; no installation.

## Files

- `knapsack_tool.py` — the working tool (certificate, DP by capacity,
  DP by value, meet-in-the-middle, branch-and-bound; router by predicted
  cost inside a declared operation budget).
- `REPORT-EN.md` / `REPORT-AR.md` — the solution and its witness.
- `CLOSURE-MAP-EN.md` — generated closure-map tables.
- `DECLARATION-EN.md` — declaration (frozen before the run) and declaration record.
- `run.py` — witness grid; deterministic; rerun byte-identical.
  (Reference optimum uses numpy in the witness only; the tool does not.)
- `results.csv`, `summary.json` — every row and the verdicts.
- `TRY-AND-AVOID-EN.md` / `TRY-AND-AVOID-AR.md` — routes to try, routes
  we do not recommend.
- `RESERVATIONS-EN.md` / `RESERVATIONS-AR.md` — reservations, last.
- `MANIFEST.txt` — SHA-256 of every file.

My deficiency is that I cannot try this for you, so try it yourself.
