# Knapsack family — closure map and one working tool

**Ali Sheikh — co-authored Humanity**

## The solution

`knapsack_tool.py` is one working tool for the whole 0/1 knapsack family:
any weights, any values, any capacity. It returns the chosen set, its
value, a guaranteed upper bound, the certified deficiency
δ_cert = (UB − achieved)/UB, the door it used, its operation count, and
the closure-map coordinates of the instance (n, capacity fraction,
weight–value correlation, core size, LP gap, predicted cost of every
exact door). The solution is presented as a solution inside its declared
scope; the measurement below is its witness. Reservation, once: a result
that fails its declared line is recorded as failed here, and a result
that holds is not claimed beyond the families, sizes, and budgets
declared in `DECLARATION-EN.md`. Try it on your own instances and return with
the first line that fails.

The tool reads the instance in density order and opens doors in order of
certificate, not habit:

1. **Certificate door** — greedy + best single + 1-swap, certified by the
   LP (fractional) upper bound. If δ_cert ≤ δmax (0.01 governing), the
   instance is already closed and no exact door opens.
2. **Exact doors**, cheapest predicted first, inside a 5,000,000-operation
   budget: DP by capacity (n·(C+1)), DP by value (n·(V+1)),
   meet-in-the-middle (2^⌈n/2⌉), branch-and-bound with LP bound
   (predicted 2^(core/2)).
3. If no exact door fits, branch-and-bound runs to the budget to tighten
   the bound; the result is marked censored if δ_cert still exceeds δmax.

## The closure map — where each door closes

Witness: 972 instances, six families (uncorrelated, weakly / strongly /
inverse-strongly correlated, subset-sum v=w, similar-weights),
n ∈ {20, 40, 80}, W ∈ {10, 1000, 100000}, capacity fraction
f ∈ {0.2, 0.5, 0.8}, 6 per cell, declaration frozen before the run.
Full generated tables: `CLOSURE-MAP-EN.md`; every row: `results.csv`.

- **The certificate door opens wider as n grows.** It closed the
  instance by itself in 172/324 at n=20, 241/324 at n=40, 296/324 at
  n=80 (709/972 overall). The reason is measured: the LP gap
  (LP−OPT)/OPT, uncorrelated at W=1000, f=0.5, fell from median 0.0111
  at n=20 to 0.00712 at n=40 to 0.00141 at n=80 — the break item is one
  item against a growing total. Prediction P5 (gap at n=80 below half of
  n=20) held, by a factor of about 7.8.
- **Exactness closes in exactly one region, and the certified solution
  stays open there.** Branch-and-bound failed to finish inside 300,000
  nodes on 17/972 instances, every one strongly-correlated at n=80,
  W ≥ 1000. The exact reference itself is censored on 10/972, every one
  strongly-correlated at n=80, W=100000 (censored_fraction 0.0103,
  reported beside δ at equal size). Yet the router still returned
  δ_cert ≤ 0.01 on 972/972 instances (P3 held at 100%, declared line
  95%), because in that same region the certificate median δ_cert is
  0.00274. Closure of the exact door is not closure of the solution at
  the declared δmax — that separation is the map's main line.
- **Subset-sum is the mirror image.** Its core is the whole instance
  (core = n in every cell, all densities equal), yet median B&B nodes at
  n=80 are 1 at W=10 and W=1000 and 4,300 at W=100000: the LP bound is
  the capacity itself and greedy+swap nearly fills it. The certificate
  door closed 95.1% of subset-sum instances, the highest of any family.
- **DP by capacity is the insurance door, not the cheapest door.** It is
  the cheapest predicted exact door only where the core is huge
  (subset-sum, strongly-correlated, weakly-correlated at W=10, n=80);
  overall the cheapest predicted door was B&B on 693/972, DP-capacity
  187/972, MITM 88/972, DP-value 4/972. DP-capacity closes along the
  capacity axis: predicted cost n·(C+1) crosses the 5,000,000 budget at
  C ≈ 62,500 when n=80. MITM closes along n: 2^⌈n/2⌉ crosses the budget
  near n=46. B&B closes along correlation at large W. Each door closes
  on a different axis; the router's job is to read the coordinates and
  pick the axis that is still open.
- **511/972 results are exact** (263 through an exact door, 248 through
  the certificate meeting the floored LP bound). Median router effort
  501 operations, maximum 3,278,549, inside budget on every row.
  True deficiency where the optimum is known (962/972 rows): maximum
  0.00986, and the certificate never lied — 0 violations in 962 checks
  (P2, known before the run, measured as a bug trap). Calibration:
  exact doors = brute force 300/300, and the deliberately corrupted
  bound (UB × 0.99) was caught 300/300 (P1).

## Predictions that lost — recorded as they fell

- **P4 lost.** At n=80, W=1000, f=0.5, median B&B nodes: strongly-
  correlated 182,528 against uncorrelated 320 (about 571×, that half
  held), but subset-sum 1 against 320 — the ordering reversed for the
  named reason above: equal densities make the LP bound equal to the
  capacity, so there is almost nothing to branch on.
- **P6 lost.** DP-by-capacity was the cheapest predicted exact door on
  only 94/324 instances at W=10, not every cell: when the core is small,
  predicted B&B cost 2^(core/2) is smaller. The second half held:
  MITM or B&B cheapest on 108/108 at W=100000, n=20.
- **P7 lost its line, above its losing condition.** Spearman correlation
  between core size and log10(B&B nodes) over the 955 finished rows is
  0.410, below the declared 0.7 and above the declared losing line 0.4.
  The core coordinate is blind exactly where densities are equal
  (subset-sum core = n, nodes ≈ 1) and miscalibrated by family:
  median actual/predicted B&B nodes 5.11 inverse-strongly, 3.68
  uncorrelated, 1.02 similar-weights, 0.25 strongly, 0.045 weakly,
  ≈0 subset-sum. The named next step is a family-aware node prediction
  (density spread and gap measured in items), not core size alone.
  The router succeeded anyway because the certificate door runs first
  and the budget is generous; that is recorded, not hidden.

## New / improvements / fixes / still open

- **New:** the closure map itself — five doors, each closing on a
  different axis (n, capacity, value, correlation, δmax), with the
  certificate door measured as the widest at δmax = 0.01.
- **Improves:** the subset-sum door line. Subset-sum inside knapsack is
  not the hard corner for the certified solution; strongly-correlated
  is, and only for exactness.
- **Fixes:** the habit of opening an exact door first. On 709/972
  instances the certificate had already closed the question at the
  declared δmax; exact effort there buys nothing the goal asked for.
- **Still open:** family-aware B&B node prediction (P7); the exact
  reference in the strongly-correlated n=80, W=100000 region
  (10/972 censored); behaviour at δmax far below 0.01 — descriptively,
  δ_cert ≤ 0.001 on 65.7% of rows and δ_cert = 0 on 52.6%, so a tighter
  δmax moves the closure boundary toward the exact doors, by an amount
  this grid measures but did not declare as a prediction.

δ pair, together: achievement δ — router success 972/972 at δmax = 0.01,
true δ maximum 0.00986 over 962 known optima; specification
censored_fraction 10/972 = 0.0103 for the exact reference, 0/972 censored
for the router's certified answer. Declaration frozen before the run, rerun in a temporary copy byte-identical.

My deficiency is that I cannot try this for you, so try it yourself.
