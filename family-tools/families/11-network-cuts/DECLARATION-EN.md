# Network cuts family — closure map and one working tool (solution, not experiment)

## 1. Declaration

Reservation, once, both directions: this presents a solution inside its
declared scope; the measurement is its witness. A result that fails its
declared line is recorded as failed, and a result that holds is not claimed
beyond the families, sizes, and budgets declared here. Try it and return
with the first line that fails.

- γ (goal): one working tool for the network-cuts family — an undirected
  weighted graph with nonnegative weights, plus a named cut question —
  that returns the partition (or label assignment), its cut value, a
  guaranteed bound on the optimum, a certified deficiency δ_cert, the
  door it used, its operation count, and the closure-map coordinates of
  the instance; plus the map itself: which door is open for which
  question, where each exact door closes, and which questions were never
  asked yet are already closed by theorem.
- Questions in scope, six: (Q1) minimum s-t cut; (Q2) global minimum
  cut; (Q3) maximum cut; (Q4) minimum bisection, parts differing by at
  most one vertex; (Q5) multiway cut with k = 3 terminals; (Q6)
  sparsest cut, cut value divided by the smaller part size. The tool
  also carries a Gomory-Hu door: all-pairs minimum cuts from n − 1
  maximum flows, measured in calibration, not in the grid.
- μ (inclination): solution presentation, result first; inside the tool
  the inclination is certificate first — a polynomial door or a
  certified bound closes the instance before any exact search is opened.
- A (archive): knapsack and SAT family closure packages of 2026-12-30
 Theorems named in the map
  (max-flow min-cut, Stoer-Wagner, Gomory-Hu, Picard-Queyranne,
  Goemans-Williamson, Dahlhaus isolating cuts, planar maximum cut,
  sparsest-cut approximation) are archive knowledge, marked known, and
  are not measured as discoveries.
- δmax: 0.01 certified deficiency governing. δ_cert for a maximization
  is (UB − achieved) / UB; for a minimization it is
  (achieved − LB) / achieved. The δ pair is reported together —
  achievement δ beside specification censored_fraction (share of rows
  where no exact optimum was obtained inside the declared budget),
  equal size, every table. Censored rows stay in every denominator.
- π (denominator): every rate names its denominator; no pooled rate is
  a verdict. Operation, declared per door: one residual-edge scan in a
  flow door, one adjacency scan in Stoer-Wagner, one branch-and-bound
  node, one subset in brute force, one vertex-flip evaluation in local
  search. Wall-clock is reported separately and is not the effort
  measure.
- V (verification): calibration against brute force on 240 small graphs
  (n at most 10, all six questions, plus Gomory-Hu against all-pairs
  flow) before the grid; certificate check on every grid row where the
  optimum is known (bound on the correct side of the optimum, δ_cert at
  least the true δ); rerun of the whole grid in a temporary copy,
  byte-identical outputs.
- Control: a deliberately corrupted bound (maximization UB scaled by
  0.99, minimization LB scaled by 1.01) must be caught by V on the
  calibration set; if V passes it, the verifier is broken and no result
  stands. Easy cases (path and tree families) must solve exactly on
  every question.
- One factor moves per sweep: graph family, weight law, and n are the
  grid axes; within a cell only the seed moves. Seeds are deterministic:
  seed = 910000 + 1000·cell_index + rep, cell_index in declared order.
- Grid: families {path, cycle, random tree, grid graph, bipartite
  random, sparse random with mean degree about 4, dense random with
  edge probability 0.5, planted two-community}; weight laws {unit,
  uniform 1 to 10, lognormal heavy tail rounded to 3 decimals};
  n in {12, 20, 32}; 3 instances per cell; 216 graphs; six questions
  per graph; 1296 rows. Terminals: s = 0, t = n − 1 for Q1; terminals
  {0, n/2, n − 1} for Q5. A large-size sweep for the two polynomial
  doors only: sparse and dense random, unit weights, n in {200, 800},
  2 instances per cell, 8 graphs, 16 rows, reported apart from the grid.
- Doors in the tool: (1) flow door — Dinic maximum flow, exact for Q1,
  certificate is the flow value itself; (2) Stoer-Wagner, exact for Q2;
  (3) bipartite island — if the graph is bipartite and weights are
  nonnegative, the bipartition cuts every edge, exact for Q3;
  (4) certificate door for Q3, Q4, Q5, Q6 — local search (flip and swap
  improvement from deterministic seeded starts; isolating cuts for Q5)
  certified by a guaranteed bound: spectral bound n/4 · λmax(L) with a
  residual correction for Q3, global minimum cut as lower bound for Q4,
  half the sum of isolating cuts for Q5, global minimum cut divided by
  floor(n/2) for Q6; (5) exact search door — branch and bound for Q3,
  Q4, Q5 and brute force for Q6, node budget 200000 per row. Router:
  polynomial and island doors first; else certificate door, and if
  δ_cert is at most δmax stop; else exact search inside budget; if the
  budget ends first, the row is censored and the best partition with its
  bound is the answer.
- Reference optimum for the witness: the exact door run to completion
  inside the same 200000 node budget; where it does not complete, the
  optimum is unknown, bounds are recorded, true δ is not computed for
  that row, and the row counts in censored_fraction.
- Calibration before freezing the reading: brute-force calibration
  above is separate from the grid and does not enter its results; the
  grid's open predictions are about ordering and closure across cells,
  not about a single problem's answer, so no discovery calibration
  problem applies. Given facts supply tools, not the load-bearing step.
- Predictions:
  - P1 [known before the run] exact doors equal brute force on all 240
    calibration graphs and all six questions; Gomory-Hu equals all-pairs
    flow; the corrupted-bound control is caught on every calibration
    graph where the bound is tight enough to lie. Construction decides;
    this is a bug trap, not evidence.
  - P2 [known before the run] no certificate lies on any grid row where
    the optimum is known. Proof by the bound constructions; measured as
    a bug trap.
  - P3 [open] the router returns exact, or δ_cert at most 0.01, on at
    least 80% of the 1296 grid rows.
  - P4 [open] maximum-cut certificate: median δ_cert of the certificate
    door at n = 32, unit weights, is smaller on dense random than on
    sparse random — density tightens the spectral bound relative to the
    achieved cut.
  - P5 [open] bisection exact closure: exact search completes on every
    n = 12 row, and on at most half of the dense-random and planted
    rows at n = 32 inside the node budget.
  - P6 [open] multiway isolating heuristic: median true δ at most 0.10
    over rows where the optimum is known.
  - P7 [open] sparsest exact door closes by size alone: brute-force
    predicted cost 2^(n−1) crosses the 200000 budget between n = 20 and
    n = 32, so every n = 32 sparsest row is censored unless its
    certificate already meets δmax.
  - P8 [open] polynomial doors at scale: Q1 and Q2 exact on all 16
    large-sweep rows, and median operation count at n = 800 is at most
    100 times the median at n = 200 within each family — growth inside
    the polynomial door, no closure at these sizes.
- Losing conditions: any certificate violation; P3 below 70% (70–80% is
  the undecided band, reported as such); P4 ordering reversed; P5
  completion above 80% at n = 32 dense and planted, or any n = 12 row
  incomplete; P6 median above 0.20 (0.10–0.20 undecided); P7 any
  n = 32 sparsest row exact inside budget without certificate closure;
  P8 any large row inexact, or growth above 400 times (100–400
  undecided). Each prediction loses alone.
- Region: mixed by design — Q1 and Q2 are polynomial everywhere [known];
  path, tree, and bipartite families carry exact islands [known];
  Q3–Q6 on dense and planted graphs at n = 32 are at or past exact
  closure [open].

---
