# Number partitioning family — closure map and one working tool

**Ali Sheikh — co-authored Humanity**

## The solution

`partition_tool.py` is one working tool for the whole number
partitioning family: any nonnegative numbers, split into two groups
whose sums are as close as possible. It returns the signs, both sums,
the difference D, a proved lower bound LB, the certified deficiency
delta_cert = (D − LB) / total, the door it used, and the instance's
closure-map coordinates (n, bits of the largest number, kappa, log2
of the expected number of perfect partitions for the uniform family,
gcd, dominance ratio, predicted cost of each exact door). The same
tool carries the rest of the family: exact counting of optimal
partitions, enumeration, k-way partitioning (minimize the largest
group sum), preassigned signs, approximation with an additive
guarantee eps · total, and the decision form. The solution is
presented as a solution inside its declared scope, and the
measurement below is its witness. The reservation, once: a result
that fails its declared line is recorded as failed here, and a result
that holds is not claimed beyond the families, sizes and budgets
declared in `DECLARATION-EN.md`. Try it on your instances and return with
the first line that fails.

The tool reads the instance and opens doors in certificate order, not
by habit:

1. **Certificate door** — Karmarkar-Karp differencing and LPT greedy,
   each improved by flip/swap local search, certified by a lower
   bound from congruence modulo 2·gcd and dominance. If delta_cert is
   at most delta_max (0.01 governing) the instance is closed and no
   exact door opens. If D = LB the answer is proved exact by the
   bound itself.
2. **Exact doors**, cheapest predicted first, inside a 5,000,000
   operation budget: bitset subset-sum DP (n · total/64) and
   meet-in-the-middle (2^ceil(n/2)).
3. If neither fits the budget, branch and bound (largest first, first
   sign fixed, congruence-rounded bound) runs to a 100,000 node cap,
   and the result is marked censored if exactness is still unproved.

## Closure map — where each door closes

Witness: 432 instances, six families (uniform, near-equal, geometric,
two-giants, clustered, planted-perfect), n in {24, 40, 64}, bits b in
{8, 24, 40, 64}, 6 per cell, declaration frozen before the run.
Generated tables are complete in `CLOSURE-MAP-EN.md`, every row in
`results.csv`. Calibration before the grid: every door against brute
force on 300 small instances — exact, counting, enumeration,
approximation, preassigned signs, verification, and both controls (a
corrupted bound and a flipped number, both through the verifier
itself) 300/300, k-way 70/70 on its rows.

- **The certificate door closed the whole grid at the declared
  delta_max.** The router returned exact or delta_cert at most 0.01
  on 432/432 (P3 held), and the certificate door alone is the door
  used on 432/432; no exact door ever opened. Maximum delta_cert on
  the grid is 0.00111 (clustered), and its median falls with n:
  3.35e-7 at 24, 2.51e-8 at 40, 4.65e-9 at 64. Exactness proved by
  the bound itself: 208/432 (69 at n=24, 69 at 40, 70 at 64).
- **Exact closure and certified closure are separate lines, and the
  separation is measured.** The exact reference is censored on
  64/432 (censored_fraction 0.1481, written beside delta at the same
  size), all of them at n=64 (64/144 = 44.4%: near-equal 18,
  planted-perfect 18, uniform 17, clustered 11), while the router
  itself is censored on 0/432 (P4 held). At n=64 meet-in-the-middle
  closes on the n axis (2^32 predicted operations) and DP on the
  total axis, and branch and bound at a 100,000 node cap does not
  prove the rest — yet the certified answer is closed, because the
  relative residue is orders below the declared line.
- **Uniform at n=64, b=64 is the purest picture of the separation.**
  Median delta_cert 2.67e-6, exact reference censored 6/6, router
  exact 0/6. P5's declared line was a median below 1e-6 and its
  losing condition 1e-4 or above; the result sits between them, so
  it is recorded **undecided**, neither held nor lost.
- **Each door closes on a different axis.** Cheapest predicted exact
  door: DP on 144/432, meet-in-the-middle on 288/432. DP is cheapest
  in every b=8 cell (108/108) and also at n=64, b=24 (36/36, because
  2^32 costs more than DP there); meet-in-the-middle is cheapest in
  every n=24, b at least 24 cell (108/108) (P7 held, [known] by
  arithmetic). The certificate closes on the relative-residue axis,
  branch and bound on the structure axis.
- **The families read the map.** Two-giants exact 72/72, geometric
  63/72, clustered 19/72, and uniform, near-equal and
  planted-perfect 18/72 each — exactly their b=8 cells.
  Planted-perfect: a perfect partition exists by construction on
  72/72, the heuristic found it on 18/72 (the b=8 cells), and the
  certificate still closed the rest at the relative line — existence
  of perfection, finding it, and proving it are three different
  places on the map.
- **The certificate never lies.** On the 368/432 rows whose exact
  reference is known: LB at most OPT at most D and delta_cert at
  least true delta on every row, zero violations (P2 held, [known],
  measured as a bug trap), maximum true delta 0.000754.

## A prediction that lost — recorded as it happened

- **P6 lost its second half.** The heuristic on two-giants was
  optimal on 72/72 rows with known reference (first half held), but
  its delta_cert before any exact door never exceeded delta_max
  (0/72, losing condition below 70%), and the router is exact on
  72/72. The reason is named: in the family as generated, the larger
  giant dominates the sum of the rest, so the dominance bound itself
  is exact and delta_cert = 0. The family intended to be
  certificate-hard turned out dominance-closed; the map reads that
  rather than hiding it, and TRY-AND-AVOID carries the route around
  it.

## New / improvements / fixes / still open

- **New:** the closure map itself — four doors, each closing on a
  different axis (total, n, structure, delta_max), with the
  certificate door measured as the widest at delta_max = 0.01: it
  closed 432/432 alone.
- **Improves:** the reading of the phase ridge. At n=64, b=64 exact
  proof is censored 6/6 while the certified answer sits at median
  2.67e-6; difficulty of proof is not difficulty of solution at the
  declared line.
- **Fixes:** opening an exact door first by habit, and reading a
  certificate gap as a solution gap or the reverse — two-giants and
  uniform are the two faces of that error.
- **Still open:** a lower bound stronger than congruence plus
  dominance (modular reachable residues, or a complete differencing
  CKK proof) for exact proof at n=64; counting and enumeration
  outside the exact-door budget (they return censored, not
  estimated); large k-way above the node cap; behaviour at delta_max
  far below 0.01, where closure lines move toward the exact doors by
  an amount this grid measures but did not declare as a prediction.

The delta pair together: achievement deficiency — router success
432/432 at delta_max = 0.01, maximum true delta 0.000754 over 368
known optima; specification censored_fraction 64/432 = 0.1481 for
the exact reference, and 0/432 censored for the router's certified
answer. Declaration frozen before the run, rerun
in a temporary copy byte-identical.

My deficiency is that I cannot try this for you, so try it yourself.
