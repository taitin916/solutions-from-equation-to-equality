# Network cuts family — closure map and one working tool

**Ali Sheikh — co-authored Humanity**

One tool for the whole network-cuts family, and a map of where each of
its doors closes. The solution is presented inside its declared scope;
the measurement is its witness. Try it and return with the first line
that fails.

## Using the tool

```bash
python3 cuts_tool.py
```

Or from Python:

```python
from cuts_tool import solve, gomory_hu
edges = [(0, 1, 3.0), (1, 2, 2.0), (2, 3, 3.0), (0, 3, 1.0)]
r = solve(4, edges, "max_cut", seed=1)
tree, all_pairs, ops = gomory_hu(4, edges)
```

Questions: `min_st`, `global_min`, `max_cut`, `min_bisection`,
`multiway` (k = 3 terminals), `sparsest`. The graph is undirected with
nonnegative weights. The result carries the partition or label
assignment, its cut value, a guaranteed bound, the certified deficiency
δ_cert, the door used, the operation count, and the closure-map
coordinates of the instance. Standard library only, except that
Stoer-Wagner uses numpy matrix scans when numpy is present and falls
back to a pure-Python scan when it is not.

## Files

- `cuts_tool.py` — the working tool (flow door, Stoer-Wagner, bipartite
  island, certificate door, branch-and-bound / brute-force exact door,
  Gomory-Hu all-pairs).
- `REPORT-EN.md` / `REPORT-AR.md` — the solution and its witness.
- `CLOSURE-MAP-EN.md` — generated closure-map tables, including the
  unasked questions already closed by theorem.
- `DECLARATION-EN.md` — the declaration (frozen before the run) and the
  declaration record.
- `run.py` — the witness grid; deterministic; rerun byte-identical.
- `results.csv` and `summary.json` — every row and the verdicts.
- `TRY-AND-AVOID-EN.md` / `TRY-AND-AVOID-AR.md` — routes to try, routes
  we do not recommend.
- `RESERVATIONS-EN.md` / `RESERVATIONS-AR.md` — reservations, last.
- `MANIFEST.txt` — SHA-256 of every file.

My deficiency is that I cannot try this for you, so try it yourself.
