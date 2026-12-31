# Reservations — last, symmetric

These reservations are the experiment's memory, kept last. They do not
negate the solution in its declared scope, and the solution does not
negate them. Try it first; if part of it is wrong, keep the part that
works and name the flawed line.

- Correctness cells are small (n ≤ 14) because the references are
  brute force; the witness carries exactness to scale through the
  certificate (UB beside LB), which was itself control-tested
  (overfull bin, dropped item, inflated bound each caught 200/200).
- The configuration-LP bound is computed in floating point by cutting
  planes; its ceiling is taken with a 1e-6 tolerance. A bound that
  lands within that tolerance of an integer from above would be a
  flawed line — none did in the witness, and the weights can be
  rechecked bin by bin from `config_lp_bound()`.
- The heuristic stages (randomized restarts, large-neighbourhood
  search, fixed-K annealing) are deterministic under their declared
  seed but are effort, not proof: when they stall one bin above the
  bound, the answer is certified-within-one-bin, not exact, and the
  report says so instance by instance.
- Exact doors have declared scopes: subset DP n ≤ 22, configuration
  DP by state cap, bin completion by a 200,000-node budget.
  Censoring is reported as censored_fraction beside δ, never dropped
  and never silently approximated.
- Variable-sized bins, covering and rejection are exact for n ≤ 20
  and greedy with a stated bound beyond; cardinality and conflicts
  are exact upward searches whose cost grows with the conflict graph.
- Sizes are integers. Rational sizes enter by scaling; the
  configuration LP and subset doors assume the scaled capacity stays
  modest (C ≤ 500 for the LP door as routed).

The equation is neither claimed 100% right here nor 100% wrong:
declare the scope, try it, compare, and return with what you find.
