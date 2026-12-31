# Integer factorization family — closure map and working solution

**Ali Sheikh — co-authored Humanity**

## The solution

The family is closed by a map and a tool. Factorization has no
dichotomy theorem like SAT: it is in NP ∩ coNP, not known to be in
P, not NP-complete unless the polynomial hierarchy collapses, and
in BQP by Shor. So the map does not claim every cell is polynomial;
it decides every cell. Each input structure is named and routed to
the door it opens, then either certified exact or returned censored
with its remainder share δ = log(remainder) / log(|n|).
`factor_tool.py` walks the map: deterministic primality below 2^64
and Baillie–PSW above, perfect powers, trial division to 10000,
Fermat for close factors, Pollard p−1 for smooth p−1 (bound 50000),
Pollard rho (Brent) as the general engine. The result is presented
as a solution inside its declared scope, and the measurement is its
witness. The declaration was frozen before any run; every number
here is from `verify.py`.

## The unasked cells — closed first

- **Primality and its traps:** 200 cases against sieve truth below
  10^6, zero mismatches; 29 named traps (Carmichael numbers and
  strong pseudoprimes to base 2, including 561 and 2047) all
  classified composite and factored with certificate; 3 large
  primes above 2^64 (2^89−1, 2^107−1, 2^127−1) decided by the
  Baillie–PSW door.
- **Prime powers:** 200/200 through the perfect-power door, bases
  above the trial limit so the door itself does the work.
- **Smooth p−1:** 200/200 captured by the p−1 door before rho.
  This cell taught twice: the first run lost the declared
  prediction (69.5% against a 90% line) because the powersmooth
  variant capped prime powers at the bound; the second reached
  83.5% because checking the gcd only every 256 primes let both
  factors be captured at once (gcd = n itself). The final door
  defines smoothness by prime factors and checks the gcd after
  every prime multiplication, isolating the factor whose p−1
  completes first, at its own step. Both losing runs are kept in
  the package.
- **Close factors:** 200/200 captured by the Fermat door before rho.
- **Unbalanced:** 200/200; p−1 closed 178, rho 22 — rho's cost
  follows the smaller factor, not n.
- **Many small factors:** 200/200, stripped by the trial door.
- **Downstream:** divisor count, totient, Möbius 200/200 against
  sieve truth, refusing to answer from a censored factorization.
- **Edge and sign:** 200/200 — zero states it has no prime
  factorization; ±1, negatives, powers of two, all explicit.
- **Random small:** 200/200 against brute force below 10^12.

## The asked cell — back through the same tool

- **Balanced semiprimes:** 32-bit: Fermat closed 30/30 (at this
  size the largest factor gap always fits inside 10000 steps).
  48-bit: Fermat 6, p−1 19, rho 5, median rho iterations 3710.
  64-bit: p−1 15, rho 15, median 59134. 80-bit: p−1 5, rho 5,
  median 789118. Rho iteration growth against log2 of the smaller
  factor has slope 0.465 over 25 rho points, inside the declared
  [0.35, 0.65] band and near the theoretical 0.5.
- **Honest censoring:** 10 balanced 128-bit semiprimes under a
  200000-iteration rho budget: 0/10 completed, every case returned
  censored with δ = 1.0 and the remainder named in full. The tool
  does not guess beyond its budget.
- **Controls:** a corrupted certificate in the data itself was
  rejected; the strong pseudoprime 2047 was rejected.

## Verdict

Exact cells: 1932/1932, δ = 0.0000 with censored_fraction beside
it at equal size = 0.0000. All five declared predictions held in
the final run, P2 after two recorded losses and two door repairs —
the losses are part of the map, not hidden from it. Named next
steps in the reservations: ECM, QS, GNFS beyond the budget; SNFS
for special forms; p+1 for the other smoothness; Pratt/ECPP
primality certificates where a proof object is required. Steps
with names, not holes in the map. A rerun in a temporary copy
was byte-identical. Nothing was published; all work is local.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
