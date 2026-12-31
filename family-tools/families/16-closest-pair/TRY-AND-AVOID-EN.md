# Try these / we do not recommend these — closest-pair family

## Try these

- Classify before solving: duplicates, dimension, metric, groups and
  weights each announce a cheaper exact door than the general one.
- Compare squared distances in Euclidean doors; integer inputs then
  stay in exact integer arithmetic and ties are decidable.
- Carry the certificate with the answer: claimed pair + squared
  distance, audited by an independent grid sweep that returns a
  beating witness when the claim is false.
- Reuse one dual kd-tree engine for d-dimensional, Lp, grouped,
  weighted, k-closest, threshold and farthest cells: node pairs
  partition the pair space exactly once, so every cell inherits the
  same pruning proof.
- For a periodic box, replicate 3x3 and forbid same-original pairs —
  the bichromatic door you already have.
- For great-circle distance, solve chord distance on the unit sphere;
  monotonicity does the rest.
- For a Hamming threshold decision, split codes into r+1 blocks; a
  pair within r must share a whole block.
- Measure the dimension curse with an evaluation counter instead of
  asserting it; the counter tells you when to change doors.

## We do not recommend these

- Brute force past a few hundred points in the plane: the crossover
  measured in this package is far below that.
- Comparing a threshold in squared space against r*r computed in
  floating point: a pair exactly on the threshold can fall outside
  by one rounding step (this package's first run lost exactly there;
  compare in distance space, prune with an epsilon).
- Returning a bare None from a decision door at r < 0 while every
  other path returns a record: callers break on the exceptional
  shape (also lost in the first run, also recorded).
- Trusting a solver's own distance without an audit: a non-closest
  pair claimed as closest is indistinguishable until a witness
  search runs.
- Deleting from an incremental grid structure by local patching and
  calling it dynamic: deletion here is a declared rebuild, priced
  honestly.
- Approximating in high dimension without declaring the stretch:
  exactness there is expensive, and the honest move is a counter and
  a named next step.
