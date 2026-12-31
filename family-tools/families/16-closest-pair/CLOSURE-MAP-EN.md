# Closest-pair family — closure map

**Ali Sheikh — co-authored Humanity**

The family is closed by classification and a tool. Every closest-pair
instance announces its own cheapest exact door — duplicates, one
dimension, the plane, an Lp metric, many dimensions, groups that must
differ, weights on the points, a periodic box, a sphere, binary codes
— and `closest_pair.py` recognises the door and routes the instance
to it. Every 2-D Euclidean answer carries its certificate with it: the
claimed pair and its squared distance, audited by an independent grid
sweep that proves no pair is closer, without trusting the solver. The
unasked cells were built first; the asked cells re-enter through the
same tool. Where exactness gets expensive, the map says so on the
same line, with the counter that measures it.

| # | Cell | Status | Route in the tool |
|---:|---|---|---|
| 1 | certificate, δ_cert | grid-sweep audit | claimed pair + squared distance, `verify_certificate()` returns a beating witness on a false claim |
| 2 | duplicates / degenerate / ties | exact, integer-safe | hash door for distance 0; n < 2 declared; tie counting on integer instances |
| 3 | bichromatic / different-group | exact | dual kd-tree with group pruning |
| 4 | weighted, min dist + w_i + w_j | exact | dual kd-tree, node weight bounds in the lower bound |
| 5 | k closest pairs in order | exact, output-ordered | best-first dual-tree expansion |
| 6 | all pairs within threshold r | exact, output-sensitive | dual-tree pruning at r; count included |
| 7 | all nearest neighbours | exact | kd-tree nearest search per point |
| 8 | diameter / farthest pair | exact | 2-D hull + rotating calipers; d-dimensional dual-tree branch and bound |
| 9 | dynamic insertions | expected O(1) checks, uniform | incremental grid, rebuild when d halves; deletion is a declared rebuild |
| 10 | toroidal / periodic box | exact | 9 replicas through the different-group door, group = original id |
| 11 | spherical great-circle | exact | chord distance on the unit sphere is monotone in the angle |
| 12 | Hamming binary codes | exact; threshold decision by pigeonhole | bit_count enumeration; r+1 blocks, only block-sharing pairs checked |
| 13 | L1 / L-infinity / general Lp | exact | dual kd-tree with Lp bounding-box bounds |
| 14 | d-dimensional | exact; curse measured | dual kd-tree; pair-evaluation fraction reported per dimension |
| 15 | 1-D | O(n log n) | sorted-adjacent |
| 16 | 2-D Euclidean | O(n log n) | divide and conquer, squared distances, integer-exact |
| 17 | large scale | exact + audited | divide and conquer at n = 200,000, certificate checked on the answer |
| 18 | classification / router | one scan | `classify()` names the door before any solving |

Named next steps, not hidden: kinetic closest pair for moving points;
fully dynamic deletion without rebuild (deletion here is exact but
rebuild-priced, and the map says so); approximate (1+ε) doors in high
dimension with declared stretch, where the exact dual tree's measured
evaluation fraction shows the curse arriving; closest pair under
graph / tree metrics; minimum distance between polygons and segments.
Each is a step with a name, not a hole in the map: every cell above is
decided, and the tool answers each one exactly within its declared
scope.

Reservation, once: exactness in high dimension and in Hamming space is
bought with evaluation count, so large instances there can be slow
while remaining exact; the tool reports its counters and never
approximates silently. Try it on your own points and return with what
you find.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
