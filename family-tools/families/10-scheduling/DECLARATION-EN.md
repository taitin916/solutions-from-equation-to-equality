# Scheduling family — closure map and one working tool (solution, not experiment)

Date: 2026-12-30.

## 1. Declaration (written before any result, then frozen)

- **Question (γ, goal):** Can one tool close the scheduling family —
  every cell of the map either routed to its polynomial island, solved
  exactly by a general engine, or closed by a certificate at the
  declared δmax — with every answer verified against brute force or an
  independent reference where those can reach?
- **Inclination (μ):** toward completion: classify first (Graham
  α|β|γ notation names the cell), route each instance to the cheapest
  exact door, certificate door before search, and only then spend
  exact search inside a declared budget.
- **Archive (A):** prior work asked scheduling only once, as a SAT
  application (2026-12-22: scheduling converted to SAT, majority and
  JW tied 13/16). Every native scheduling cell is therefore unasked
  and is built first. The archive door itself (exact recognition of a
  previously solved instance under job relabelling) is one of the
  cells.
- **Reference / denominator (π):** brute-force enumeration (permutations,
  assignments, subsets, unit-slot states) for the small witness sizes,
  anchored by an independent subset/state DP reference written inside
  verify.py, never importing the tool's algorithms. For certificate
  cells the denominator is the returned upper bound UB, with
  δ_cert = (UB − LB)/UB for nonnegative objectives and
  δ_cert = (UB − LB)/max(1, |UB| + Σp) for Lmax, LB a proven lower
  bound named per cell.
- **Factor that moves:** the cell of the family (one cell at a time);
  inside the two certificate sweeps, instance size n.
- **Factors held fixed:** exactness on every exactness cell (no silent
  approximation anywhere), verification route, seeds declared below,
  Python 3 stdlib only, integer data on the witness (the tool accepts
  any nonnegative numbers where the algorithm allows).
- **Line type:** exactness gate δmax = 0 on correctness cells;
  shortfall allowance δmax = 0.01 on the two certificate doors.
- **δmax:** 0 for correctness (any mismatch against the reference is a
  loss, reported); 0.01 for a certificate to close a large instance
  without exact search.
- **Verification (V):** independent brute force / reference DP in
  verify.py; every returned schedule re-checked for feasibility
  (machine conflicts, precedence, release dates, operation contiguity
  where nonpreemptive) and its objective recomputed from the schedule
  itself, never trusted from the tool's number.
- **Control:** a deliberately corrupted instance (one processing time
  changed in the data itself) must change the objective and V must see
  the change; a shuffled copy of a solved instance must be recognised
  by the archive door with the same objective; known-easy instances
  (single job, all-equal jobs, empty precedence) must solve exactly.
- **Calibration:** the governing number here is a solution, not a
  discovery claim; the correctness cells rest on named theorems and
  are marked known, and brute force on each cell is the calibration.
  The two certificate-closure fractions are the open measurements.
- **Cells, unasked first:** (1) 1||ΣCj SPT, (2) 1||ΣwjCj WSPT,
  (3) 1||Lmax EDD, (4) 1||ΣUj Moore–Hodgson, (5) 1|prec|fmax Lawler,
  (6) 1|rj,prmp|ΣCj SRPT, (7) 1|rj,prmp|Lmax Horn/EDF,
  (8) 1||ΣwjUj pseudo-polynomial DP, (9) 1||ΣwjTj exact subset DP
  with ATC heuristic door, (10) 1|rj|ΣCj certificate door (SRPT lower
  bound) plus exact Pareto subset DP, (11) 1|rj|Lmax certificate door
  (preemptive lower bound) plus exact Pareto subset DP,
  (12) 1|prec|ΣCj exact ideal DP plus list heuristic,
  (13) P||ΣCj SPT list, (14) P|prmp|Cmax McNaughton,
  (15) P||Cmax LPT plus local search certificate plus exact
  branch-and-bound, (16) P|tree,pj=1|Cmax Hu / critical-path,
  (17) R||ΣCj assignment (Hungarian), (18) F2||Cmax Johnson,
  (19) Fm|prmu|Cmax NEH plus exact permutation branch-and-bound,
  (20) O|prmp|Cmax edge-colouring and O2||Cmax exact door against the
  Gonzalez–Sahni bound, (21) Jm||Cmax exact priority search plus
  dispatch certificate, (22) weighted interval scheduling and interval
  partitioning, (23) classification router over the map, including the
  named open cells, (24) archive recognition and counting (optimal
  schedules under ties; linear extensions), (25) online list
  scheduling competitive witness. Then the asked cell re-enters:
  (26) the certificate-closure sweeps at δmax = 0.01 (P||Cmax and
  1|rj|ΣCj as n grows), the scheduling form of the earlier
  deficiency-line question.
- **Sizes and seeds:** correctness cells 220 instances each at small n
  (7 to 10 jobs, stated per cell in verify.py), seeds
  73000000 + cell×100000 + rep; permutation-brute anchor on at least
  40 instances of each sequencing cell. Polynomial islands also timed
  at large n (10000 to 100000 jobs by cell). Certificate sweeps:
  P||Cmax m=5, n in {20, 60, 200}, 200 cases each, pj uniform 1..100;
  1|rj|ΣCj n in {20, 100}, 200 cases each, pj uniform 1..20, rj
  uniform 0..10n. Exact engines: P||Cmax n=30 m=5, 20 cases;
  Fm|prmu|Cmax n=10 m=5, 20 cases; J3 n=6 jobs, 20 cases.
- **Predictions:** P1 [known by theorem, open as implementation]
  every exactness cell matches the reference exactly, δ = 0.
  P2 [open] each polynomial island at its large n finishes in under
  1 second through its polynomial route. P3 [open] the P||Cmax
  certificate closes at δmax = 0.01 in at least 90% of cases at
  n=200, and the closure fraction at n=200 exceeds that at n=20.
  P4 [open] the 1|rj|ΣCj certificate closes at δmax = 0.01 in at
  least 50% of cases at n=100. P5 [known] control: the corrupted
  instance changes the objective and V catches it; the shuffled
  instance is recognised with identical objective. P6 [open] the
  exact engines finish every declared exact-engine case inside a
  2000000-node budget, censored_fraction = 0.
- **Losing condition:** any reference mismatch, any island over its
  time line, either certificate fraction under its line, any exact
  case censored by budget, or the control passing unseen — each
  reported as a loss in the report, not repaired silently. Censored
  cases count in censored_fraction beside δ, never dropped.

---
