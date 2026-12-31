# TSP family — closure map and one working tool

**Ali Sheikh — co-authored Humanity**

## The solution

`tsp_tool.py` is one working tool for the whole travelling-salesman
family: any square distance matrix, symmetric or asymmetric, metric or
not. It returns a tour, its length, a guaranteed lower bound, the
certified deficiency δ_cert = (length − LB)/LB, the door it used, its
operation count, and the closure-map coordinates of the instance (n,
symmetry, metric-violation fraction, predicted Held-Karp states). The
solution is presented as a solution inside its declared scope; the
measurement below is its witness. Reservation, once: a result that
fails its declared line is recorded as failed here, and a result that
holds is not claimed beyond the families, sizes, and budgets declared
in `DECLARATION-EN.md`. Try it on your own instances and return with the
first line that fails.

The tool opens doors in order of certificate, not habit:

1. **Certificate door** — multi-start nearest neighbour + 2-opt + Or-opt
   + iterated double-bridge kicks (symmetric), or assignment-subtour
   patching + relocate/swap/reversal local search (asymmetric),
   certified by a Held-Karp 1-tree lower bound with subgradient node
   potentials (symmetric) or an assignment/Hungarian lower bound
   (asymmetric). If δ_cert ≤ δmax (0.02 governing), the instance is
   already closed and no exact door opens.
2. **Exact Held-Karp door** — dynamic programming when its predicted
   state count n·2^(n−1) fits the 5,000,000-operation budget.
3. **Branch-and-bound door** (symmetric) — path extension with an MST
   spanning bound, 5,000-node budget; proves optimality or returns the
   incumbent marked censored.

## The closure map — where each door closes

Witness: 144 instances, six families (euclidean, clustered, grid,
metric-graph, nonmetric, asymmetric), n ∈ {12, 16, 24, 40}, 6 per
cell, declaration frozen before the run. Full generated tables:
`CLOSURE-MAP-EN.md`; every row: `results.csv`.

- **On metric ground the certificate door is the whole solution.** It
  closed 96/96 metric-family instances by itself at δmax = 0.02
  (prediction P5 held, line 90%), and on 80/144 instances overall its
  gap was exactly zero — the bound itself proved the tour optimal,
  no exact door opened. Median heuristic δ_cert at n=40: euclidean
  0.0020, clustered 0.0012, grid 0.0079, metric-graph 0.0039.
- **The heuristic tour is nearly always the optimum; the certificate
  is what closes.** Where OPT is known (100/144), the heuristic tour
  was already optimal on 99/100, worst true δ 0.0146; final true δ
  maximum 0.0000 over the same 100, beside censored_fraction
  44/144 = 0.3056 (exact reference censored at n ≥ 24 where the tool
  does not prove optimality). Symmetric heuristic optimality at
  n ≤ 16: 60/60 (P7 held).
- **Closure is a property of the ground, not of n alone.** At n=40,
  median heuristic δ_cert: euclidean 0.0020, asymmetric 0.0387
  (19.8×), nonmetric 0.0963 (49.4×) — P4 held past its 5× line for
  both families. The router closed 130/144 = 90.3% overall (P3 held,
  line 80%); the 14 censored rows are exactly nonmetric at n=40
  (6/6), asymmetric at n=24 (4/6) and n=40 (3/6), and one nonmetric
  at n=24. Every metric instance closed at every declared n.
- **The exact DP door closes between n=16 and n=24** — predicted
  states 524,288 against 201,326,592 across the 5,000,000 budget
  (P6, arithmetic). It opened 10 times (asymmetric n ≤ 16, one
  nonmetric n=16) and proved optimality 10/10.
- **The branch-and-bound door, as built, buys nothing where the
  certificate fails.** It opened on 7 instances (all nonmetric,
  n ≥ 24), proved optimality on 0/7 (P8 held), and never improved
  the lower bound inside its 5,000-node budget. A route to avoid in
  this form, not a problem: the named next step is branching on the
  1-tree degree violations with the subgradient bound inside the
  search, not an MST bound beside it.
- **The asymmetric certificate is the weak wall.** The assignment
  bound closed only 8/24 asymmetric instances at δmax; below n=24
  Held-Karp covers the gap, above it the row is censored with its
  gap recorded (median δ_cert 0.0341 at n=24, 0.0387 at n=40) even
  though the tour itself was optimal on 13/14 asymmetric instances
  where OPT is known. Certificate closure and tour closure are
  different axes; the map records both.

## Verification

Calibration before the grid, brute force at n=8, 10 instances per
family: exact DP = brute force 60/60, LB ≤ OPT ≤ heuristic length
60/60, corrupted bound (OPT × 1.01) caught by the verifier 60/60
(P1, known). Certificate violations on the grid: 0/100 rows with
known OPT (P2, known). Tour validity and length recomputed on every
row. Rerun in a temporary copy byte-identical (results.csv,
summary.json, CLOSURE-MAP-EN.md). Declaration frozen before the run,
`--check` OK after it.

## New, improvements, fixes, still open

- **New:** the TSP family in the closure-map form — one tool, three
  doors, coordinates on every answer; the metric/nonmetric/asymmetric
  closure ordering measured on one grid with one δmax.
- **Improvements:** the 2026-12-22 TSP sweeps measured deficiency
  ratios of a heuristic; this work adds the guaranteed bound, so
  every tour carries its own certificate, and exactness is proved
  inside the certificate door on 80/144 instances.
- **Fixes:** no earlier result is corrected; the earlier sweeps'
  numbers stand in their scope.
- **Still open:** asymmetric strengthening (subtour elimination),
  1-tree branch-and-bound, sizes past n=40, real-network instances.
  Each is a named next step, not a hidden gap.

Reservations are in `RESERVATIONS-EN.md`, last. Nothing was published.

My deficiency is that I cannot try this for you, so try it yourself.
