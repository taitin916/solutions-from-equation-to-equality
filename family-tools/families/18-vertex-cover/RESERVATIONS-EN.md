# Vertex Cover family — reservations, last

Kept as the work's memory, after the result. The solution is
presented correct and complete in its declared scope; these
reservations neither negate it nor claim more than the measurement
carries. Try it first; where a line is flawed, keep the partial
error with a comment naming the flawed line, and return.

- Exact edge cover beyond bipartite instances and n ≤ 24 uses a
  maximal matching and says so (`exact: false`); the general exact
  route needs a blossom maximum-matching implementation. Named
  next step, not a hidden gap.
- Counting is memoised branching: exact, and exponential in the
  worst case. Counting at large n wants inclusion–exclusion
  (O(1.44^n) style) or transfer-matrix routes on bounded
  treewidth.
- The treewidth route's ordering is a min-fill heuristic, so the
  reported width is an upper bound on treewidth, not a proof of
  it; the DP is exact for the decomposition it is given either way.
- The general engine is branch and bound with dual-packing bounds.
  Hard structured instances from the literature (large cubic,
  planted with small integrality gap, DIMACS-style covers) are the
  next witness set; random sparse graphs are the witness here.
- Degree-greedy is measured, not guaranteed. Its worst observed
  ratio is reported as a measurement, never as a bound.
- Connected and total cover search is exact superset branching,
  sized for the verified range; large instances want the
  branch-and-cut or reduction routes from the literature.
- The 2-approximation threshold is stated under the Unique Games
  Conjecture, as the literature states it; the tool's certificates
  do not depend on that conjecture.

Next steps, by name: blossom matching for general edge cover;
inclusion–exclusion counting; a hard-instance witness set;
transfer-matrix counting on bounded treewidth.
