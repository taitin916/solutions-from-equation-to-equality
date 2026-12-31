# Try these / we do not recommend these

## Try these

- Route by door first: bipartite, general, weighted, stable,
  counting, online. The door names the algorithm and the
  certificate; guessing the algorithm before the door wastes the
  structure the instance already carries.
- Ask for the certificate beside the matching: König cover, Hall
  set, dual potentials, Tutte barrier. A matching with its
  certificate is checkable by a stranger; a matching alone is a
  claim.
- When a matching falls short, name the shortfall: the Hall set or
  the Tutte barrier says exactly which vertices cannot be matched
  and why, instead of reporting a smaller number.
- Count exactly where subset DP reaches, and say the scope out
  loud (n ≤ 22) where it stops.
- Split denominators: adversarial and random online models are
  different measurements; Ranking's advantage lives in one of them
  and the split is the finding.

## We do not recommend these

- Greedy matching presented as maximum: it is a 1/2 approximation,
  and the bound is tight — measured minimum ratio exactly 0.5000.
- Bipartite algorithms on general graphs: odd cycles break
  alternating-path arguments silently; the blossom door exists
  because of them.
- Counting perfect matchings by enumeration beyond small n: the
  count is #P-complete in general, so enumeration is a scope
  statement, not a method.
- A pooled online ratio: averaging adversarial and random arrivals
  hides where the guarantee actually operates.
- Dropping forbidden edges from an assignment instead of marking
  them: infeasibility is an answer, and the duals certify the rest.
