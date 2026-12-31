# ILP family — closure map

The family in one line: optimize a linear objective over linear
constraints, with some or all variables forced to integers — then
every question you can ask about that choice, and where each one
lives. The tool `ilp.py` classifies each instance, routes it to
its island when it has one, solves the rest exactly by
branch-and-bound over exact rational LP relaxations, and returns
every answer with its certificate: the primal point checked
exactly, the bound beside it, the gap named.

## The questions (cells) and their price

| Cell | Question | Price in general | Tool route |
|---|---|---|---|
| LP | no integrality | polynomial | exact rational simplex (Bland), dual certificate |
| Binary ILP | x ∈ {0,1} | NP-hard, even feasibility (one knapsack row) | presolve + cover cuts + branch-and-bound |
| General integer | bounded integers | NP-hard | same engine, branch on fractional variable |
| MILP | integer + continuous | NP-hard | same engine; continuous settled by LP at each node |
| Infeasible | no point | LP part polynomial; integer part NP-complete | Farkas certificate (LP) / exhausted tree (integer) |
| Unbounded | objective escapes | polynomial to detect once a feasible integer point exists | LP ray + integer witness; LP-unbounded with no integer point is *infeasible*, never "unbounded" |
| Decision | feasible within an objective cutoff? | NP-complete | cutoff row + witness or proof of none |
| Pool / counting | all optima, how many | #P-hard in general | enumeration with LP-bound pruning, finite integer bounds |
| k best | k best distinct solutions | NP-hard per step in general | same enumeration, sorted, gap named |
| Lexicographic | second objective among optima | NP-hard (two exact solves) | primary optimum as an equality row, solve again |
| Alternative optima | is the optimum unique? | NP-hard in general | optimum row + distance/no-good search; LP reduced costs |
| Duals / sensitivity | shadow prices, reduced costs | polynomial (LP) | from the optimal basis, algebraic certificate |
| Farkas | why is the LP infeasible? | polynomial | phase-I dual ray, checked algebraically |
| IIS | smallest infeasible subsystem | polynomial per deletion test (LP) | deletion filter over rows and bounds |
| Heuristic | fast feasible point | no guarantee in general | rounding + feasibility pump + local flips, *gap certificate* beside it |

## The polynomial islands (structure decides the route)

| Structure | Why it is easy | Route |
|---|---|---|
| No integer variables | LP | `lp-simplex` |
| Totally unimodular A, integral b and bounds | every LP vertex is integral | `lp-tu`: network incidence (each column one +1, one −1), interval rows (consecutive ones), bipartite incidence (each column ≤2 ones, row-conflict graph bipartite — assignment / transportation shape) |
| One knapsack row, integral weights | pseudo-polynomial in capacity; meet-in-the-middle in n | `knapsack-dp` (capacity DP) or `knapsack-mitm` (n ≤ 36, huge weights) |
| Assignment (n×n, row and column sums 1) | Hungarian algorithm O(n³) | `assignment-hungarian`, auto-detected or by helper |
| Small integer box | enumeration is the price, paid openly | pool / counting enumeration with LP pruning |

TU recognition here is by sufficient conditions, named as such:
a matrix can be TU without matching any of the three shapes, and
then the general engine solves it exactly anyway — the route
label says which door was taken, never more than was checked.

## What runs before and inside search

- **Presolve bound-tightening:** each row's activity range
  tightens every variable bound it touches; integer bounds are
  rounded; iterate to a fixed point; infeasibility and redundant
  rows are named. **Binary probing:** fix a binary variable each
  way, tighten, and fix it for good when one side dies.
- **Cover cuts:** from a knapsack row over binaries, a minimal
  cover C (weights sum past capacity, removing any member fits)
  gives Σ_{j∈C} x_j ≤ |C|−1 — valid on every feasible point,
  checked so in verification; root bound movement is reported.
- **Branch-and-bound:** best-bound node selection, most-fractional
  branching (strong branching available), LP relaxation exact at
  every node, incumbent from heuristics first, objective cutoff
  pruning. The certificate is the incumbent beside the global
  bound; optimal means gap exactly 0.
- **Heuristics:** LP rounding (fix integers, re-solve the
  continuous remainder), seeded randomized rounding, feasibility
  pump (alternate rounding and L1-projection LP), binary local
  flips. A heuristic answer never travels alone: the bound and
  the gap travel with it.

## The certificates (why you do not have to trust the solver)

- **Primal:** the returned point, re-checked exactly —
  constraints, bounds, integrality, objective recomputed in
  rationals. `check_solution` does this for any point.
- **Bound:** the branch-and-bound global bound; gap 0 is the
  optimality proof, a positive gap is the honest distance.
- **Dual (LP):** dual variables with dual feasibility,
  complementary slackness and objective equality, all checked
  algebraically by `check_dual`.
- **Farkas (LP infeasible):** a ray π with πᵀM ≤ 0 and πᵀd > 0
  on the standard form, checked by `check_farkas`.
- **IIS:** infeasible, and removing any single member makes it
  feasible — both directions checked.

## What the map does not claim

No polynomial algorithm for the general cells — search is the
price and it is paid exactly, with node counts and gaps reported
instead of hidden. This is a correctness-first exact tool, not a
commercial solver: no sparse revised simplex with floating
tolerances, no branch-and-cut cut pool beyond cover cuts, no
parallel tree. Those are named next steps in the reservations,
not holes in the map. Counting and pool enumeration need finite
integer bounds; unbounded integer variables are solved by the
engine but not enumerated.

*Reservation, once: this map is presented correct and complete in
its declared scope; try it, discuss it with scientists,
researchers or trusted sources, and return with what you find.*
