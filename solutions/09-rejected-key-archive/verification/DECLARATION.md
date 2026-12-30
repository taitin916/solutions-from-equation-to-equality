# Ship, Key, Archive — Session

## 1. Declaration

Reservation, first line, both directions: this witness is synthetic. It can
show that a rejected-key archive recognises a maker's remaining keys when
the maker's habit leaves stable marks; it cannot show that any real
attacker's keys carry such marks. If the marks are absent or renewed, the
recognition must fall — that fall is part of the result, not a failure of
the witness.

- γ — goal: measure whether an archive of rejected keys recognises the
  same maker's remaining keys from fingerprint marks alone, after the
  envelope is broken open and discarded.
- μ — inclination: toward recognition before re-examination; a rejected
  key is recorded once and its family is known from the archive.
- A — archive: 200 rejected keys of attacker A. Recorded per key: its
  24 binary fingerprint marks and the verdict. No secret is recorded.
- δmax — permitted deficiency: 0.05 on the headline recognition task
  (A-remaining + B + C + legit, 1000 each, 4000 total), fixed before
  the run. δ = errors / 4000, reported beside censored_fraction.
- π — context: synthetic keys. Envelope: 8 outer fields uniform 0..15,
  identical distribution for every family, always formally valid.
  Fingerprint: 24 binary marks; a maker template sets each mark's
  probability to 0.8 or 0.2. Legit keys have no habit (0.5 each).
  Seed 20261230. One factor moves per arm; the rest stay fixed.
- κ — confirmation: the script `run.py`, rerun in a temp copy; results
  must match byte for byte.
- V — verification: recognition score is the log-likelihood ratio of the
  archive's per-mark rates (Laplace-smoothed) against uniform 0.5;
  threshold 0, fixed here, before the run. No threshold tuning after.
- Control: (1) shuffled archive rates must lose attacker A;
  (2) envelope-only archive must not separate A. Both controls can fail
  the claim.
- Calibration (before freezing, excluded from the result): separate
  family D, separate seeds — recognition 471/500 = 0.9420, false
  recognition of another family 2/500 = 0.0040. The region is
  measurable and not trivially perfect, so the main numbers are read
  as a witness of the mechanism, marked [open] below where the exact
  value is not known in advance.

Predictions, written before the main run:

- P1 [open]: attacker A's remaining keys recognised at rate ≥ 0.90.
- P2 [open]: false recognition ≤ 0.05 for each of B, C, and legit.
- P3 [open]: envelope renewal changes A's recognition by ≤ 0.02
  (the envelope carries nothing; the marks carry the maker).
- P4 [open]: pattern renewal drops recognition to ≤ 0.10
  (a new making-pattern is a new maker to the archive).
- P5 [open]: shuffled-archive control recognises A at ≤ 0.10, and
  envelope-only control recognises A between 0.30 and 0.70.
- P6 [open]: recognition rises with archive size 10 → 50 → 200
  rejected keys kept (each step ≥ the previous, within 0.01).
- P7 [known]: ship arm — a floating-only archive rejects the valid
  submarine; a recognition archive accepts both valid kinds and
  rejects both defective kinds. Deterministic illustration of scope,
  not evidence.

Losing conditions: P1 below 0.90 loses the headline claim at this habit
strength; any P2 above 0.05 loses the separation claim; P3 above 0.02
means the envelope was carrying the signal; P4 above 0.10 means the
archive recognises something other than the making-pattern. Censored:
none by construction; censored_fraction = 0.0000 beside δ.

---

## 2. Result

From `summary.json` only. A remaining 948/1000 (0.948); B 1/1000;
C 19/1000; legit 56/1000 (0.056); envelope renewed 942/1000;
pattern renewed 189/1000 (0.189); shuffled control 142/1000;
envelope-only control 371/1000; archive size 10/50/200 →
905/938/953 per 1000. Headline 128/4000 errors, δ = 0.0320 beside
censored_fraction = 0.0000. Ship arm as declared [known].
Held: P1, P3, P6, P7, envelope half of P5. Lost: P2 legit clause,
P4, shuffled clause of P5. Rerun in temp copy byte-identical.

## 3. Reservations

Last, in `RESERVATIONS-EN.md` / `RESERVATIONS-AR.md`.
