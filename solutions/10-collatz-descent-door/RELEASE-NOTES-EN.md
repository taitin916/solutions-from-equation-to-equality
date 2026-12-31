# Release notes — Collatz: The Descent Door, version 11.0

Author: Ali Sheikh — co-authored Humanity. 31 December 2026.

## Headline results

- Every *n* ≤ 2,000,000,000,000 reaches 1 by certified descent below itself, then induction. The top segments were verified by a two-stage residue sieve (97.404% of odd starts certified by class) plus 24,013,280,949 individual simulations.
- No nontrivial cycle with *m* ≤ 10,781,273 odd steps (measured floor + harmonic window + cycle equation). First surviving candidate *m* = 10,781,274, harmonic price tag *H* ≈ 2.944×10¹⁴.
- The divergent certificate is priced exactly: density price 0.0549795 nats per odd step, Hausdorff dimension at most 0.9499555, fractional-moment contraction 0.9465046 per step.
- Most divergent-like individual orbit in the measured range: *n* = 898,696,369,947 avoids descent for 347 odd steps at mean valuation 1.587896, then descends and reaches 1. Cycle candidates *m* ≤ 50,000,000 thinned from 486 to 247 at the new floor.

## Reservation

One reservation, stated in the paper and in the reservations files last: no unconditional classical proof and no counterexample are claimed. The solution is complete in its declared scope, with both obstruction certificates named, priced, and attacked; closing them for all sizes is the named gate. Try it, discuss it, and return with what you find.

## Verify

`python3 verification/audit.py` — rechecks density, cycle thinning, Stern–Brocot gates, pricing constants, and the record holder, and verifies every SHA-256 in `MANIFEST.txt`.
