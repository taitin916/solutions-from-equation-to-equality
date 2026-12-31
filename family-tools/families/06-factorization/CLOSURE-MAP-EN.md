# Integer factorization family — closure map

**Ali Sheikh — co-authored Humanity**

The family is closed by a map and a tool. Unlike SAT, factorization
has no dichotomy theorem: it sits in NP ∩ coNP, is not known to be in
P, cannot be NP-complete unless the polynomial hierarchy collapses,
and is in BQP (Shor). So the map does not pretend every cell is
polynomial. It decides every cell instead: each input structure is
named, routed to the door that structure opens, and either certified
exact or reported censored with its remainder share
δ = log(remainder) / log(|n|). `factor_tool.py` is the one tool that
walks the map; the unasked cells were built first, and the asked cell
(balanced semiprimes) re-enters through the same tool.

| # | Cell | Status | Route in the tool |
|---:|---|---|---|
| 1 | prime below 2^64 | decided exactly | deterministic Miller–Rabin (Sinclair bases) |
| 2 | prime at/above 2^64 | decided, no known counterexample | Baillie–PSW (strong MR base 2 + strong Lucas) |
| 3 | Carmichael / strong pseudoprimes | traps, decided composite | the same primality door; named list in the witness |
| 4 | prime powers p^k | polynomial | integer nth-root perfect-power door, recursion peels multiplicity |
| 5 | small factor present | polynomial in the bound | sieve trial division to 10000 |
| 6 | close factors | fast when closeness holds | Fermat search, 10000 steps; steps ≈ (q−p)² / (8√n) |
| 7 | smooth p−1 | fast when smoothness holds | Pollard p−1, bound 50000 on prime factors of p−1 |
| 8 | unbalanced semiprime | cost set by the smaller factor | Pollard rho, expected O(√p) iterations |
| 9 | many small factors | polynomial in the bound | trial door strips them all |
| 10 | balanced semiprime, general | subexponential frontier, exact inside budget | Pollard rho (Brent), budget declared per run |
| 11 | balanced semiprime beyond budget (RSA-size) | censored, never faked | partial factors + remainder + δ reported; QS/GNFS and Shor named below |
| 12 | special form (e.g. a^b ± 1) | structure door | perfect-power and primality doors first; SNFS named below |
| 13 | downstream: divisor count, totient, Möbius | polynomial given the factorization | computed from the certificate; refuses when censored |
| 14 | edge and sign: 0, ±1, negatives, powers of two | decided | explicit status; 0 has no prime factorization and says so |
| 15 | certificate check | polynomial | product of p^e times remainder equals \|n\|, every p prime |

The map's main line, measured in the witness run: the doors are not
interchangeable decorations. Each structure cell is captured by its
own door before the general engine is reached, and the general
engine's cost grows with the smaller factor, not with n — which is
why unbalanced inputs fall quickly and balanced ones set the
frontier. Where the frontier is crossed, the answer degrades
honestly: δ rises from 0 to the remainder's share instead of the
tool guessing.

Named next steps, not hidden: ECM (elliptic-curve method) for
medium factors beyond rho's reach; quadratic sieve and GNFS for
large balanced semiprimes; SNFS for special forms; Pollard p+1 for
smooth p+1; stage-2 extensions for p−1; primality certificates
(Pratt / ECPP) where a proof object, not a test, is required. Each
is a step with a name, not a hole in the map: every cell above is
decided by the tool inside its declared scope, and the cells beyond
the budget say so in δ.

Reservation, once: exactness is bought with search outside the
structure doors, so a large balanced semiprime can exceed any fixed
classical budget; the tool reports what it split and never
approximates silently. Try it on your own numbers and return with
what you find.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
