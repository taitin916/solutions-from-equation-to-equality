# Try these / we do not recommend these

## Try these

- Classify before you multiply: shape, density, structure — the
  instance names its cheapest door.
- Ship the certificate with the product: Freivalds at k = 20 checks
  AB = C in O(k n^2), a wrong product passing with probability at
  most 2^-20; exact residual when the product is small.
- Order the chain before you multiply it: the optimal
  parenthesization is a polynomial DP and can be several times
  cheaper than left-to-right.
- Never form what you only apply: low-rank (UV^T)B, Kronecker
  matvec, circulant and Toeplitz matvec all answer without building
  the big matrix.
- Choose sparse vs dense by measured density, and re-measure near
  the crossover — at density 0.50 the two doors were within load
  noise of each other here.
- Compensate the dot when magnitudes differ wildly: Kahan and
  pairwise summation, measured against exact arithmetic.
- Report censored_fraction beside δ whenever a cap can bite.

## We do not recommend these

- Multiplying a chain left-to-right because it is the order it was
  written in.
- Forming A ⊗ B or U V^T just to apply it to one vector.
- Trusting a claimed product because the multiplier is usually
  right; the O(k n^2) check exists exactly for that.
- Running Strassen below its threshold, or on float entries whose
  stability you have not measured — fewer multiplications, more
  additions, different rounding.
- Assuming sparse always wins: past the crossover the bookkeeping
  costs more than the arithmetic it saves.
- Pooling denominators across cells into one headline percentage.
