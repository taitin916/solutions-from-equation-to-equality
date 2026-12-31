# ILP family — closure map and one working tool

**Ali Sheikh — co-authored Humanity**

One tool for the whole integer linear programming family: LP,
binary ILP, general integer and mixed-integer programs, with the
polynomial islands routed to their cheap doors and every answer
carrying its certificate.

- `CLOSURE-MAP-EN.md` — every cell of the family, its price, its
  island, and the route the tool takes.
- `ilp.py` — the tool (Python 3, standard library only, exact
  rational arithmetic). `solve(model)` classifies and solves;
  beside it `lp_solve`, `classify`, `presolve`,
  `generate_cover_cuts`, `heuristic`, `enumerate_solutions`,
  `count_optima`, `k_best`, `lexicographic`, `decision`, `iis`,
  `assignment`, and the certificate checkers `check_solution`,
  `check_dual`, `check_farkas`. CLI: `python3 ilp.py model.json`.
- `DECLARATION-EN.md` — the declaration, written before any run.
- `verify.py` — brute-force / independent-solver verification of
  every cell; writes `results.json` / `results.csv`.
  `python3 verify.py --fresh` reruns three cells on fresh seeds.
- `REPORT-EN.md` / `REPORT-AR.md` — the solution report.
- `TRY-AND-AVOID-EN.md` / `TRY-AND-AVOID-AR.md` — routes to try,
  routes to avoid.
- `RESERVATIONS-EN.md` / `RESERVATIONS-AR.md` — symmetric
  reservations, last.
- `MANIFEST.txt` — SHA-256 of every file.

Model format: a dict with `sense` ("min"/"max"), `c`, `A`,
`senses` ("<=", ">=", "="), `b`, `lb`/`ub` (None = infinite),
`integrality` ("continuous"/"integer"/"binary"). Numbers may be
int, float (read through its decimal string: 0.1 means exactly
1/10), string ("3/7") or Fraction.

Reservation, once: this package presents itself correct and
complete in its declared scope; try it, discuss it with
scientists, researchers or trusted sources, and return with what
you find.
