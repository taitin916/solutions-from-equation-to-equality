# Flow family — the working solution

**Ali Sheikh — co-authored Humanity**

The flow family is closed: a closure map in which every cell is
decided — a polynomial door with a certificate, or a hard shore
named with its theorem — and one working tool, `flow_tool.py`, that
answers every single-commodity cell exactly and returns the
certificate with the answer. The certificate is the door: a flow
whose value equals a cut's capacity is optimal, and the deficiency
δ = (cut − value) / max(1, cut) is measured on every instance and
is 0. The unasked cells were built first; the asked cells re-enter
through the same tool.

## Unasked first

Circulation with lower bounds and node demands (infeasibility cut
returned); Gomory-Hu all-pairs minimum cuts from n−1 flows; edge-
and vertex-disjoint s-t paths with the Menger cut certificate;
bipartite matching with the König cover certificate;
multi-source/multi-sink and vertex capacities by splitting;
sensitivity of saturated edges by exact recompute; and a router
that names each cell's door or its hard shore — integral
multi-commodity (directed: NP-complete from 2 commodities;
undirected k≥3: NP-hard), unsplittable flow, multiway cut k≥3,
concave costs — never a silent approximation.

## Asked, re-entered

Max flow / min cut by Dinic, the reachable set being the min cut
itself; min-cost flow by successive shortest paths with potentials,
negative costs allowed, certified by non-negative residual reduced
costs; large networks through the same doors with certificates
checked at size.

## Numbers

Declaration frozen before any run (`DECLARATION-EN.md`); every number from `verify.py` against
independent brute force at small n: 2200 brute-force cases over
nine correctness cells, at least 200 per cell, **zero mismatches**,
δ=0.0000 and censored_fraction=0.0000 beside every number.
Gomory-Hu: 250 cases × 21 pairs = 5250 pairs against cut
enumeration, zero mismatches. Sensitivity: 479 saturated edges
classified against brute-force recomputation, zero mismatches.
Large networks (recorded run in `results.json`): 30×30 grid value
6, random n=500 m=5000 value 89, bipartite 200×200 matching 197
with cover 197 — each under 0.1 seconds, certificates closing at
δ=0. Control: a deliberately corrupted capacity in the data changed
the value 8→4 and verification saw it; an over-capacity flow was
rejected by the certificate checker; a planted network returned
its planted value 2. Rerun in a temporary copy: `results.csv`
byte-identical.

Recorded as it happened: on the first run the matching cell failed
300/300 because the right-side sink edges were missing in the tool;
verification caught it, it was fixed, and the run repeated to zero
mismatches in every cell.

Next steps are named in the reservations, last: an LP door for
fractional multi-commodity and generalized flow; a strongly
polynomial min-cost engine for huge capacities; push-relabel for
dense unit networks; parametric max flow.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
