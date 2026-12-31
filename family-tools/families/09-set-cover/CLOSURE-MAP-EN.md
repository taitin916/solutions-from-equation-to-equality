# Set Cover family — closure map

The family in one line: choose sets so every element is covered —
then every question you can ask about that choice, and where each
one lives. The tool `set_cover.py` routes each instance to its
island when it has one and solves the rest exactly; approximation
answers carry a lower-bound certificate.

## The questions (cells) and their price

| Cell | Question | Price in general | Tool route |
|---|---|---|---|
| Weighted min cost | cheapest cover | NP-hard | island DP or branch-and-bound |
| Unweighted | fewest sets | NP-hard | same, unit costs |
| Decision | cover with ≤ k sets / within budget, witness | NP-complete | parameterized branching (k) / exact optimum (budget) |
| Exact cover | partition the universe, cheapest | NP-complete | branching on an element |
| Hitting set | cheapest elements hitting every given set | NP-hard (the dual) | transpose, then set cover |
| Maximum coverage | most elements with k sets / a budget | NP-hard | branch-and-bound; greedy ≥ (1−1/e)·OPT |
| Partial cover | cover ≥ t elements, cheapest | NP-hard | branch cover-or-abandon |
| Multicover | every element ≥ r times, cheapest | NP-hard | branching on a needy element |
| Counting | how many covers / how many minimum covers | #P-hard in general | inclusion–exclusion (n ≤ 20), enumeration (m ≤ 24) |
| Approximation | fast cover with a guarantee | greedy ≤ H_n · OPT, and (1−o(1))·ln n is the threshold no polynomial algorithm beats unless P = NP | greedy + dual-fitting / packing certificate |

## The polynomial islands (structure decides the route)

| Structure | Why it is easy | Route |
|---|---|---|
| Interval sets (consecutive on a line) | covering the leftmost uncovered point by an interval settles a prefix; DP over positions | `interval-dp`, O(n·m) worst case |
| Laminar family (any two sets nested or disjoint) | take the set or solve its children; DP on the nesting tree | `laminar-dp` |
| Set size ≤ 1 | forced: every non-empty set must be taken | engine, trivially |
| Set size ≤ 2 | this is edge cover, polynomial by matching | solved exactly by the engine; the matching route is named, not implemented (see reservations) |
| Frequency 1 (each element in one set) | forced: every set containing an element must be taken | engine, trivially |
| Frequency f | LP rounding / primal–dual gives an f-approximation (f = 2 is vertex cover, still NP-hard exactly) | exact engine; certificate bounds the gap |
| Small universe (n ≤ 20) | DP over subsets, O(m·2^n) | `subset-dp` |
| Small k (decision) | branch on an uncovered element: depth k, width = its frequency | `parameterized-branching` |

## Reductions that run before search

Essential elements (in exactly one set — that set is forced),
dominated sets (a superset at no more cost exists), duplicates,
empty sets, zero-cost sets, and infeasibility named element by
element: an uncoverable element is reported, never silently dropped.

## The bounds that make exact search honest

Two lower bounds, both checkable: a **packing bound** (elements no
single set covers two of need distinct sets — sum their cheapest
covering sets) and a **dual bound** (weights on elements with
Σ_{i∈S} y_i ≤ cost(S) for every set bound OPT from below). The
greedy cover's certificate is the stronger of these and the
dual-fitting bound cost/H_d. When the certificate meets the cover,
optimality is proven without search; when it does not, the gap is
the reported number.

## What the map does not claim

No polynomial algorithm for the general cells, and no approximation
below the ln n threshold — the map says where search is the price
and pays it exactly, with the certificate stating how far a fast
answer could be from the truth. Counting beyond n ≤ 20 / m ≤ 24,
and the matching route for edge cover, are named next steps in the
reservations, not holes in the map.

*Reservation, once: this map is presented correct and complete in
its declared scope; try it, discuss it with scientists, researchers
or trusted sources, and return with what you find.*
