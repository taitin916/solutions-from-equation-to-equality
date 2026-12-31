# Try these / we do not recommend these

## Try these

- **Certificate first.** Run differencing (Karmarkar-Karp) plus greedy
  plus flip/swap local search, and certify against the proved lower
  bound (congruence modulo 2·gcd, dominance) before paying for any
  exact door. At delta_max = 0.01 most instances are already closed.
- **Read the coordinates, then pick the axis that is still open.**
  DP bitset closes on total sum, meet-in-the-middle closes on n,
  branch and bound closes on structure, the certificate closes on
  relative residue. The cheapest predicted exact door is arithmetic,
  not habit.
- **Report the delta pair together.** Certified deficiency beside the
  censored fraction of exact references, same size, every table.
  Exact closure and certified closure are different lines; a row can
  be closed at the declared delta_max while its exact proof is
  censored, and both facts belong in the report.
- **Use the whole family from one tool.** Counting, enumeration,
  k-way, preassigned signs and the decision form share the same
  doors and the same certificate; do not rebuild them per question.
- **Freeze the declaration before the run.** Predictions marked known
  or open, losing conditions per prediction, controls that can fail.

## We do not recommend these

- **Opening an exact door first.** Where the certificate already
  meets delta_max, exact effort buys nothing the goal asked for.
- **Reading a certificate gap as a solution gap, or the reverse.**
  Dominance can make the bound exact on a family that looks hard
  (two-giants), while on the uniform ridge the heuristic difference
  can be far above the optimum in absolute terms yet already closed
  at the declared relative delta_max. Check which object — bound,
  answer, or relative line — is actually failing before redesigning.
- **Branch and bound on the uniform phase ridge at large n** inside a
  small node cap and calling the censored result a failure of the
  solution; it is a failure of exact proof at that cap, recorded as
  censored.
- **DP by sum when the total is astronomically large**, or
  meet-in-the-middle when n is large: each door closes on its own
  axis, and forcing a closed door wastes the budget the open door
  needed.
- **Presenting a censored exact reference as an optimum**, or a
  pooled rate without its denominator.
