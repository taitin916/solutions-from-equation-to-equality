# Try these routes / we do not recommend these routes

## Try these routes

- **Classify before you search.** Check the structure first:
  no integers (LP), totally unimodular matrix with integral data
  (network, interval, bipartite incidence), one knapsack row,
  assignment shape. The island door is polynomial; search is the
  price only where the map says so.
- **Presolve before branching.** Bound-tightening from row
  activity, integer rounding of bounds, and binary probing fix
  variables and expose infeasibility before any node is opened.
- **Cover cuts at the root.** From a knapsack row over binaries,
  a minimal cover gives a valid cut that moves the root bound;
  check validity on feasible points, not on trust.
- **Heuristic incumbent first, bound beside it.** Rounding,
  randomized rounding, feasibility pump and local flips find a
  feasible point fast; the LP/tree bound beside it is the gap
  certificate. An incumbent without a bound is a claim, not a
  result.
- **Certificates for every verdict.** Primal point re-checked
  exactly; duals with complementary slackness for LP optimality;
  a Farkas ray for LP infeasibility; gap exactly 0 for integer
  optimality. If a checker cannot verify it, it is not done.
- **Tell infeasible and unbounded apart.** LP-unbounded with no
  integer feasible point is infeasible. Unbounded needs an
  integer witness plus an improving ray (scaled to an integer
  step).
- **Exact arithmetic for verdicts.** Rational simplex removes
  tolerance arguments: a bound is a bound, a gap of 0 is 0.
  Decimal input read through its string (0.1 = 1/10) removes
  float drift at the door.

## We do not recommend these routes

- **Branching before classifying** — paying exponential search
  for an instance whose structure already decided the answer
  (assignment solved by brute force, TU matrix branched on).
- **Rounding the LP optimum and calling it the answer** — the
  rounded point may be infeasible, and even when feasible its
  distance from optimal is unknown without the bound.
- **Floating-point verdicts near ties** — declaring optimal /
  infeasible / unbounded from a tolerance when the instance sits
  exactly on the boundary (2x = 1 has no integer point; a
  tolerance can invent one).
- **Cuts you have not checked for validity** — a sign error in a
  cover cut silently cuts off the optimum and the solver returns
  a confident wrong answer. (This package's first full run caught
  exactly that; see the report.)
- **Reporting a heuristic gap from the incumbent alone**, or a
  node/time budget hit as "optimal". Censored is a status with a
  named gap, never a silent success.
- **Enumerating without finite bounds**, or counting optima from
  a truncated pool. A pool that hit its limit is censored, and
  the count says so.
- **Trusting the solver's status string.** Re-check the point,
  the dual, the ray. The checkers are cheap; the mistake is not.
