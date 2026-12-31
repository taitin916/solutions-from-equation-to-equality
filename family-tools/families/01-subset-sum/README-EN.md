# Subset sum — one working tool

**Ali Sheikh — co-authored Humanity**

Tool: `ceilings.py`, `family_tool.py` (Python 3, standard library only)

Measured rows checked against brute force or an independent reference: 1,380 + 1,020, zero mismatches. Rerun of the original package reproduced its results file byte for byte (subset-sum family part is seed-dependent).

Cheap check first: Fourier integral ceiling 2^n*I(w), computed without listing subsets.

What it closed: 0 breaks / 1,380; median ratio 1.022 at centre.

Where the expensive door stops: Door moves with n and total weight.

Recorded loss / next step: Moment ceiling was closest (1.021) but broke 167 times: a bound is not an estimate. Next: target-aware ceiling.

Run: `python3 experiment.py` regenerates the witness results;
`family_tool.py` is the tool. `REPORT-AR.md` is the full report,
`DECLARATION-EN.md` the declaration written before the run,
`RESERVATIONS-AR.md` and `TRY-AND-AVOID-AR.md` close the package.
