# Reservations — last, symmetric

These reservations are the experiment's memory, kept last. They do not
negate the solution in its declared scope, and the solution does not
negate them. Try it first; if part of it is wrong, keep the part that
works and name the flawed line.

- Correctness cells are small (n ≤ 14) because the references are
  brute force; the large cells are timed and certificate-audited, not
  reference-checked node by node. The certificate is what carries
  exactness to scale, and it was itself control-tested (corrupted
  label caught 200/200).
- Timing lines (P5, P6, large sparse) are machine- and load-relative
  medians — the rerun in fact reversed P6 (0.283s vs 0.231s);
  settled-node ratios (P3, P4) are not. P3 held by 0.0003 of its line
  (0.6997 against 0.70) — on a different grid geometry it can lose,
  and that would be a result, not a defect.
- The router's Dial door is chosen for integer weights up to 10; the
  threshold is a heuristic of this tool, not a law. Instances near it
  may run faster through the heap.
- Bicriteria Pareto, constrained, and longest-simple cells are exact
  inside declared caps (label cap, budget, n ≤ 22). Beyond the caps
  the tool reports censoring or refuses; it does not approximate.
  Whether a declared-stretch approximation belongs beside them is an
  open fork, named in the map.
- A* exactness rests on the caller's admissible-heuristic contract;
  the tool checks non-negativity but cannot check admissibility
  cheaply. The certificate audit can check any single answer after
  the fact.
- Undirected replacement removes both directions of the path edge;
  directed replacement removes the directed instance. Parallel edges
  are handled by minimum weight in path costs; counting counts node
  sequences, not edge multiplicities.

The equation is neither claimed 100% right here nor 100% wrong:
declare the scope, try it, compare, and return with what you find.
