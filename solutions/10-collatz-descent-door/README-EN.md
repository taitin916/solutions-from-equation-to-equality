# Collatz: The Descent Door — cycle-certificate attack package guide

Version 11.0, solution mode, rivers deepened: 6,078 components, deepest rivers fixed by depth 25, no merges after.

## What is inside

- `PAPER-EN.md` / `PAPER-AR.md` — the paper, now with §5 attacking the cycle certificate: measured floor extended to 10,000,000,000, harmonic localisation with price tags, low-band lemma, and the literature floor labelled as external input. One reservation, stated once.
- `PAPER-EN.html` / `PAPER-AR.html`, `PAPER-EN.pdf` / `PAPER-AR.pdf` — readable renderings.
- `TRY-AND-AVOID-EN.md` / `TRY-AND-AVOID-AR.md`, `RESERVATIONS-EN.md` / `RESERVATIONS-AR.md` (last), `RELEASE-NOTES-EN.md` / `RELEASE-NOTES-AR.md`, `PUBLISHING.md`.
- `verification/cycle_attack.c` — descent to 10,000,000,000 and the cycle scan (survivors to *m* = 2,000,000).
- `verification/cycle_kill.c` — parallel descent segment (10¹⁰, 10¹¹] with 128-bit fallback; kills the cheapest candidates.
- `verification/divergent_attack.c` — odd-steps-to-descend tail to 10⁹ and *S*₁₀₀ valuation distribution.
- `verification/cycle_jump.c` — two-stage residue sieve for the segment (1.5×10¹¹, 8.5×10¹¹].
- `verification/rivers_deep.c` — deepest starts (≥200 odd steps, ≤10¹⁰) and river identity by depth.
- `verification/rivers.c` — long starts and their river identities at depth 50/100/150.
- `verification/archive_entry.py` — sampled archive-entry steps above 2×10¹².
- `verification/record_hunt.c` — longest avoidance of descent in a segment, via the same sieve.
- `verification/heavy_witness.c` — version 2 heavy witness (stopping times to 100,000,000, direct cycle enumeration *m* = 13–15).
- `verification/solution_witness.py` — exact density table, cycle enumeration *m* ≤ 12, deliberate errors.
- `verification/results.json` — combined output, including the 101 surviving candidates with price tags.
- `verification/audit.py` — rechecks density, cycle scan and Stern–Brocot denominators at 60-digit precision, verifies manifest.
- `MANIFEST.txt` — SHA-256 of every file except itself.

## Headline numbers (cycle attack)

- Every *n* ≤ 2,000,000,000,000 reaches 1 by certified descent (sieve + 24,013,280,949 individual simulations in the top segments).
- No nontrivial cycle with *m* ≤ 10,781,273 odd steps (gate moved 56× from 190,536).
- First surviving candidate *m* = 190,537, *S* = 301,994, *δ* = 9.3065×10⁻⁸, harmonic price tag *H* ≈ 9.846×10¹¹.
- Candidate field thinned 101 → 84 → 13 → 10 → 0 at *m* ≤ 10,000,000; first candidate *m* = 10,781,274, price *H* ≈ 2.944×10¹⁴.
- Divergent certificate priced: 0.0549795 nats/step, dimension ≤ 0.9499555, moment contraction 0.9465046/step. Individual orbit: record holder *n* = 898,696,369,947 avoids descent 347 odd steps at mean valuation 1.587896, then descends. Cycle field *m* ≤ 50,000,000 thinned 486 → 247.
- Harmonic lemma: *H* ≥ 6·xmin/5 always. Literature floor 2⁷¹ (Barina 2025) + Hercher refinement ⇒ *m* ≥ 137,528,045,312 — external input, labelled.

## Run the witnesses

`gcc -O3 -march=native -o cycle_attack verification/cycle_attack.c -lm && ./cycle_attack`

Then `python3 verification/audit.py`.
