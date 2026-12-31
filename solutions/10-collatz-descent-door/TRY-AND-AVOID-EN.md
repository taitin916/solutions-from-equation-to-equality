# Try and avoid — Collatz descent door

## Try these routes

- **Read valuations, not steps.** Track *a*₁, *a*₂, … and the running average *S*/*m* against log₂3 ≈ 1.585. Descent is certified the moment the average clears the threshold above the explicit bound *C*(*a*)/(2^*S* − 3^*m*).
- **Declare the block length first.** Choose *m*, read the permitted uncertified density from the exact table (0.000521 at *m* = 100), then run. δmax fixed before measurement is what makes the result a measurement.
- **Archive accepted paths.** A number entering a known path finishes at once. The archive is the difference between checking ten million cases in seconds and re-walking every trajectory.
- **Search hard-first.** Inclination matters: odd, descending, large stopping time first finds the cases that price the door. Ascending order spends its budget on cases the archive already knows.
- **Attack the certificates.** Exclude the cycle equation (2^*S* − 3^*m*)·*x*₀ = *C*(*a*) for all *m* (Diophantine approximation of log₂3), or exclude the permanent valuation deficiency of 2 − log₂3 per odd step, or exhibit either. Each is a named door with coordinates.
- **Plant deliberate errors.** A wrong σ(27), a substituted rule, a corrupted archive entry: if your confirmation cannot catch planted errors, it cannot catch real ones.

## We do not recommend these routes

- **Raw step counting without valuations.** Steps mix tripling and halving into one number and hide the coefficient 3^*m*/2^*S* that decides descent.
- **Sampling where exact density exists.** The valuation distribution is exact rational arithmetic, P(*S* = *s*) = C(*s*−1, *m*−1)/2^*s*. A Monte Carlo estimate of a known exact value is deficiency added, not removed.
- **Bigger range as a substitute for the equation.** Verifying more cases moves the finite bound; it does not touch the two obstruction certificates. Range is a witness, not the solution.
- **Hunting cycles by trajectory.** A cycle is an equation in valuation vectors. Enumerate vectors against (2^*S* − 3^*m*)·*x*₀ = *C*(*a*); do not wait for a trajectory to repeat.
- **Reporting one side of the pair.** Certified density without uncertified density, range without cycle bound: each hides the deficiency the equation declared. Report the pair at the same size.
- **Treating a rising orbit as a counterexample.** Rising is normal for *n* ≡ 3 (mod 4). A counterexample must sustain average valuation at most log₂3 forever, or close the cycle equation exactly. Anything less is a hard case, not a refutation.
