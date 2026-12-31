# The whole Set Cover family — closure map and a working solution

**Ali Sheikh — co-authored Humanity**

## The solution

The family is closed from two sides: the map (`CLOSURE-MAP-EN.md`)
names every cell, its price and its island — NP-hard in general;
polynomial islands are interval sets, laminar families, set size
at most 1, frequency 1 and a small universe; the approximation
threshold is (1−o(1))·ln n — and `set_cover.py` is one tool that
classifies the instance, routes it to its island, sends the rest
to an exact branch-and-bound engine, and never lets an
approximation travel alone: a lower-bound certificate rides beside
it. The solution is presented as a solution in its declared scope,
and the measurement is its witness. The declaration was frozen
before any run; every number here is from `verify.py` against
brute-force enumeration over all subfamilies (the denominator π).

## The unasked cells, closed first

- **Weighted, unweighted, decision:** cheapest cover 220/220,
  fewest sets 220/220, decision (≤ k sets, within budget, and
  both together) 1760/1760 with a valid witness every time.
- **Exact cover and hitting set:** cheapest partition 220/220;
  the dual by transposition 220/220.
- **Maximum coverage, partial, multicover:** most elements with
  k sets or a budget 1320/1320; cover at least t cheapest
  440/440; every element r times (r = 2, 3) 440/440.
- **Counting:** covers by inclusion–exclusion and minimum covers
  by a ways-tracking subset DP, 220/220.
- **Greedy and its certificate:** in 220 instances the certificate
  lower bound never exceeded OPT, greedy never exceeded H_n·OPT,
  worst observed greedy ratio 1.5833; maximum-coverage greedy
  never fell below (1−1/e)·OPT. Total 880/880.
- **Islands:** interval sets by `interval-dp`, not search, 220/220;
  laminar by the laminar DP itself 220/220 (34 of them were also
  interval and routed there, correct either way); set size ≤ 2 (edge cover),
  frequency ≤ 2 (vertex cover) and forced frequency 1 all against
  brute force.
- **Small universe and reductions:** subset DP and the general
  engine agree with brute force and with each other; essential
  elements, dominated, duplicate, empty and zero-cost sets, and
  infeasibility named element by element are all covered.
- **Parameterized:** small-k decision by branching on an element,
  k = 0..5, 1320/1320.

## Scale and the general engine

- **Interval n=2000, m=2000:** finished by its polynomial route
  in 0.716 s, under the declared 2-second line.
- **Laminar n=2000** (about 4000 sets, labels shuffled so it is
  not interval): 0.619 s by `laminar-dp`.
- **Greedy n=5000, m=5000:** 0.478 s, certificate ratio bound
  1.5583 — that greedy cover is at most 55.83% above optimal,
  proven by the certificate, not estimated.
- **General engine:** 20 random instances n=40, m=80, set size
  5–8, all solved exactly, median 0.047 s, max 0.2 s, far under
  the 10-second line. Median certificate gap 1.1623, max 1.4:
  the lower bound alone certifies OPT within 16–40% below the
  cover, and search closed the rest.
- **Fresh seeds:** the weighted and counting cells rerun with
  seeds 82000000+ gave 220/220 and 220/220.

## Control, and the two losses that were repaired

Control: emptying a planted set in the data itself raised the
optimum from 8 to 9, raising one cost raised it to
9, and verification saw both and matched brute force. The
first full run lost two cells, stated here rather than hidden:
decision with k and budget together accepted a witness that
crossed the budget on its last set (52 mismatches of 1760), and
counting minimum covers multiplied by 2 for every empty set even
at positive cost (57 of 220). Both causes were repaired in the
tool and the whole verification rerun from the start until every
cell passed.

## Verdict

δ = 0.0000: zero mismatches in 8827 cases across 21 cells, with
censored_fraction = 0.0000 beside it — nothing cut, nothing
dropped. All five declared predictions held after the two losses
above were repaired and the verification rerun in full. Next
steps are named in the reservations: matching for edge cover,
approximate counting beyond n=20, LP rounding for the frequency-f
approximation, structured hard instances from the literature —
named steps, not holes in the map.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
