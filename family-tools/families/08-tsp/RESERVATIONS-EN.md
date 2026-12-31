# Reservations, last

Kept as the experiment's memory, after the result. The equation is
neither claimed 100% right here nor read as 100% wrong: try first, and
where a line fails, keep the partial result with the flawed line named.

- The witness covers six generated families at n ∈ {12, 16, 24, 40},
  6 instances per cell. Real road networks, TSPLIB-style instances,
  time windows, multiple vehicles, and precedence constraints are
  outside the declared scope; the tool accepts their distance matrices
  where they reduce to one, but the map does not measure them.
- At n ≥ 24 the exact reference is censored wherever the tool itself
  does not prove optimality, so true δ at those sizes is measured only
  on the proved subset. The censored_fraction stands beside every
  achievement number for exactly this reason.
- The branch-and-bound door is a plain path-extension search with an
  MST spanning bound and a 5,000-node budget — a measuring instrument
  for where exactness closes, not a competitor to branch-and-cut
  solvers. Its closure is this door's closure, declared as such.
- The asymmetric certificate rests on the assignment relaxation alone;
  no subtour-elimination strengthening is implemented. Where that
  bound is weak, δ_cert overstates the tour's true deficiency, and the
  map records the certificate's closure, not necessarily the tour's.
- Operation counts are declared per door and are not wall-clock;
  the Held-Karp door's predicted state count, not its measured time,
  decides whether it opens.
- Generated families are witnesses, not the territory: clustered and
  grid instances at other scales, and metric instances from real
  graphs, may move the closure lines. The lines are reported with
  their denominators so a reader can move them honestly.

My deficiency is that I cannot try this for you, so try it yourself.
