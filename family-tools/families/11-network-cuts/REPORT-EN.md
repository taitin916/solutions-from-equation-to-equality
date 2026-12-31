# Network cuts family — closure map and one working tool

**Ali Sheikh — co-authored Humanity**

## The solution

`cuts_tool.py` is one working tool for the whole network-cuts family: an
undirected weighted graph with nonnegative weights, plus a named cut
question — minimum s-t cut, global minimum cut, maximum cut, minimum
bisection, multiway cut with three terminals, sparsest cut. It returns
the partition or label assignment, its cut value, a guaranteed bound on
the optimum, the certified deficiency δ_cert, the door it used, its
operation count, and the closure-map coordinates of the instance. A
Gomory-Hu door returns all-pairs minimum cuts from n − 1 flows. The
solution is presented as a solution inside its declared scope; the
measurement below is its witness. One reservation, once: a result that
fails its declared line is recorded as failed here, and a result that
holds is not claimed beyond the families, sizes, and budgets declared
in `DECLARATION-EN.md`. Try it on your instances and return with the first
line that fails.

The router opens doors in certificate order, not habit order:

1. **Polynomial doors first.** Dinic flow for minimum s-t cut (the flow
   value is the certificate), Stoer-Wagner for global minimum cut. Both
   exact everywhere in scope, at every size measured.
2. **The bipartite island.** On a bipartite graph with nonnegative
   weights the bipartition cuts every edge: maximum cut is exact before
   any search opens.
3. **The certificate door.** Local search certified by a guaranteed
   bound — spectral n/4·λmax(L) with residual correction for maximum
   cut, global minimum cut for bisection, half the sum of isolating
   cuts for multiway, global minimum cut over floor(n/2) for sparsest.
   If δ_cert ≤ δmax (0.01 governing), the instance is already closed.
4. **The exact search door.** Branch and bound with incremental bounds
   for maximum cut, bisection, and multiway; brute force for sparsest;
   node budget 200,000 per row. If the budget ends first, the row is
   censored and the best partition with its bound is the answer.

## The closure map — where each door closes

The witness: 1,296 rows — 216 graphs (8 families: path, cycle, random
tree, grid, bipartite random, sparse random, dense random, planted
two-community; 3 weight laws: unit, uniform, lognormal; n ∈ {12, 20,
32}; 3 per cell) × 6 questions, declaration frozen before the run, plus
a large-size sweep for the polynomial doors (n ∈ {200, 800}). Generated
tables in `CLOSURE-MAP-EN.md`; every row in `results.csv`.

- **Two questions never close.** Minimum s-t and global minimum cut are
  exact on 216/216 rows each in the grid and 16/16 in the large sweep,
  dense n = 800 included (m ≈ 160,000). Operation growth from n = 200
  to n = 800 is about 63× in both families (P8 held) — that number is
  the Stoer-Wagner matrix scan, n³, showing through the median; the
  flow door grows far slower. Polynomial here is not a label, it is a
  measured door that stays open.
- **Maximum cut is an island plus a search, and the certificate is only
  a witness.** The bipartite island closes 135/216 rows instantly
  (path, tree, grid, bipartite random, even cycles). Branch and bound
  closes all but 3 of the rest — the censored rows are dense unit-weight
  n = 32, δ_cert 0.11–0.16. The spectral certificate never closes a
  non-island row at δmax = 0.01: its median δ on dense unit n = 32 is
  0.151, on sparse unit n = 32 is 0.171 (P4 held, narrowly — density
  does tighten the bound, by about two points, not by an order). The
  heuristic itself is nearly exact (median true δ 0, worst 0.029 over
  213 known optima); it is the bound, not the answer, that is loose.
- **Bisection: the bound is blind, the search is strong.** The global
  minimum cut ignores balance, so the certificate δ median is 0.81 —
  useless as a closer. Yet branch and bound is exact on 210/216 rows;
  it closes only on dense n = 32 (exact 3/9 there, censored 6/72 at
  n = 32 overall). P5 landed undecided: exact on 72/72 at n = 12, but
  12/18 on dense-plus-planted n = 32, above the declared half and below
  the losing line — planted structure helps the search (9/9 exact),
  density without structure is what closes it.
- **Multiway is the certificate's best question.** Isolating cuts give
  a bound with median δ 0.032; the heuristic's median true δ is 0
  (P6 held; worst 0.40 over 216 known optima, 54/216 rows above zero).
  Router exact or certified on 216/216 — 184 exact, 32 closed by
  certificate alone — and the witness exact door completed every row.
  This is the one NP-hard question here where the certificate door
  earns its place in the router order.
- **Sparsest cut is where the family actually closes.** Its exact door
  is brute force, predicted cost 2^(n−1), and it crosses the 200,000
  budget between n = 12 and n = 20: exact on 72/72 at n = 12, then
  9/72 at n = 20 and 8/72 at n = 32, every one of those by a
  certificate that happens to be exact (mostly path and cycle, where
  the global minimum partition is already balanced).
  Its bound is the weakest in the tool — median certificate δ 0.86 at
  n = 32 — because global minimum cut over floor(n/2) prices a balanced
  denominator the optimum rarely pays. 127 of the 136 censored rows in
  the whole grid are sparsest rows. P7 held exactly as declared.
- **The router, whole:** exact or δ_cert ≤ 0.01 on 1,160/1,296 rows
  (89.5%, P3 held against a declared 80%). Outside sparsest cut it is
  1,071/1,080 (99.2%). The δ pair, together: achievement — max true δ
  0 over 1,160 known optima (every router answer that could be checked
  was optimal); specification censored_fraction 136/1,296 = 0.105,
  and 127/216 = 0.588 inside sparsest alone. Calibration: exact doors
  equal brute force 1,440/1,440, Gomory-Hu equals all-pairs flow
  6,960/6,960, the corrupted bound (UB × 0.99 / LB × 1.01) was caught
  1,440/1,440, certificate violations 0 (P1, P2 held, known before the
  run, measured as bug traps).

## The unasked side, closed first

The map names the questions nobody asked that are already closed by
theorem, so the family is not re-opened by accident: all-pairs minimum
cuts (Gomory-Hu, in the tool), all minimum s-t cuts at once
(Picard-Queyranne DAG), the count of global minimum cuts (at most
n choose 2, while s-t minimum cuts can be exponential — hence the DAG),
minimum s-t node cut (vertex splitting into the flow door), edge
connectivity, planar maximum cut (polynomial, via T-join), the
Goemans-Williamson 0.87856 guarantee, the Dahlhaus 2 − 2/k multiway
guarantee (in the tool), sparsest-cut O(sqrt(log n)) approximation,
minimum k-cut for fixed k, directed s-t minimum cut — and the wall:
negative weights make minimum s-t cut NP-hard, which is why nonnegative
is the scope line. Full table in `CLOSURE-MAP-EN.md`, marked known, not
measured.

## New / improvements / fixes / still open

- **New:** the closure map itself — six questions, five doors, and the
  measured fact that they close on different axes: size alone
  (sparsest), density without structure (bisection, maximum cut),
  never (the polynomial pair), and not at all where the certificate is
  honest (multiway).
- **Improves:** the habit of treating "cut" as one problem. Inside one
  family, one question's bound is another's blindness: the global
  minimum cut certifies multiway well and bisection not at all.
- **Fixes:** opening exact search first. On 719/1,296 rows a polynomial
  door, an island, or a certificate had already closed the question;
  and on the sparsest rows it names the real defect — the bound, not
  the heuristic (median true δ 0 where known).
- **Still open:** a sparsest-cut bound that closes — spectral/Cheeger
  or flow-based lower bounds, or a ratio branch and bound instead of
  brute force; that is the named next door. P5's undecided band:
  bisection exact closure between planted and dense at n = 32 needs a
  finer density sweep to locate. The spectral certificate at δmax far
  below 0.01 is descriptive only here.

δ pair, together: achievement — router exact or certified 1,160/1,296
at δmax = 0.01, max true δ 0 on 1,160 known optima;
censored_fraction 136/1,296 = 0.105 for the exact reference, 127 of
them sparsest. Declaration frozen before the run; rerun in a temporary copy byte-identical.

My deficiency is that I cannot try this for you, so try it yourself.
