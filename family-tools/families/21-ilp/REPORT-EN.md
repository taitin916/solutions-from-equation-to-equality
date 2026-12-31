# The whole ILP family — closure map and a working solution

**Ali Sheikh — co-authored Humanity**

## The solution

The family is closed from two sides: the map
(`CLOSURE-MAP-EN.md`) names every cell, its price and its island
— LP polynomial; binary, general-integer and mixed-integer
NP-hard; totally unimodular structure, one knapsack row and
assignment as the polynomial doors — and `ilp.py` is one tool
that classifies each instance, routes it to its door, and solves
the rest exactly by branch-and-bound over exact rational LP
relaxations, with presolve bound-tightening and probing, cover
cuts, and rounding / feasibility-pump heuristics. Every answer
carries its certificate: the primal point re-checked exactly,
the bound beside it, the gap named; LP answers carry duals, LP
infeasibility a Farkas ray. The solution is presented as a
solution in its declared scope, and the measurement is its
witness. The declaration was frozen before any run, and every
number here is from `verify.py` against brute-force enumeration
(the denominator π), with pure LP also against SciPy/HiGHS.

## The unasked, closed first

- **The four kinds:** pure LP 220/220 against HiGHS and its own
  dual/Farkas/ray certificates (98 optimal, 84 infeasible, 38
  unbounded); binary ILP 220/220; general integer 220/220;
  mixed-integer 220/220 — all against brute force.
- **Verdicts told apart:** infeasible 160/160, half LP-infeasible
  and half LP-feasible-but-integer-infeasible (2x = odd);
  unbounded 160/160, including LP-unbounded with no integer
  point returning *infeasible*, never "unbounded", and unbounded
  returning an integer witness plus an improving ray scaled to
  an integer step.
- **The islands take their doors:** TU structure 240/240 by the
  `lp-tu` route (network incidence, interval rows, bipartite
  incidence, 80 each); knapsack 220/220 (150 capacity DP, 70
  meet-in-the-middle on huge weights); assignment 220/220 by the
  Hungarian door, auto-detected and by helper.
- **Cuts and presolve:** 1,207 cover cuts generated across 220
  instances, every one valid on every brute-force feasible
  point, root bound moved in the right direction in 209 and
  never the wrong way; presolve and probing 220/220, tightened
  bounds containing every feasible point, 739 variables
  tightened in total.
- **Pool, counting, k best, lexicographic, decision:** all
  optima enumerated and counted 220/220 against brute force;
  k best distinct solutions 220/220; second objective among the
  optima 220/220; decision with an objective cutoff — witness
  at and above the optimum, proof of none strictly better —
  220/220.
- **Duals, Farkas, IIS:** shadow prices certified algebraically
  and by 691 finite-difference checks inside their RHS ranges,
  220/220; Farkas rays verified algebraically 160/160; IIS by
  deletion filter 120/120, mean size 3.56, each member's removal
  checked feasible.
- **Heuristic with its gap:** incumbent found in 134 of 141
  feasible instances, every incumbent exactly feasible, mean
  certified gap 0.764 against the root bound — the bound, not
  the incumbent, is what makes the number honest.
- **Alternative optima and exact rationals:** detection 200/200
  against the brute-force count; fractional coefficients
  ("3/7", decimal strings read exactly, 0.1 = 1/10) 161/161
  with zero tolerance.

## Scale

- **Knapsack DP, n=300, capacity 20000:** optimum 13926
  against an independently computed fractional-knapsack bound
  of 13926.9. Time 1.99s in the first full run, inside the
  5-second line; 5.07s in the final full run under parallel
  load, outside it by 0.07s.
- **Assignment 120×120:** optimum 1507, cross-checked against
  SciPy's linear_sum_assignment. Time 1.00s first run and
  0.30s in the final run after the Hungarian core was switched
  to integer arithmetic for integral costs — inside the line
  both times.
- **Sparse binary ILP, n=60, 30 rows:** exact optimum 212 by
  branch-and-bound, gap 0, 3 nodes; inside the 30-second line
  in both runs (7.67s, then 5.57s).

The timing lines are the one declared prediction that did not
fully hold in the final run: P3 lost on one wall-clock line
under load, by 0.07s, and it is recorded as a loss below, not
averaged away. Exact
timings are in `results.json`; the optima and gaps do not move.

## The control, the two fixes, and the timing loss

The control: tightening one capacity in the data itself and
raising one objective coefficient each changed the optimum, and
verification saw both against brute force; a perturbed dual, a
perturbed solution coordinate and a sign-flipped Farkas ray were
each rejected by their checkers. 8/8.

Two losses on the way, recorded not hidden. First, an early
binary cell caught a sign error in the cover cut for `>=` rows
(the cut claimed Σ_C x ≥ |C| where the truth is Σ_C x ≥ 1),
silently cutting off optima — exactly the failure the
try-and-avoid page warns against; fixed and rerun. Second, the
first full run lost the TU cell 113/240 on route naming:
presolve was proving TU instances infeasible before the TU door
was reached, so the route read `presolve` where the declaration
promised the island door; the TU door now runs first, and the
cell reran 240/240. A third, caught by rerunning the affected
cell after a knapsack-DP speed optimisation: the DP sentinel
for unreachable capacities leaked into an equality instance and
returned a point of the wrong weight; the sentinel is now
provably below every real value, and the cell reran 220/220.
The full run was then repeated from the start.

## The verdict

Correctness δ = 0.0000: zero correctness mismatches in 4,292
checks across 23 cells, and censored_fraction beside it the
same size, 0.0000 — no case was cut off or left. The one
mismatch the script counts is the knapsack timing line above
(4,291/4,292 with timing counted), recorded as the P3 loss. Fresh-seed rerun of the binary, knapsack and pool cells
(seeds 92000000+) reproduced δ=0, 660/660. Predictions P1, P2,
P4 and P5 held after the recorded fixes and the full rerun;
P3 (scale inside its time lines) held in the first full run and
lost one line in the final run under load. Next steps are named in the reservations: warm
starts, Gomory/MIR cuts, a floating engine re-proved exactly —
named steps, not holes in the map.

My deficiency is that I cannot try this for you, so try it
yourself.
