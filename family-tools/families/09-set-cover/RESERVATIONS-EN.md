# Reservations, last — Set Cover family

Written after the result, kept as the experiment's memory. The
solution stands in its declared scope; these are its edges, named
so the next step is a step and not a surprise.

- **Exactness is paid in search where the map says so.** The general
  cells are NP-hard; the engine is exact and its bounds are valid,
  but a hard instance at larger scale can still take long. The
  certificate (packing / dual lower bound beside the greedy cover)
  is the honest fallback: it states the gap instead of hiding it.
- **Edge cover (set size ≤ 2) is solved by the exact engine**, not
  by the polynomial matching route the map names. Correct, but not
  the island's own algorithm; implementing weighted edge cover by
  matching is a named next step.
- **Counting stops where the declaration says**: inclusion–exclusion
  to n ≤ 20, enumeration to m ≤ 24. Beyond that, exact counting is
  #P-hard and approximate counting (sampling with a stated error)
  is a named next step, not silently substituted.
- **Frequency-f approximation** is represented by the certificate
  gap, not by an LP-rounding implementation; the f-approximation
  itself is named in the map and not implemented.
- **Costs are non-negative.** Negative costs change the problem
  (take everything beneficial first) and are rejected, not handled.
- **Verification reach**: brute force to m ≤ 16 (the denominator π);
  beyond it, island timings, the general engine on random n=40
  instances with certificate gaps, and engine-vs-subset-DP agreement
  where both reach. Structured hard instances (set-cover benchmarks
  from the literature) were not run; that is a named next step.
- Symmetric close: the equation is neither 100% wrong nor claimed
  100% right in these reservations. Try it first. If a line here is
  flawed, keep the partial error with your comment naming the line,
  and return it — that is how the archive grows.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
