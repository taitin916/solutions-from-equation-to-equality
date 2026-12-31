# Try these / we do not recommend these

## Try these

- Classify before you solve: kind, terminal count k, and ground
  (tree graph, k = 2, k = n) name the cheapest exact door.
- Ship the certificate with the answer: a lower bound beside the
  tree turns "approximately optimal" into an auditable δ_cert.
- Ask the unasked cells first: counting, lex smallest, k-best,
  replacement and sensitivity slack are exact reruns of the same
  subset DP, not new problems.
- Reuse one Dreyfus–Wagner table: prize-collecting, quota,
  forest partition and group cells all read the same DP.
- Grow moats for a lower bound: the primal–dual dual is a proved
  LB and a 2-approximation in the same pass.
- Put rectilinear instances on the Hanan grid and Euclidean
  triples on the Fermat point — both are exact doors, not
  heuristics.
- Report censored_fraction beside δ whenever a cap can bite.

## We do not recommend these

- Running subset DP past its budget because it usually finishes —
  3^k grows whether you watch it or not; name the cap instead.
- Trusting a heuristic tree without its lower bound; an
  uncertified cost is a claim, not a certificate.
- Calling a disconnected instance "no solution" without naming
  which terminals are cut off, or solving negative weights
  silently outside the declared scope.
- Approximating the NP-hard cells (bounded-degree, survivable,
  counting) silently instead of declaring the enumeration door
  and its censoring.
- Pooling denominators across cells into one headline percentage.
