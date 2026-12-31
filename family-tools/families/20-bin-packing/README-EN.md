# Bin Packing family — closure map and one working tool

**Ali Sheikh — co-authored Humanity**

One tool (`bin_packing.py`, standard library only) closes the
bin-packing family: every answer carries its certificate — a packing
above (UB) and a proven lower bound below (LB), δ_cert = (UB − LB)/LB
— the certificate door opens first, and exact search (configuration
DP, subset DP, bin completion) is spent only where the two sides do
not meet.

Inside it also: the lower-bound ladder including the optimised
dual-feasible weighting (configuration LP), the decision form, online
doors (Next/First/Best Fit, Harmonic), variable-sized bins at minimum
cost, cardinality constraint, conflicts, interval bin packing,
divisible sizes, splittable items, bin covering, and the rejection
form.

Start with `CLOSURE-MAP-EN.md` for the map and `REPORT-AR.md` for the
numbers; run `python3 verify.py` to reproduce every number. The
declaration in `DECLARATION-EN.md` was frozen before any run.

Reservation, once: exactness in the NP-hard core is bought with search
budget, and a censored answer still returns its certified packing and
δ_cert rather than approximating silently. Try it on your own items
and return with what you find.

My deficiency is that I cannot try this for you, so try it yourself.
