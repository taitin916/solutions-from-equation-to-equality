# Graph colouring family — try these ways / we do not recommend these ways

**Ali Sheikh — co-authored Humanity**

## Try these ways

- Classify before you search: bipartite? chordal? 2-list? bipartite
  edge colouring? Each island has a polynomial route in
  `graph_coloring.py`, and the router `solve_family` takes it first.
- Bound before you branch: ω from below, degeneracy/DSATUR colouring
  from above. When they meet, χ is decided with no search at all.
- Break symmetry with a clique: precolour a maximum clique with
  distinct colours before any k-colourability decision.
- Ask for the certificate, not just the answer: odd cycle for
  non-bipartite, both LP certificates for χ_f, δ_cert beside the
  censored flag when a budget runs out.
- Run `python3 verify.py` and watch every cell checked against
  independent brute force; then run the tool on your own graph.

## We do not recommend these ways

- Routing 3-colouring through a generic SAT encoding when the native
  DSATUR engine decides it directly with clique symmetry breaking.
- Reporting a heuristic colouring as χ: it is an upper bound, and
  without the certified lower bound beside it the gap is invisible.
- Predicting random-graph χ by n/α₁ from the first moment alone: in
  this measurement that line underpredicted at sparse p
  (median ratio 1.93 at p = 0.1, 1.79 at p = 0.3) and lost its
  declared band. The failed line is recorded so it is not retried
  unchanged.
- Treating a search timeout as a verdict: it is a censored case with
  certified bounds, never a silent approximation.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
