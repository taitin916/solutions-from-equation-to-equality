# Try these / we do not recommend these

## Try these

- Name the cell before solving it: α|β|γ tells you whether a
  polynomial island exists (SPT, WSPT, EDD, Moore–Hodgson, Lawler,
  SRPT, Horn, McNaughton, Hu, Johnson, assignment) and search is
  never needed there.
- Ask for the certificate, not only the schedule: a lower bound
  beside the schedule turns "good" into a measured δ_cert, and at
  δ_cert ≤ δmax the instance is closed without exact search.
- Relax to the preemptive problem for a bound: SRPT and Horn optima
  bound their nonpreemptive cells, and the gap is the price of
  nonpreemption, measured per instance.
- Let the archive answer repeats: an instance recognised exactly
  under relabelling costs a fingerprint, not a re-solve.
- Check any tool against brute force at small sizes before trusting
  it at large ones.

## We do not recommend these

- Do not throw every instance at a general exact engine: a WSPT or
  Johnson instance at n=100000 is instant by its island and a wait
  by search.
- Do not report a heuristic schedule without its lower bound: an
  unmeasured gap is a deficiency you chose not to declare.
- Do not confuse "certificate did not close" with "no good schedule
  exists": the first is a statement about the bound, the second
  about the instance, and this tool keeps them apart.
- Do not idle a machine by habit when release dates bite, and do
  not refuse to idle either: deliberate idleness is a decision with
  a measured price on each side, and the dispatch door tries both.
- Do not treat the open cells (P|prec|Cmax ratio, O3 strong
  hardness) as holes in your instance: your instance still gets an
  exact answer or a certificate; the open cell is about the family.
