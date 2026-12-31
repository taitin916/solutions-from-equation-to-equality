# Graph colouring family — closure map

**Ali Sheikh — co-authored Humanity**

The family is closed by theorems and a tool. Every cell below is
either a polynomial island the tool recognises and routes to, a
theorem that decides the cell's status, or a cell the exact DSATUR
engine solves inside its declared scope. The unasked cells were
built first; the asked cell (3-colouring, once routed through SAT)
re-enters through the same tool as cell 6 at k = 3.

| # | Cell | Status | Route in the tool |
|---:|---|---|---|
| 1 | 2-colouring / bipartite | polynomial | BFS; odd-cycle certificate when not |
| 2 | chordal graphs | polynomial | MCS perfect elimination ordering, greedy optimal (χ = ω) |
| 3 | degeneracy / greedy / DSATUR bounds | polynomial bounds | (d+1)-colouring; heuristic upper beside certified lower |
| 4 | maximum clique ω | NP-hard | exact Tomita branch and bound (lower-bound engine) |
| 5 | chromatic number χ | NP-hard | exact: ω lower, heuristic upper, k-decisions descending, clique symmetry broken |
| 6 | k-colourability, precolouring | NP-complete (k ≥ 3) | exact list engine with forward checking |
| 7 | list colouring | NP-complete; 2-list polynomial | exact engine; 2-list reduced to 2-SAT |
| 8 | counting, chromatic polynomial | #P-hard | subset DP; coefficients by exact interpolation |
| 9 | fractional χ_f | polynomial via LP | LP over maximal independent sets, both certificates returned |
| 10 | edge colouring χ′ | NP-complete class decision; Vizing Δ or Δ+1 | exact on the line graph |
| 11 | bipartite edge colouring | polynomial, χ′ = Δ (König) | constructive: regularise, peel perfect matchings |
| 12 | total colouring | NP-hard; Behzad Δ+2 conjectured | exact on the total graph |
| 13 | equitable colouring | NP-complete | exact with class-size caps |
| 14 | square / distance-2 colouring | NP-hard | exact on G² |
| 15 | perfect graphs | recognition polynomial (strong perfect graph theorem) | exact χ = ω test on all induced subgraphs at small n; split/chordal/bipartite recognised by construction |
| 16 | Mycielski, Brooks | theorem cells | triangle-free χ = 3, 4, 5 with ω = 2; χ ≤ Δ unless complete or odd cycle |
| 17 | reconfiguration | PSPACE in general | exact components and frozen colourings at small n |
| 18 | critical graphs | theorem cell | vertex/edge criticality by exact χ drops |
| 19 | planar graphs | 4 colours suffice (four-colour theorem); 3-colour NP-complete even planar | exact engine finds the 4-colouring |
| 20 | random G(n,p) χ | measured law | exact χ at n = 28 vs first-moment prediction (see report: prediction lost at sparse p) |
| 21 | planted 3-colouring door | measured law | heuristic then exact within budget; find rate vs average degree |
| 22 | islands at scale | polynomial | bipartite / chordal / 2-list / bipartite-edge / degeneracy timed at large n |

Named next steps, not hidden: a CDCL-style clause-learning colouring
engine or bit-parallel DSATUR for large dense instances; Galvin's
list edge colouring for bipartite graphs (χ′_list = Δ) as a
constructive route; perfect-graph recognition by the
Chudnovsky–Cornuéjols–Liu–Seymour–Vušković algorithm instead of the
small-n test; Hadwiger's conjecture as the open theorem cell;
a corrected random-χ prediction (the first-moment n/α₁ line lost at
sparse p in this measurement — the loss is recorded in
the report, and the corrected line is the next step). Each is a step
with a name, not a hole in the map.

Reservation, once: exactness outside the islands is bought with
search, so a large hard instance can exceed any fixed budget; the
tool then returns certified bounds [ω, upper] with δ_cert beside
the censored flag and never approximates silently. In the other
direction, a timeout moves no cell: the map stands. Try it on your
own graphs and return with what you find.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
