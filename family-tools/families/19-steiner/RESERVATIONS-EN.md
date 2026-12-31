# Reservations — last, symmetric

These reservations are the experiment's memory, kept last. They do not
negate the solution in its declared scope, and the solution does not
negate them. Try it first; if part of it is wrong, keep the part that
works and name the flawed line.

- Correctness cells are small (n ≤ 11, m ≤ 16) because the
  references are brute force; the large cells are timed and
  certificate-audited, not reference-checked node by node. The
  certificate is what carries exactness to scale, and it was
  itself control-tested (corrupted tree caught 200/200).
- The approximation is near-optimal where it was measured
  (median cost ratio 1.0019, max 1.0425 on the geometric gap
  cell) but its certificate is weak: median δ_cert 0.3637,
  median dual gap 0.3594. P3 and P4 lost their declared lines
  (0.25 and 0.15). The moat dual is a proved bound, not a strong
  one; a bidirected-cut LP bound is the named next step, and
  until it exists δ_cert overstates the true gap by roughly
  thirty points on this ground.
- Euclidean insertion improved MST by a median 1.52% at k=30
  (P5 lost its 3% and δ_cert 0.10 lines; median δ_cert 0.1206
  against the Steiner-ratio bound). Candidate triples come from
  nearest neighbours only; full-component enumeration and
  topology local search are named next steps.
- Exact scaling timed a median 7.39s at n=120, k=10 on a
  load-throttled machine (P6 lost its 5s line in the main run
  and held in the rerun at 2.232s; user time for the whole
  verification was about a sixth of wall time). The rerun in a
  temporary copy matched results.csv byte for byte and the gap
  and Euclidean numbers exactly. Timing lines are
  machine-relative; the budget arithmetic 3^k · n is not.
- First run findings, kept as methods to avoid: undirected node
  splitting leaks the node weight (31/220 mismatches) — directed
  splitting into the arborescence door is the fix. Three
  reference bugs were caught the same way: the Fermat closed
  form underestimates at angles ≥ 120° and must not be min-ed
  against the vertex cost; the group brute force mishandled the
  empty tree; the polynomial-door generator could hand the
  router a k=2 instance while expecting the tree door. Two
  generators were strengthened after weak first cells (directed
  reachability 132/220 infeasible-agree, survivable 135/220,
  geometric graph disconnecting the gap cell). The final numbers
  are from one clean rerun after these fixes; the declaration
  was amended once before the first run for budget arithmetic,
  recorded inside it.
- Enumeration-door cells (counting, k-best, bounded-degree,
  survivable) are exact at m ≤ 24 and censored beyond, by
  declaration. Bounded degree bounds Steiner nodes only.
  Prize-collecting and quota are rooted; unrooted variants and
  degree-constrained DP beyond enumeration are open forks.
- Seed bases for the group cell and the gap cell coincide
  (76000000) under the declared seed scheme; the generators
  differ, so no instance is shared, but the overlap is recorded.

The equation is neither claimed 100% right here nor 100% wrong:
declare the scope, try it, compare, and return with what you find.
