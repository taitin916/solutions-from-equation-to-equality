# Reservations — ILP family package

Symmetric reservations, last, as declared. The equation is
neither 100% wrong nor claimed 100% right in these reservations;
try it first. A partial error, if found, is kept beside the work
with the flawed line named.

- **Exactness is bought with speed.** Rational simplex verdicts
  carry no tolerance, and pay for it: on hard sparse binary
  instances a floating-point commercial solver (HiGHS, Gurobi)
  will open orders of magnitude more nodes per second. This tool
  is correctness-first; the scale cells name where it stands.
- **TU recognition is sufficient, not necessary.** Network,
  interval and bipartite-incidence shapes are recognised; a TU
  matrix of another shape falls to branch-and-bound and is still
  solved exactly, but the route label says `branch-and-bound`,
  not `lp-tu`. Recognising TU in general is polynomial but far
  heavier than this package.
- **Cut pool is cover cuts only.** No Gomory, MIR, clique or
  flow-cover cuts, no cut selection or aging. Instances whose
  strength lives in those cuts will branch more here.
- **No sparse floating revised simplex, no parallelism, no warm
  starts across nodes.** Each node LP is solved from scratch in
  rationals. Named next steps, in order: warm-start child LPs
  from the parent basis; Gomory/MIR cuts; a floating engine
  whose verdicts are re-proved exactly before they are reported.
- **Pool, counting and k-best need finite integer bounds** and
  enumerate assignments with LP pruning; counting optima is
  #P-hard in general and the enumeration says `censored` when its
  limit is hit rather than inventing a count.
- **IIS is for the LP relaxation.** An integer-infeasible model
  whose LP relaxation is feasible has no LP IIS; the exhausted
  tree is its proof, and it is not compressed into a small
  certificate here.
- **Alternative-optima for pure LP** uses reduced costs and can
  miss a degenerate alternative; the integer route (pool of two
  at the optimum) is exact where bounds are finite.
- **Verification denominators are declared, not universal.**
  Brute force reaches n ≤ 10-ish; beyond that, certificates
  (dual, Farkas, gap) and the independent solver carry the
  check. A mismatch beyond brute-force reach would be caught by
  a certificate failing, not by enumeration.
- **The heuristic has no approximation guarantee** in general —
  none exists for arbitrary ILP. What travels with it is the gap
  certificate, which bounds this instance, not the method.

What would change our mind: a brute-force mismatch in any cell,
a certificate that verifies on a wrong answer, a cut that cuts
off a feasible point, or an island instance routed to search.
Each is a named losing condition in the frozen declaration, and
the verification script is in the package so anyone can run it.
