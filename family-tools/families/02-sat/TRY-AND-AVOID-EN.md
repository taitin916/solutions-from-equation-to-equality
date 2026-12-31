# Try these / we do not recommend these

## Try these

- Classify the instance before solving it: on a tractable island
  (2-SAT, Horn, dual-Horn, renamable Horn, XOR) the answer is
  polynomial and search is never needed.
- Ask for the count, not only existence: the number of solutions
  says whether the door is open, and the lognormal median describes
  the typical case.
- When UNSAT, ask for a MUS: the smallest contradictory clause set
  is the explanation, not the bare word "impossible".
- When SAT, ask for the backbone: variables fixed in every model
  are the part with no choice in it.
- Check any tool against brute force at small sizes before trusting
  it at large ones.

## We do not recommend these

- Do not throw every instance at a general search engine: a Horn
  instance at n=300 is instant by the right route and a wait by the
  general one.
- Do not use the mean alone as the typical case when CV exceeds 1:
  the median sits far below it, and the door moves with the median.
- Do not accept UNSAT without a checkable witness at sizes you can
  check: count, or ask for the minimal core.
- Do not confuse "no solution found yet" with "no solution": the
  first is a deficiency of time, the second is a verdict, and this
  tool says the second only after complete search.
