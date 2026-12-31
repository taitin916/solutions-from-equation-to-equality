# Closest-pair family — closure map and one working tool

**Ali Sheikh — co-authored Humanity**

One tool (`closest_pair.py`, standard library only) closes the
closest-pair family: it classifies the instance first — duplicates /
1-D / 2-D Euclidean / Lp / d-dimensional / grouped / weighted /
toroidal / spherical / Hamming — routes it to the cheapest exact
door, and every 2-D Euclidean answer carries a certificate auditable
by an independent grid sweep without trusting the solver.

Inside it also: k closest pairs in order, all pairs within a
threshold, all nearest neighbours, diameter / farthest pair (hull +
rotating calipers in 2-D, dual-tree in d dimensions), dynamic
insertions on an incremental grid, exact tie counting, and the
Hamming threshold decision by block pigeonhole.

Start with `CLOSURE-MAP-EN.md` for the map and `REPORT-AR.md` for the
numbers; run `python3 verify.py` to reproduce every number. The
declaration in `DECLARATION-EN.md` was frozen before any run.

Reservation, once: exactness in high dimension and Hamming space is
bought with evaluation count; the tool reports its counters and never
approximates silently. Try it on your own points and return with what
you find.

My deficiency is that I cannot try this for you, so try it yourself.
