# Set Cover family — closure map and one working tool

**Ali Sheikh — co-authored Humanity**

One tool for the whole family: minimum-cost and unweighted cover,
decision (≤ k sets / within budget), exact cover, hitting set,
budgeted maximum coverage, partial cover, multicover, counting
covers and minimum covers, and greedy approximation with a
lower-bound certificate. The instance is classified first —
interval sets and laminar families go to polynomial DP, a small
universe to subset DP, small k to parameterized branching, and
everything else to an exact branch-and-bound engine with packing
and dual lower bounds.

## Use it

```python
from set_cover import SetCover, hitting_set

sc = SetCover(universe=[0, 1, 2], sets=[[0, 1], [1, 2], [0, 2]],
              costs=[3, 3, 4])
sc.classify()       # structure + chosen route
sc.min_cost()       # {'cost': 6, 'cover': [...], 'route': ...}
sc.decision(k=2)    # feasible? witness?
sc.exact_cover()    # partition, cheapest
sc.max_coverage(k=1)
sc.partial(t=2)     # cover at least t, cheapest
sc.multicover(r=2)  # every element at least twice
sc.count_covers(); sc.count_min_covers()
sc.greedy()         # cover + lower_bound certificate + ratio_bound
hitting_set([[0, 1], [1, 2]])
```

Or from the command line with a JSON instance:

```
python3 set_cover.py instance.json
# {"universe": [0,1,2], "sets": [[0,1],[1,2]], "costs": [3,3],
#  "mode": "min_cost"}
```

Modes: `min_cost`, `decision`, `exact_cover`, `max_coverage`,
`partial`, `multicover`, `count_covers`, `count_min_covers`,
`greedy`, `classify`, `hitting_set`.

## Files

- `CLOSURE-MAP-EN.md` — every cell, its price, its island, its route.
- `DECLARATION-EN.md` — frozen before any run.
- `set_cover.py` — the tool (Python 3.12, standard library only).
- `verify.py` — every cell against brute force; writes
  `results.json`, `results.csv`, `timings.json`.
- `REPORT-AR.md` / `REPORT-EN.md` — the report.
- `TRY-AND-AVOID-EN.md` / `TRY-AND-AVOID-AR.md` — try / avoid.
- `RESERVATIONS-EN.md` / `RESERVATIONS-AR.md` — reservations, last.
- `MANIFEST.txt` — SHA-256 of every file.

*Reservation, once: this solution is presented correct and complete
in its declared scope; try it, discuss it with scientists,
researchers or trusted sources, and return with what you find.*

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
