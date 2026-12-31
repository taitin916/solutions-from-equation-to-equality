# Reservations, last

Kept after the result. The equation is
neither wholly wrong nor claimed wholly right here; try first, and
keep any partial error beside the line that carries it.

- The frontier is real: a balanced semiprime whose smaller factor
  is far beyond the rho budget returns censored, with δ naming the
  remainder's share. The witness exhibits this at 128 bits under a
  200000-iteration budget; RSA-size inputs need ECM, QS, or GNFS,
  which are named next steps, not part of this tool.
- Primality above 2^64 is Baillie–PSW: no counterexample is known,
  and the tool says which test certified each prime, but it is not
  a primality proof object. Pratt or ECPP certificates are the
  named step where a proof is required.
- Door capture rates are measured on generated cells with declared
  seeds, not on a census of all integers. A different generator
  (adversarial primes with smooth p+1, for instance) would move the
  rates; the map's cells and the certificate would not move.
- Prediction P2 lost twice before it held: the powersmooth p−1
  variant captured 69.5% of the smooth cell against a declared 90%
  line, then true smoothness with sparse gcd checkpoints captured
  83.5% (both factors captured at once, gcd = n). The door was
  repaired each time and the run repeated under the same frozen
  declaration; both losing summaries are kept in the package
  (`first-run-summary.json`, `second-run-summary.json`) so the
  losses stay visible.
- Operation counts are the tool's own declared units (trial prime,
  Fermat step, p−1 stage, rho iteration). They compare doors inside
  this tool; they are not wall-clock claims about other
  implementations.
- Downstream answers (divisor count, totient, Möbius) refuse to
  answer from a censored factorization rather than estimating.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
