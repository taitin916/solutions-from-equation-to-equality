# SAT family — closure map

**Ali Sheikh — co-authored Humanity**

The family is closed by a theorem and a tool. Schaefer's dichotomy
(1978) says every Boolean constraint language is either tractable —
0-valid, 1-valid, Horn, dual-Horn, bijunctive (2-CNF), or affine
(XOR) — or NP-complete. There is no seventh island and no cell of
unknown status. The tool `sat_family.py` recognises the island an
instance lives on and routes it to that island's polynomial
algorithm; everything else goes to an exact DPLL engine. The
unasked cells were built first; the asked cells (random and planted
3-SAT, the door, the deficiency range) re-enter through the same
tool.

| # | Cell | Status | Route in the tool |
|---:|---|---|---|
| 1 | 2-SAT | polynomial | implication graph, SCC |
| 2 | Horn | polynomial | least model, forward chaining |
| 3 | dual-Horn | polynomial | greatest model (sign flip) |
| 4 | renamable Horn | polynomial | renaming found by 2-SAT pair constraints, then least model |
| 5 | XOR-SAT / affine | polynomial | Gaussian elimination over GF(2); count 2^(n-rank) |
| 6 | classification | polynomial | Schaefer islands recognised per instance |
| 7 | counting #SAT | #P-complete in general | exact DPLL counter, component decomposition, cache |
| 8 | enumeration AllSAT | output-sized | DPLL enumeration, limit-aware |
| 9 | weighted MaxSAT | NP-hard | branch and bound over hard clauses, soft weights |
| 10 | MUS explanation | NP-hard checks | deletion-based minimal core |
| 11 | backbone | NP-hard checks | one opposite-assumption test per variable |
| 12 | lexicographically smallest model | NP-hard checks | greedy assumptions, variable by variable |
| 13 | entailment / equivalence | coNP | negation reduced to the same engine |
| 14 | exact uniform sampling | counting-guided | sequential choice by exact counts |
| 15 | assumptions | same engine | unit clauses through every route |
| 16 | general CNF / 3-SAT | NP-complete | exact DPLL, unit propagation, pure literals |
| 17 | planted door | measured law | exact conditional mean/CV, lognormal median |
| 18 | structured (pigeonhole, colouring) | NP-complete / hard for resolution | generators + same engine |

Named next steps, not hidden: a CDCL engine with clause learning for
large structured instances; DRAT proof certificates for UNSAT;
approximate counting/sampling for instances beyond exact reach;
interpolation. Each is a step with a name, not a hole in the map:
the map's cells are all decided, and the tool answers every one of
them exactly within its declared scope.

Reservation, once: exactness is bought with search outside the
islands, so large hard instances can exceed any fixed time budget;
the tool reports what it solved and never approximates silently.
Try it on your own instances and return with what you find.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
