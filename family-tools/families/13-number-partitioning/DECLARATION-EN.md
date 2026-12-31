# Number partitioning family — closure map and one working tool (solution, not experiment)

## 1. Declaration

Reservation, once, both directions: this presents a solution inside its
declared scope; the measurement is its witness. A result that fails its
declared line is recorded as failed, and a result that holds is not
claimed beyond the families, sizes, and budgets declared here. Try it
and return with the first line that fails.

- γ (goal): one working tool for the number partitioning family — any
  nonnegative numbers, split into two groups with sums as close as
  possible — returning the signs, both sums, the difference D, a proved
  lower bound LB, the certified deficiency
  δ_cert = (D − LB) / total, the door it used, and the closure-map
  coordinates of the instance; plus the map itself: which door is open
  where, and where each door closes. The same tool carries the rest of
  the family: exact counting of optimal partitions, enumeration of
  optimal assignments, k-way partitioning, preassigned signs, a
  trimming FPTAS with additive guarantee eps · total, and the decision
  form.
- μ (inclination): solution presentation, result first; inside the tool
  the inclination is certificate first — differencing and local search
  read the instance before any exact door is paid for.
- A (archive): subset-sum door and door-law packages, family-solution
  package, knapsack closure package of the same day. Nothing from
  outside the workspace; all instances generated deterministically by
  the declared generator below.
- δmax: 0.01 certified deficiency governing. δ pair reported together —
  achievement δ (true deficiency (D − OPT) / total where the exact
  reference is known, and δ_cert everywhere) beside specification
  censored_fraction (share of rows where the exact reference was not
  obtained inside its declared cap), equal size, every table. δ sign:
  nonnegative shortfall only; δ_cert is never below true δ when both
  are known, by construction of LB.
- π (denominator): every rate names its denominator; no pooled rate is
  a verdict. Operation, declared per door: one DP word-step
  n · (total/64 + 1) predicted for the bitset door, one generated
  subset 2^ceil(n/2) predicted for meet-in-the-middle, one visited
  node for branch and bound, one flip/swap evaluation for local
  search. Wall-clock is not the effort measure.
- V (verification): calibration against brute force on 300 small
  instances (n from 8 to 20, all six families, b in 4, 8, 12, 16)
  before the grid, covering exact solve, counting, enumeration,
  approximation guarantee, preassigned signs, and k-way on rows with
  n at most 10; certificate check on every grid row where the
  reference is known (LB at most OPT at most D, and δ_cert at least
  true δ); rerun of the whole run in a temporary copy, byte-identical
  outputs.
- Control: a deliberately corrupted lower bound (raised one congruence
  step past the optimum) and a deliberately flipped number (first
  number raised by one congruence step after solving) must both be
  caught by V on the calibration set; if either passes, the verifier
  is broken and no result stands. Easy cases (b = 4) must solve
  exactly.
- One factor moves per sweep: family, n, and bit length b are the grid
  axes; within a cell only the seed moves. Seeds are deterministic:
  seed = 700000 + 1000 · cell_index + rep, cell_index in declared
  order (family, then n, then b), rep from 0 to 5.
- Grid: families {uniform, near-equal, geometric, two-giants,
  clustered, planted-perfect}; n in {24, 40, 64}; b in {8, 24, 40,
  64}; 6 instances per cell; 432 instances. Generators: uniform
  integers in [1, 2^b]; near-equal 2^b plus uniform in [0, 2^b/16];
  geometric exponents spread evenly from 0 to b with noise below a
  quarter of each power, shuffled; two-giants 2^b and 2^b − 2^(b−2)
  plus n − 2 numbers uniform in [1, 2^(b−8)], shuffled; clustered
  half uniform in [2^(b−1), 2^b] and half uniform in [1, 2^(b/2)],
  shuffled; planted-perfect n − 1 numbers uniform in [1, 2^b] with
  random signs and a last number equal to the absolute signed sum,
  redrawn until it lies in (0, 2^(b+2)], shuffled, so a perfect
  partition exists by construction.
- Doors in the tool: (1) certificate door — Karmarkar-Karp
  differencing and LPT greedy, each improved by best flip/swap local
  search, certified by LB from congruence modulo 2·gcd and dominance;
  if δ_cert is at most δmax the router stops there, and one
  deterministic annealing pass of 20000 flips runs before any exact
  door is paid for. (2) DP bitset subset-sum, predicted cost
  n · (total/64 + 1). (3) Meet-in-the-middle, predicted cost
  2^ceil(n/2). (4) Branch and bound, largest first, first sign fixed,
  congruence-rounded bound, node cap 100000. Router: cheapest
  predicted exact door inside the operation budget 5000000; if neither
  DP nor meet-in-the-middle fits, branch and bound runs to its node
  cap and the row is censored if exactness is still unproved.
- Reference optimum for the witness: meet-in-the-middle for n at most
  40; else DP when its predicted cost fits the budget; else the
  certificate when the heuristic already meets LB; else branch and
  bound to 100000 nodes with the heuristic incumbent. Reference
  censored rows stay in every denominator and true δ is not computed
  for them.
- Calibration before freezing the reading: the brute-force calibration
  above is separate from the grid and does not enter its results; the
  grid's open predictions are about ordering and closure across cells,
  not about a single problem's answer, so no discovery calibration
  problem applies. Given facts supply tools, not the load-bearing step.
- Predictions:
  - P1 [known before the run] every calibrated door agrees with brute
    force on its denominator, and both controls are caught on all 300
    calibration rows. (Construction decides; control.)
  - P2 [known before the run] the certificate never lies on any row
    where the reference is known. (Proof from the congruence and
    dominance bounds; measured as a bug trap.)
  - P3 [open] the router returns exact or δ_cert at most 0.01 inside
    budget on at least 95% of the 432 instances.
  - P4 [open] exact closure and certified closure separate at n = 64:
    the exact reference is censored on at least 20% of the 144 rows
    there, while the router itself is censored on at most 5% of them.
  - P5 [open] uniform family at n = 64, b = 64: median δ_cert below
    0.000001 while the exact reference is censored on at least half
    of the 6 rows — the certificate closes where exact proof does not.
  - P6 [open] two-giants family: the heuristic difference equals the
    reference optimum on at least 90% of its rows where the reference
    is known, yet its δ_cert before any exact door is above δmax on
    at least 90% of its 72 rows — a certificate gap, not a solution
    gap.
  - P7 [known before the run] cheapest predicted exact door reads the
    axes by arithmetic: DP in every b = 8 cell, meet-in-the-middle in
    every cell with n = 24 and b at least 24. (Cost formulas decide;
    recorded as the map's axis reading.)
- Losing conditions: any certificate violation; P3 below 90% (90–95%
  is the undecided band, reported as such); P4 reference censored
  below 5% at n = 64 or router censored above 10% there (between the
  declared lines and these is undecided); P5 median δ_cert at least
  0.0001 or reference censored 0 of 6; P6 either rate below 70%
  (70–90% undecided). Each prediction loses alone.
- Region: mixed by design — b = 8 cells are easy [known]; n = 64 with
  b at least 40 sits at or past exact closure for the declared caps
  [open]; two-giants cells are certificate-hard at every size [open].

---
