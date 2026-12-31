# TSP family — closure map and one working tool (solution, not experiment)

## 1. Declaration

Reservation, once, both directions: this presents a solution inside its
declared scope; the measurement is its witness. A result that fails its
declared line is recorded as failed, and a result that holds is not claimed
beyond the families, sizes, and budgets declared here. Try it and return
with the first line that fails.

- γ (goal): one working tool for the travelling-salesman family — any
  square distance matrix, symmetric or asymmetric, metric or not — that
  returns a tour, its length, a guaranteed lower bound, a certified
  deficiency δ_cert = (length − LB)/LB, the door it used, an operation
  count, and the closure-map coordinates of the instance; plus the map
  itself: which door is open where, and where each door closes.
- μ (inclination): solution presentation, result first; inside the tool
  the inclination is certificate before exactness — a tour with a bound
  that already closes the instance at δmax is the answer, and exact
  doors open only where the certificate cannot close it.
- A (archive): TSP work of 2026-12-22 (δ 0.01% and 67% sweeps),
  deficiency-sweep package, SAT-family and knapsack closure works of
  2026-12-30 for the work form. 
- δmax: 0.02 certified deficiency governing; δ pair reported together —
  achievement δ (true deficiency (length − OPT)/OPT where the optimum is
  known) beside specification censored_fraction (share of instances
  where no exact reference was obtained inside the reference budget),
  equal size, every table. Sign: δ ≥ 0 is shortfall above the optimum;
  δ_cert ≥ δ always, since LB ≤ OPT.
- π (denominator): every rate names its denominator; no pooled rate is a
  verdict. Operation = one nearest-neighbour scan step, one 2-opt pair
  check, one Or-opt candidate, one Prim relaxation, one Hungarian inner
  step, one DP state, or one B&B node expansion weighted by n²,
  declared per door in the tool; wall-clock is reported separately and
  is not the effort measure.
- V (verification): calibration against brute-force enumeration at n=8,
  10 instances per family, before the grid (exact DP = brute force,
  LB ≤ OPT ≤ heuristic length on every calibration instance);
  certificate check on every grid row where OPT is known (LB ≤ OPT and
  δ_cert ≥ true δ); tour validity and length recomputed on every row;
  rerun of the whole grid in a temporary copy, byte-identical outputs.
- Control: a deliberately corrupted bound (LB replaced by OPT × 1.01 on
  the calibration set) must be caught by V on every calibration
  instance; if V passes it, the verifier is broken and no result
  stands. Easy cases (grid family, n=12) must certify at δmax.
- One factor moves per sweep: family and n are the grid axes; within a
  cell only the seed moves. Seeds are deterministic:
  seed = 800000 + 1000·cell_index + rep, cell_index in declared order
  (family-major, then n), rep in 0..5. Tool seed = rep.
- Grid: families {euclidean (uniform unit square), clustered (4 centres,
  Gaussian σ=0.05 clipped to the square), grid (square lattice, jitter
  ±0.3 cell), metric-graph (all-pairs shortest paths of a random
  symmetric matrix — metric, non-Euclidean), nonmetric (symmetric
  uniform [0,1]), asymmetric (independent uniform [0,1])};
  n ∈ {12, 16, 24, 40}; 6 instances per cell; 144 instances.
- Doors in the tool: (1) certificate door — multi-start nearest
  neighbour + 2-opt + Or-opt + iterated double-bridge kicks (symmetric)
  or assignment-subtour patching + relocate/swap/reversal local search
  (asymmetric), certified by a Held-Karp 1-tree lower bound with
  subgradient node potentials, 300 iterations (symmetric), or an
  assignment/Hungarian lower bound (asymmetric); (2) exact Held-Karp DP
  when predicted states n·2^(n−1) fit the 5,000,000-operation budget;
  (3) symmetric branch-and-bound, path extension with MST spanning
  bound, 5,000-node budget. Router: if δ_cert ≤ δmax, stop at the
  certificate; else Held-Karp if it fits; else B&B if symmetric; else
  the row is censored with its certificate gap recorded.
- Reference optimum for the witness: Held-Karp DP for every instance at
  n ≤ 16; at n ≥ 24, OPT is known only where the tool proves it
  (certificate gap zero or B&B proof), otherwise the reference is
  censored — OPT unknown, bounds [LB, length] recorded, true δ not
  computed for that row. Censored rows stay in every denominator.
- Calibration before freezing the reading: a separate pilot on disjoint
  seeds (4 instances per cell, seeds from 999000) set δmax = 0.02 —
  metric families mostly certified inside it, nonmetric and asymmetric
  at n=40 mostly outside it — and does not enter the grid results. The
  grid's open predictions are about ordering and closure on fresh seeds,
  not about a single problem's answer, so no discovery calibration
  problem applies. Given facts supply tools, not the load-bearing step.
- Predictions:
  - P1 [known before the run] exact DP = brute force on all 60
    calibration instances; corrupted-bound control is caught 60/60.
    (Construction decides; control.)
  - P2 [known before the run] certificate never lies on any row where
    OPT is known. (Proof by 1-tree/assignment relaxation; measured as
    a bug trap.)
  - P3 [open] router returns exact or δ_cert ≤ 0.02 inside budget on
    at least 80% of the 144 instances.
  - P4 [open] closure ordering at n=40: median heuristic δ_cert for
    asymmetric and for nonmetric each at least 5× the euclidean median.
  - P5 [open] certificate door alone closes at least 90% of the 96
    metric-family instances (euclidean, clustered, grid, metric-graph).
  - P6 [known before the run] Held-Karp predicted states cross the
    5,000,000 budget between n=16 (524,288) and n=24 (201,326,592):
    the exact DP door is open at n ≤ 16 and closed at n ≥ 24.
    (Arithmetic decides.)
  - P7 [open] heuristic tour is already optimal on at least 90% of
    symmetric instances at n ≤ 16 where OPT is known (60 instances).
  - P8 [open] branch-and-bound proves optimality on at most half of
    the instances where it opens at n ≥ 24.
- Losing conditions: any certificate violation; P3 below 70% (70–80%
  is the undecided band, reported as such); P4 ordering reversed or
  below 2× for either family; P5 below 80% (80–90% undecided); P7
  below 75% (75–90% undecided); P8 above half. Each prediction loses
  alone.
- Region: mixed by design — metric families at all declared n are
  expected easy [open, P5], nonmetric and asymmetric at n=40 are at or
  past closure [open, P4].

---
