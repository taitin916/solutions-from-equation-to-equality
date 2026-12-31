# Knapsack family — closure map and one working tool (solution, not experiment)

## 1. Declaration

Reservation, once, both directions: this presents a solution inside its
declared scope; the measurement is its witness. A result that fails its
declared line is recorded as failed, and a result that holds is not claimed
beyond the families, sizes, and budgets declared here. Try it and return
with the first line that fails.

- γ (goal): one working tool for the 0/1 knapsack family — any weights,
  values, capacity — that returns a chosen set, its value, a guaranteed
  upper bound, a certified deficiency δ_cert = (UB − achieved)/UB, the
  door it used, and the closure-map coordinates of the instance; plus the
  map itself: which door is open where, and where each door closes.
- μ (inclination): solution presentation, result first; density order is
  the inclination inside the tool (greedy, LP bound, branch-and-bound,
  core coordinate all read the instance in density order).
- A (archive): subset-sum door and door-law packages, family-solution
  package, knapsack/subset-sum work of 2026-12-22, solutions 01–08.
  
- δmax: 0.01 certified deficiency governing; δ pair reported together —
  achievement δ (true deficiency where the optimum is known) beside
  specification censored_fraction (share of cells where no exact reference
  was obtained inside the reference budget), equal size, every table.
- π (denominator): every rate names its denominator; no pooled rate is a
  verdict. Operation = one DP cell update, one generated MITM subset, one
  B&B node, or one greedy scan step, declared per door; wall-clock is
  reported separately and is not the effort measure.
- V (verification): calibration against brute force on 300 small instances
  (n ≤ 18, all six families) before the grid; certificate check on every
  grid row (achieved ≤ OPT ≤ UB and δ_cert ≥ true δ wherever OPT known);
  rerun of the whole grid in a temporary copy, byte-identical outputs.
- Control: a deliberately corrupted bound (UB scaled by 0.99) must be
  caught by V on the calibration set; if V passes it, the verifier is
  broken and no result stands. Easy cases (W=10) must solve exactly.
- One factor moves per sweep: family, n, W, capacity fraction f are the
  grid axes; within a cell only the seed moves. Seeds are deterministic:
  seed = 700000 + 1000·cell_index + rep, cell_index in declared order.
- Grid: families {uncorrelated, weakly-correlated, strongly-correlated,
  inverse-strongly-correlated, subset-sum (v=w), similar-weights};
  n ∈ {20, 40, 80}; W ∈ {10, 1000, 100000}; f = C/Σw ∈ {0.2, 0.5, 0.8};
  6 instances per cell; 972 instances. Generator (Pisinger forms):
  uncorrelated w,v ~ U[1,W]; weakly v = w + U[−W/10, W/10] clipped ≥1;
  strongly v = w + W/10; inverse v = (W+1−w) + W/10; subset-sum v = w;
  similar-weights w ~ U[W, W+W/10], v ~ U[1,W]. C = floor(f·Σw).
- Doors in the tool: (1) certificate door — greedy density + best single
  + 1-swap improvement, certified by the LP (fractional) upper bound;
  (2) DP by capacity, predicted cost n·(C+1); (3) DP by value, n·(V+1);
  (4) meet-in-the-middle, 2^⌈n/2⌉ subsets; (5) branch-and-bound in
  density order with LP bound, node budget. Router: if δ_cert ≤ δmax,
  stop at the certificate; else cheapest predicted exact door inside the
  operation budget 5,000,000; B&B predicted nodes = 2^(core/2) capped,
  core = items whose density is within the LP gap band of the break item
  (declared heuristic, itself measured). If no exact door fits, B&B runs
  to budget to tighten UB; the row is censored if final δ_cert > δmax.
- Reference optimum for the witness: B&B to 300,000 nodes, else DP by
  capacity (numpy witness only, not in the tool) when C ≤ 400,000, else
  censored reference — OPT unknown, bounds [best, LP] recorded, true δ
  not computed for that row. Censored rows stay in every denominator.
- Calibration before freezing the reading: brute-force calibration above
  is separate from the grid and does not enter its results; the grid's
  open predictions are about ordering and closure, not about a single
  problem's answer, so no discovery calibration problem applies. Given
  facts supply tools, not the load-bearing step.
- Predictions:
  - P1 [known before the run] tool exact doors = brute force 300/300;
    corrupted-bound control is caught. (Construction decides; control.)
  - P2 [known before the run] certificate never lies on any row where OPT
    is known. (Proof by LP relaxation; measured as a bug trap.)
  - P3 [open] router returns exact or δ_cert ≤ 0.01 inside budget on at
    least 95% of the 972 instances.
  - P4 [open] closure ordering at n=80, W=1000, f=0.5: median B&B nodes
    for strongly-correlated and subset-sum each at least 10× the
    uncorrelated median.
  - P5 [open] LP gap (LP−OPT)/OPT, uncorrelated, W=1000, f=0.5: median
    at n=80 below half the median at n=20.
  - P6 [open] cheapest predicted exact door: DP-by-capacity in every
    W=10 cell; at W=100000, n=20, MITM or B&B in every family cell.
  - P7 [open] core coordinate predicts B&B closure: Spearman correlation
    between core size and log10(B&B nodes) at least 0.7 over rows where
    B&B finished.
- Losing conditions: any certificate violation; P3 below 90% (90–95% is
  the undecided band, reported as such); P4 ordering reversed or below
  2×; P5 ratio at or above 1; P7 below 0.4. Each prediction loses alone.
- Region: mixed by design — W=10 cells are easy [known], strongly-
  correlated/subset-sum at W=100000, n=80 are at or past closure [open].

---
