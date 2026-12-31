# Scheduling family — closure map

**Ali Sheikh — co-authored Humanity**

The family is closed by a map and a tool. Graham's α|β|γ notation
names every cell: α the machine environment, β the job constraints,
γ the objective. The tool `scheduling_family.py` recognises the cell
an instance lives in and routes it to that cell's polynomial island,
to an exact engine, or to a certificate door — a schedule plus a
proven lower bound, with δ_cert = (UB − LB)/UB measured before any
search is spent. A certificate at δ_cert ≤ δmax closes the instance
without search; past the line, exact search runs inside its budget,
and what the budget cannot finish returns with its δ_cert named,
never approximated silently. The unasked cells were built first:
scheduling had been asked only once before, as a SAT application.
That asked form re-enters last, as the certificate-closure sweeps.

| # | Cell | Status | Route in the tool |
|---:|---|---|---|
| 1 | 1‖ΣCj | polynomial | SPT island |
| 2 | 1‖ΣwjCj | polynomial | WSPT island (Smith) |
| 3 | 1‖Lmax | polynomial | EDD island |
| 4 | 1‖ΣUj | polynomial | Moore–Hodgson island |
| 5 | 1\|prec\|Lmax | polynomial | Lawler island (backward) |
| 6 | 1\|rj,prmp\|ΣCj | polynomial | SRPT island |
| 7 | 1\|rj,prmp\|Lmax | polynomial | Horn/EDF island |
| 8 | 1‖ΣwjUj | NP-hard ordinary | pseudo-polynomial DP in Σp |
| 9 | 1‖ΣwjTj | NP-hard strong | exact subset DP; ATC certificate past it |
| 10 | 1\|rj\|ΣCj | NP-hard strong | SRPT-bound certificate; exact Pareto DP |
| 11 | 1\|rj\|Lmax | NP-hard strong | preemptive-bound certificate; exact Pareto DP |
| 12 | 1\|prec\|ΣCj | NP-hard | exact ideal DP; list certificate past it |
| 13 | P‖ΣCj | polynomial | SPT list island |
| 14 | P\|prmp\|Cmax | polynomial | McNaughton island |
| 15 | P‖Cmax | NP-hard strong, PTAS exists | LPT + local-search certificate; exact packing |
| 16 | P\|tree,pj=1\|Cmax | polynomial | Hu (intree) / critical path (outtree) |
| 17 | R‖ΣCj | polynomial | assignment island (Hungarian) |
| 18 | F2‖Cmax | polynomial | Johnson island |
| 19 | Fm\|prmu\|Cmax | NP-hard strong, m≥3 | NEH certificate; exact permutation B&B |
| 20 | O\|prmp\|Cmax, O2‖Cmax | polynomial | edge colouring; dense schedule attains the Gonzalez–Sahni bound, exact door past it |
| 21 | Jm‖Cmax | NP-hard strong, m≥3 | dispatch + random-serial certificate; exact serial search |
| 22 | weighted intervals, interval partitioning | polynomial | DP island; greedy island |
| 23 | classification | — | router over this map, open cells named |
| 24 | archive, counting | #P-complete in general | exact recognition under relabelling; tie counts; linear-extension DP |
| 25 | online list P‖Cmax | competitive ratio 2−1/m, tight | adversarial witness in the tool |
| 26 | certificate closure at δmax=0.01 | measured | sweeps: P‖Cmax and 1\|rj\|ΣCj as n grows |

Named open cells, on the map and not hidden: the approximation ratio
of P|prec|Cmax (Graham's list bound 2−1/m stands since 1966; beating
it is a major open problem), strong NP-hardness of O3‖Cmax, and
2-approximation hardness of 1|prec|ΣwjCj under P≠NP alone. Each is a
step with a name: the tool answers every cell above exactly or by
certificate inside its declared scope, and the open cells say where
the deficiency moved next.

Reservation, once: exactness outside the islands is bought with
search or with a certificate, so a large hard instance can return
with δ_cert above the line and exactness censored by budget; the
tool reports both numbers and never approximates silently. Try it on
your own instances and return with what you find.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
