# Reservations — last, symmetric

The equation is neither 100% wrong nor claimed 100% right here. Try
first; if part of it is wrong, keep the partial error with the
researcher's comment naming the flawed line, and return with it.

- The witness grid is generated instances from eight declared families
  at n ≤ 32 for the NP-hard questions (n ≤ 800 for the polynomial
  pair), three weight laws, 3 instances per cell. Real networks with
  structure outside these families — power-law degree, geometric,
  temporal, directed, capacitated with lower bounds — are outside the
  declared scope; the tool still returns a certified δ_cert there for
  the questions it accepts, but the closure map does not claim their
  coordinates.
- Nonnegative weights are the scope wall, not a convenience: with
  negative weights minimum s-t cut is NP-hard. Directed graphs are
  accepted only by the flow door's mathematics, not by this tool's
  input contract.
- δmax = 0.01 is the headline governor. The spectral and isolating
  certificates were measured at that line; their behaviour at a far
  narrower δmax is descriptive in the tables, not a declared
  prediction.
- Operation counts are declared per door (residual-edge scan, matrix
  entry scan, branch-and-bound node, subset, flip evaluation), not
  wall-clock. A Stoer-Wagner matrix scan and a flow edge scan are not
  equal seconds; the budget comparison is by operations as declared.
  Stoer-Wagner uses numpy matrix scans when present — the operation
  count is the same either way, the seconds are not.
- P5 landed in its undecided band (bisection exact 12/18 on
  dense-plus-planted n = 32, between the declared half and the losing
  line). It is recorded as undecided, not rounded to a win.
- The exact reference is censored on 136/1,296 rows, 127 of them
  sparsest: true δ there is unknown, bounded only by δ_cert, and
  censored_fraction 0.105 stands beside every δ claim. The sparsest
  heuristic's median true δ 0 is over the 89 known optima only.
- The unasked-questions table is archive knowledge marked known; none
  of it was measured here except Gomory-Hu, which is calibrated. The
  Goemans-Williamson and Arora-Rao-Vazirani doors are named, not
  implemented; the tool certifies per instance instead.
- Nothing here is a claim about P versus NP. Exact doors closing on one
  axis while a certified answer stays open at a declared δmax is a
  measurement inside this family, in this scope.

Try it on your instances, discuss it with scientists and trusted
sources, and return with what you find — especially the first line
that fails.
