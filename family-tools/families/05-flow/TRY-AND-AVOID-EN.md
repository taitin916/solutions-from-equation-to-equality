# Try these / we do not recommend these

## Try these

- **Ask for the certificate, not just the value.** A max flow with
  its min cut, a matching with its König cover, a min-cost flow
  with its potentials: optimality you can check in linear time,
  without trusting the solver.
- **Route by cell before solving.** Circulation, disjoint paths,
  all-pairs cuts, multi-source networks all reduce to one max-flow
  door; naming the cell first is most of the work.
- **Use Gomory-Hu for all-pairs questions.** n−1 flows answer every
  pair's min cut; do not run n(n−1)/2 flows.
- **Measure δ on your own instances.** (cut − value) / max(1, cut)
  is 0 for every single-commodity answer here; if your solver
  returns δ > 0, it has not finished, whatever it claims.
- **Check sensitivity before buying capacity.** Only saturated
  edges crossing every min cut raise the value; the tool classifies
  them exactly.

## We do not recommend these

- **Approximating a hard-shore cell silently.** Integral
  multi-commodity, unsplittable flow, multiway cut: name the shore
  and its theorem, then choose a relaxation knowingly.
- **Trusting a flow value with no cut.** A number without its
  certificate is a claim, not a solution.
- **Greedy path-by-path augmentation without residual edges.**
  Without the ability to undo, early choices strand later flow;
  the residual graph is the memory that makes the door exact.
- **Treating vertex and edge disjointness as the same cell.**
  They differ exactly where a vertex is the bottleneck; split
  vertices when vertices are the resource.
