# Network cuts closure map — generated tables

δ pair in every table: achievement δ beside specification
censored_fraction (exact reference not obtained inside the
declared budget), equal size. Denominators named per row.

## By question and size (all families and weight laws)

| question | n | rows | exact | router exact or δ_cert ≤ 0.01 | median δ_cert | median certificate δ | censored_fraction | median operations |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| min_st | 12 | 72 | 72/72 | 72/72 | 0 | 0 | 0/72 = 0.000 | 258.5 |
| min_st | 20 | 72 | 72/72 | 72/72 | 0 | 0 | 0/72 = 0.000 | 491 |
| min_st | 32 | 72 | 72/72 | 72/72 | 0 | 0 | 0/72 = 0.000 | 614 |
| global_min | 12 | 72 | 72/72 | 72/72 | 0 | 0 | 0/72 = 0.000 | 1980 |
| global_min | 20 | 72 | 72/72 | 72/72 | 0 | 0 | 0/72 = 0.000 | 8740 |
| global_min | 32 | 72 | 72/72 | 72/72 | 0 | 0 | 0/72 = 0.000 | 34720 |
| max_cut | 12 | 72 | 72/72 | 72/72 | 0 | 0 | 0/72 = 0.000 | 32 |
| max_cut | 20 | 72 | 72/72 | 72/72 | 0 | 0 | 0/72 = 0.000 | 51 |
| max_cut | 32 | 72 | 69/72 | 69/72 | 0 | 0 | 3/72 = 0.042 | 84 |
| min_bisection | 12 | 72 | 72/72 | 72/72 | 0 | 0.75 | 0/72 = 0.000 | 2861 |
| min_bisection | 20 | 72 | 72/72 | 72/72 | 0 | 0.8191 | 0/72 = 0.000 | 12241.5 |
| min_bisection | 32 | 72 | 66/72 | 66/72 | 0 | 0.8855 | 6/72 = 0.083 | 48235 |
| multiway | 12 | 72 | 57/72 | 72/72 | 0 | 1e-09 | 0/72 = 0.000 | 1056.5 |
| multiway | 20 | 72 | 62/72 | 72/72 | 0 | 0.1062 | 0/72 = 0.000 | 2280 |
| multiway | 32 | 72 | 65/72 | 72/72 | 0 | 0.08319 | 0/72 = 0.000 | 3448.5 |
| sparsest | 12 | 72 | 72/72 | 72/72 | 0 | 0.6197 | 0/72 = 0.000 | 6248 |
| sparsest | 20 | 72 | 9/72 | 9/72 | 0.7848 | 0.7848 | 63/72 = 0.875 | 17950 |
| sparsest | 32 | 72 | 8/72 | 8/72 | 0.8604 | 0.8604 | 64/72 = 0.889 | 70240 |

## Router success at n = 32, by family and question

Cell: exact-or-certified / rows (9 rows per cell: 3 weight laws × 3 reps).

| family | min_st | global_min | max_cut | min_bisection | multiway | sparsest |
|---|---:|---:|---:|---:|---:|---:|
| path | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 4/9 |
| cycle | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 3/9 |
| random_tree | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 1/9 |
| grid | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 0/9 |
| bipartite_random | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 0/9 |
| sparse_random | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 0/9 |
| dense_random | 9/9 | 9/9 | 6/9 | 3/9 | 9/9 | 0/9 |
| planted | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 0/9 |

## Door used by the router (all grid rows)

- branch_and_bound: 380/1296
- flow: 216/1296
- stoer_wagner: 216/1296
- certificate: 152/1296
- bipartite_island: 135/1296
- certificate+exact_closed: 127/1296
- brute_force: 61/1296
- certificate+bnb_censored: 9/1296

## Polynomial doors at scale (large sweep, unit weights)

| family | n | question | exact | value | operations |
|---|---:|---|---:|---:|---:|
| sparse_random | 200 | min_st | True | 3 | 9146 |
| sparse_random | 200 | global_min | True | 1 | 8079400 |
| sparse_random | 200 | min_st | True | 2 | 5988 |
| sparse_random | 200 | global_min | True | 1 | 8079400 |
| sparse_random | 800 | min_st | True | 2 | 19622 |
| sparse_random | 800 | global_min | True | 1 | 513277600 |
| sparse_random | 800 | min_st | True | 3 | 35536 |
| sparse_random | 800 | global_min | True | 1 | 513277600 |
| dense_random | 200 | min_st | True | 97 | 231980 |
| dense_random | 200 | global_min | True | 78 | 8079400 |
| dense_random | 200 | min_st | True | 94 | 230864 |
| dense_random | 200 | global_min | True | 81 | 8079400 |
| dense_random | 800 | min_st | True | 393 | 2432910 |
| dense_random | 800 | global_min | True | 361 | 513277600 |
| dense_random | 800 | min_st | True | 403 | 5026056 |
| dense_random | 800 | global_min | True | 350 | 513277600 |

## Questions nobody asked, already closed by theorem [known]

Archive knowledge, not measured here. Named so the map is
closed on the unasked side first.

| unasked question | status | door / theorem |
|---|---|---|
| all-pairs minimum cuts | polynomial | Gomory-Hu tree, n − 1 flows (in the tool, calibrated) |
| all minimum s-t cuts at once | polynomial, compact | Picard-Queyranne DAG |
| how many global minimum cuts | at most n choose 2 | Karger bound; s-t minimum cuts can be exponential, hence the DAG |
| minimum s-t node cut | polynomial | vertex splitting into the flow door |
| edge connectivity | polynomial | global minimum cut, unit weights |
| maximum cut on planar graphs | polynomial | reduction to minimum T-join / matching |
| maximum cut approximation | 0.87856 guaranteed | Goemans-Williamson SDP rounding (not in the tool; the tool certifies per instance instead) |
| multiway cut approximation | 2 − 2/k guaranteed | Dahlhaus isolating cuts (in the tool) |
| sparsest cut approximation | O(sqrt(log n)) | Arora-Rao-Vazirani; exact door in the tool closes by size |
| minimum k-cut, fixed k | polynomial for fixed k | Goldschmidt-Hochbaum |
| directed s-t minimum cut | polynomial | same flow door, arcs as given |
| negative weights, minimum s-t cut | NP-hard | outside the declared scope; the nonnegative condition is the wall |
| balanced separator / bisection approximation | polylogarithmic approximations known | exact door in the tool; certificate bound is the weak side |

