# Try these / we do not recommend these

## Try these

- Route by structure before searching: primality, perfect power,
  trial division, Fermat for close factors, Pollard p−1 for smooth
  p−1, and only then Pollard rho as the general engine.
- Certify every answer: multiply p^e back to |n| and test every p
  for primality. A factorization without its certificate is a claim,
  not a result.
- Declare the budget before the run and report the censored
  remainder with δ = log(remainder) / log(|n|) beside the result, at
  equal size, whenever the budget ends first.
- Define smoothness by prime factors, and make the p−1 exponent a
  multiple of every bound-smooth p−1 (largest power of each prime
  q ≤ bound that stays ≤ n).
- Test primality with a deterministic base set below 2^64 and
  Baillie–PSW above it; feed Carmichael numbers and strong
  pseudoprimes through the same door as controls.
- Measure the general engine against the smaller factor, not
  against n: rho's cost follows √p.

## We do not recommend these

- The weaker powersmooth p−1 variant (prime powers capped at the
  bound): in the first witness run it captured only 69.5% of the
  smooth cell, because a smooth p−1 can carry a prime power larger
  than the bound. Checking the gcd only every 256 primes did
  barely better (83.5%): both factors get captured at once and
  gcd = n tells you nothing. Check inside the prime-power steps.
  Both are recorded here as methods to avoid, not as problems.
- Trial division as the general engine: it closes only the
  small-factor cell and stalls everywhere else.
- Fermat search on unbalanced or random balanced inputs: its steps
  grow with (q−p)² / (8√n) and it burns the budget where rho would
  have finished.
- A single Miller–Rabin base as a primality verdict: strong
  pseudoprimes to base 2 (2047, 3277, …) pass it and are composite.
- Reporting a partial factorization as complete, or hiding the
  remainder: the censored share is part of the answer.
- Judging the tool on balanced semiprimes alone: that is one cell
  of the map, and the structure doors are where most inputs live.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
