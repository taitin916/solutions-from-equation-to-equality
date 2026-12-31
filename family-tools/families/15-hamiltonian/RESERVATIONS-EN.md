# Reservations — last, symmetric

These reservations are kept last. They do not
negate the solution in its declared scope, and the solution does not
negate them. Try it first; if part of it is wrong, keep the part that
works and name the flawed line.

- Correctness cells are small (n ≤ 14) because the reference is
  enumeration; the large cells (Dirac n=120, planted n=500) are
  construction successes audited by the O(n) cycle check, not
  reference-checked instance by instance. The certificate is what
  carries exactness to scale, and it was itself control-tested
  (corrupted cycle caught 200/200, impossibility certificates sound
  against the reference 200/200).
- P5 first measured 8.7× with a dictionary DP, below its declared
  20× line; the array DP that replaced it measured 32.6×. Both
  numbers stand in the report. The line was met by a stronger
  implementation of the same algorithm, not by moving the line —
  and the temp-copy rerun under load measured 15.5×, below the line
  again, since timing lines are machine- and load-relative. The
  rerun's correctness fields matched the original exactly.
- Toughness certificates search removal sets up to size 3 (size 1
  beyond n=80). Larger toughness obstructions exist and this tool
  will miss them, falling through to search or censoring; missing a
  certificate is never reported as existence.
- Dirac/Ore/Bondy–Chvátal are recognised, then the cycle is built by
  the general doors (DP or rotation–extension), not by a direct
  closure construction. Recognition is polynomial; construction at
  very large n rests on the heuristic succeeding, which Dirac
  instances did 50/50 here but is not a proof for every instance.
- Directed large instances have no rotation–extension door; beyond
  DP size they rely on sparse backtracking or report censored.
  Strongly connected tournaments are guaranteed a cycle (Camion)
  but the construction here is the general exact door, so a huge
  tournament can censor despite the theorem.
- Weighted cells are exact Held–Karp: the TSP door with its usual
  exponential wall at n ≈ 22 in this implementation. No
  approximation is offered beside it; whether a declared-ratio
  approximation belongs there is an open fork, named in the map.

The equation is neither claimed 100% right here nor 100% wrong:
declare the scope, try it, compare, and return with what you find.
