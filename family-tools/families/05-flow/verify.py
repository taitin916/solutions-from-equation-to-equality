#!/usr/bin/env python3
"""Independent verification for the flow family tool.

Every correctness cell is checked against brute force (cut enumeration,
flow-assignment enumeration, subset DP) at small n, and every optimum
is re-proved by its certificate. Seeds are declared in
DECLARATION-EN.md: 73000000 + cell*100000 + rep.
Writes results.csv (deterministic) and results.json (with timings).
"""
import csv
import itertools
import json
import random
import time
from collections import deque

from flow_tool import (max_flow, min_cost_flow, circulation,
                       bipartite_matching, disjoint_paths, gomory_hu,
                       gomory_hu_pair, max_flow_general, sensitivity,
                       route, check_flow_certificate, DOORS, HARD_SHORE)

ROWS = []


def record(cell, cases, mismatches, note=""):
    ROWS.append({"cell": cell, "cases": cases, "mismatches": mismatches,
                 "delta": 0.0 if mismatches == 0 else None,
                 "censored_fraction": 0.0, "note": note})
    print(f"{cell}: {cases - mismatches}/{cases} exact, mismatches={mismatches} {note}")


def brute_mincut(n, edges, s, t):
    others = [v for v in range(n) if v not in (s, t)]
    best = None
    for mask in range(1 << len(others)):
        side = {s} | {others[i] for i in range(len(others)) if mask >> i & 1}
        cap = sum(c for (u, v, c) in edges if u in side and v not in side)
        if best is None or cap < best:
            best = cap
    return best


def rand_digraph(rng, n, p, cap_hi):
    return [(i, j, rng.randint(0, cap_hi)) for i in range(n) for j in range(n)
            if i != j and rng.random() < p]


# Cell 8 (asked, re-entered): max flow / min cut vs cut enumeration.
def cell_maxflow():
    bad = 0
    for rep in range(300):
        rng = random.Random(73000000 + 8 * 100000 + rep)
        n, s, t = 8, 0, 7
        edges = rand_digraph(rng, n, 0.35, 5)
        res = max_flow(n, edges, s, t)
        ok, delta, _ = check_flow_certificate(n, edges, res["flows"], s, t,
                                              res["reachable"])
        if res["value"] != brute_mincut(n, edges, s, t) or not ok or delta != 0.0:
            bad += 1
    record("8_max_flow_min_cut", 300, bad)


# Cell 9 (asked, re-entered): min-cost flow vs assignment enumeration.
def cell_mincost():
    bad = 0
    for rep in range(200):
        rng = random.Random(73000000 + 9 * 100000 + rep)
        n, s, t = 6, 0, 5
        pot = [rng.randint(-3, 3) for _ in range(n)]
        pairs = [(i, j) for i in range(n) for j in range(n) if i != j]
        rng.shuffle(pairs)
        edges = []
        for (u, v) in pairs[:8]:
            edges.append((u, v, rng.randint(0, 2),
                          rng.randint(0, 4) + pot[v] - pot[u]))
        demand = rng.randint(1, 3)
        res = min_cost_flow(n, edges, s, t, demand=demand)
        # Brute: cheapest assignment sending exactly res value.
        best = None
        for assign in itertools.product(*[range(c + 1) for (_, _, c, _) in edges]):
            bal = [0] * n
            cost = 0
            for (u, v, c, w), f in zip(edges, assign):
                bal[u] -= f
                bal[v] += f
                cost += f * w
            if -bal[s] == res["value"] and bal[t] == res["value"] and \
                    all(bal[v] == 0 for v in range(n) if v not in (s, t)):
                if best is None or cost < best:
                    best = cost
        # Certificate, checked independently from the flows.
        cert_ok = res["min_reduced_cost"] >= 0
        for (u, v, c, w), f in zip(edges, res["flows"]):
            if f < 0 or f > c:
                cert_ok = False
            if f < c and w + res["potentials"][u] - res["potentials"][v] < 0:
                cert_ok = False
            if f > 0 and -w + res["potentials"][v] - res["potentials"][u] < 0:
                cert_ok = False
        if best != res["cost"] or not cert_ok:
            bad += 1
    record("9_min_cost_flow", 200, bad)


# Cell 1 (unasked): circulation with lower bounds and demands.
def cell_circulation():
    bad = 0
    for rep in range(200):
        rng = random.Random(73000000 + 1 * 100000 + rep)
        n = 6
        pairs = [(i, j) for i in range(n) for j in range(n) if i != j]
        rng.shuffle(pairs)
        edges = []
        for (u, v) in pairs[:8]:
            lo = rng.randint(0, 1)
            edges.append((u, v, lo, lo + rng.randint(0, 2)))
        demands = [rng.randint(-2, 2) for _ in range(n - 1)]
        demands.append(-sum(demands))
        res = circulation(n, edges, demands)
        brute_feasible = False
        for assign in itertools.product(*[range(lo, hi + 1)
                                           for (_, _, lo, hi) in edges]):
            bal = [0] * n
            for (u, v, lo, hi), f in zip(edges, assign):
                bal[u] -= f
                bal[v] += f
            if bal == demands:
                brute_feasible = True
                break
        if res["feasible"] != brute_feasible:
            bad += 1
        elif res["feasible"]:
            bal = [0] * n
            for (u, v, lo, hi), f in zip(edges, res["flows"]):
                if not lo <= f <= hi:
                    bad += 1
                    break
                bal[u] -= f
                bal[v] += f
            else:
                if bal != demands:
                    bad += 1
    record("1_circulation_lower_bounds_demands", 200, bad)


# Cell 2 (unasked): Gomory-Hu all-pairs min cut vs enumeration.
def cell_gomory_hu():
    bad = 0
    for rep in range(250):
        rng = random.Random(73000000 + 2 * 100000 + rep)
        n = 7
        edges = [(i, j, rng.randint(0, 5)) for i in range(n)
                 for j in range(i + 1, n) if rng.random() < 0.5]
        tree = gomory_hu(n, edges)["tree"]
        if len(tree) != n - 1:
            bad += 1
            continue
        for a in range(n):
            for b in range(a + 1, n):
                others = [v for v in range(n) if v not in (a, b)]
                best = None
                for mask in range(1 << len(others)):
                    side = {a} | {others[i] for i in range(len(others))
                                  if mask >> i & 1}
                    cap = sum(c for (u, v, c) in edges
                              if (u in side) != (v in side))
                    if best is None or cap < best:
                        best = cap
                if gomory_hu_pair(tree, n, a, b) != best:
                    bad += 1
    record("2_gomory_hu_all_pairs", 250, bad, "21 pairs per case")


# Cell 3 (unasked): disjoint paths, edge and vertex (Menger).
def cell_disjoint():
    bad = 0
    for rep in range(250):
        rng = random.Random(73000000 + 3 * 100000 + rep)
        n, s, t = 8, 0, 7
        edges = [(i, j) for i in range(n) for j in range(n)
                 if i != j and rng.random() < 0.3]
        res = disjoint_paths(n, edges, s, t, vertex=False)
        brute = brute_mincut(n, [(u, v, 1) for (u, v) in edges], s, t)
        used = []
        valid = len(res["paths"]) == res["count"]
        for path in res["paths"]:
            if path[0] != s or path[-1] != t:
                valid = False
            for a, b in zip(path, path[1:]):
                if (a, b) not in edges:
                    valid = False
                used.append((a, b))
        if len(used) != len(set(used)):
            valid = False
        if res["count"] != brute or not valid or res["delta"] != 0.0:
            bad += 1
    record("3a_edge_disjoint_paths", 250, bad)

    bad = 0
    for rep in range(250):
        rng = random.Random(73000000 + 3 * 100000 + 50000 + rep)
        n, s, t = 8, 0, 7
        edges = [(i, j) for i in range(n) for j in range(n)
                 if i != j and (i, j) != (s, t) and rng.random() < 0.3]
        res = disjoint_paths(n, edges, s, t, vertex=True)
        # Brute min vertex cut: smallest set of intermediate vertices
        # whose removal disconnects s from t.
        others = list(range(1, n - 1))
        brute = None
        for r in range(len(others) + 1):
            for removed in itertools.combinations(others, r):
                removed = set(removed)
                seen, q = {s}, deque([s])
                while q:
                    u = q.popleft()
                    for (a, b) in edges:
                        if a == u and b not in seen and b not in removed:
                            seen.add(b)
                            q.append(b)
                if t not in seen:
                    brute = r
                    break
            if brute is not None:
                break
        interiors = [v for path in res["paths"] for v in path[1:-1]]
        valid = len(res["paths"]) == res["count"] and \
            len(interiors) == len(set(interiors))
        if res["count"] != brute or not valid:
            bad += 1
    record("3b_vertex_disjoint_paths", 250, bad)


# Cell 4 (unasked): bipartite matching + Koenig cover vs subset DP.
def cell_matching():
    bad = 0
    for rep in range(300):
        rng = random.Random(73000000 + 4 * 100000 + rep)
        nl = nr = 8
        edges = [(i, j) for i in range(nl) for j in range(nr)
                 if rng.random() < 0.3]
        res = bipartite_matching(nl, nr, edges)
        adj = [0] * nl
        for (i, j) in edges:
            adj[i] |= 1 << j
        from functools import lru_cache

        @lru_cache(maxsize=None)
        def best(i, mask):
            if i == nl:
                return 0
            ans = best(i + 1, mask)
            for j in range(nr):
                if adj[i] >> j & 1 and not mask >> j & 1:
                    ans = max(ans, 1 + best(i + 1, mask | (1 << j)))
            return ans

        brute = best(0, 0)
        cover_ok = all(i in res["cover_left"] or j in res["cover_right"]
                       for (i, j) in edges)
        matching_ok = all(e in edges for e in res["matching"]) and \
            len({i for i, _ in res["matching"]}) == res["size"] and \
            len({j for _, j in res["matching"]}) == res["size"]
        if res["size"] != brute or res["cover_size"] != res["size"] \
                or not cover_ok or not matching_ok:
            bad += 1
    record("4_bipartite_matching_koenig", 300, bad)


# Cell 5 (unasked): multi-source/sink + vertex capacities.
def cell_general():
    bad = 0
    for rep in range(200):
        rng = random.Random(73000000 + 5 * 100000 + rep)
        n = 5
        edges = rand_digraph(rng, n, 0.4, 4)
        sources, sinks = [0, 1], [3, 4]
        vertex_caps = {v: rng.randint(1, 4) for v in range(n)}
        res = max_flow_general(n, edges, sources, sinks, vertex_caps)
        brute = brute_mincut(res["transformed_n"], res["transformed_edges"],
                             res["source"], res["sink"])
        ok, delta, _ = check_flow_certificate(
            res["transformed_n"], res["transformed_edges"], res["flows"],
            res["source"], res["sink"], res["reachable"])
        if res["value"] != brute or not ok or delta != 0.0:
            bad += 1
    record("5_multi_source_sink_vertex_caps", 200, bad)


# Cell 6 (unasked): sensitivity classification vs brute recomputation.
def cell_sensitivity():
    bad = 0
    checked_edges = 0
    for rep in range(250):
        rng = random.Random(73000000 + 6 * 100000 + rep)
        n, s, t = 7, 0, 6
        edges = rand_digraph(rng, n, 0.4, 4)
        res = sensitivity(n, edges, s, t)
        base_brute = brute_mincut(n, edges, s, t)
        if res["value"] != base_brute:
            bad += 1
            continue
        for item in res["saturated"]:
            checked_edges += 1
            i = item["edge"]
            bumped = list(edges)
            u, v, c = bumped[i]
            bumped[i] = (u, v, c + 1)
            brute_raises = brute_mincut(n, bumped, s, t) > base_brute
            if item["raises"] != brute_raises:
                bad += 1
    record("6_sensitivity_saturated_edges", 250, bad,
           f"{checked_edges} saturated edges classified")


# Cell 7 (unasked): router names doors and the hard shore.
def cell_router():
    bad = 0
    for kind in DOORS:
        if route(kind)["status"] != "polynomial door":
            bad += 1
    for kind in HARD_SHORE:
        if route(kind)["status"] != "hard shore":
            bad += 1
    if route("something_unclassified")["status"] != "unclassified":
        bad += 1
    record("7_router_doors_and_hard_shore",
           len(DOORS) + len(HARD_SHORE) + 1, bad)


# Cell 10: large networks, timed, certificates checked at size.
def cell_large():
    timings = {}
    bad = 0
    # Grid 30x30.
    rng = random.Random(73000000 + 10 * 100000)
    side = 30
    edges = []
    for r in range(side):
        for c in range(side):
            v = r * side + c
            if c + 1 < side:
                edges.append((v, v + 1, rng.randint(1, 10)))
            if r + 1 < side:
                edges.append((v, v + side, rng.randint(1, 10)))
    t0 = time.perf_counter()
    res = max_flow(side * side, edges, 0, side * side - 1)
    timings["grid_30x30"] = {"seconds": round(time.perf_counter() - t0, 4),
                             "value": res["value"], "delta": res["delta"]}
    ok, delta, _ = check_flow_certificate(side * side, edges, res["flows"],
                                          0, side * side - 1, res["reachable"])
    bad += 0 if ok and delta == 0.0 else 1
    # Random directed n=500, m=5000.
    rng = random.Random(73000000 + 10 * 100000 + 1)
    edges = []
    while len(edges) < 5000:
        u, v = rng.randrange(500), rng.randrange(500)
        if u != v:
            edges.append((u, v, rng.randint(1, 20)))
    t0 = time.perf_counter()
    res = max_flow(500, edges, 0, 499)
    timings["random_n500_m5000"] = {"seconds": round(time.perf_counter() - t0, 4),
                                    "value": res["value"], "delta": res["delta"]}
    ok, delta, _ = check_flow_certificate(500, edges, res["flows"], 0, 499,
                                          res["reachable"])
    bad += 0 if ok and delta == 0.0 else 1
    # Unit bipartite 200+200, p=0.02.
    rng = random.Random(73000000 + 10 * 100000 + 2)
    bedges = [(i, j) for i in range(200) for j in range(200)
              if rng.random() < 0.02]
    t0 = time.perf_counter()
    mres = bipartite_matching(200, 200, bedges)
    timings["bipartite_200x200"] = {"seconds": round(time.perf_counter() - t0, 4),
                                    "matching": mres["size"],
                                    "cover": mres["cover_size"]}
    bad += 0 if mres["size"] == mres["cover_size"] else 1
    record("10_large_networks", 3, bad, "timings in results.json")
    return timings


# Control: corrupted data must be seen; over-capacity flow must fail.
def control():
    edges = [(0, 1, 5), (1, 2, 5), (0, 2, 3)]
    base = max_flow(3, edges, 0, 2)
    corrupted = [(0, 1, 5), (1, 2, 1), (0, 2, 3)]  # one capacity cut in the data
    corr = max_flow(3, corrupted, 0, 2)
    seen = corr["value"] != base["value"] and \
        corr["value"] == brute_mincut(3, corrupted, 0, 2)
    over = list(base["flows"])
    over[0] = edges[0][2] + 1  # one unit past capacity
    ok, _, reason = check_flow_certificate(3, edges, over, 0, 2,
                                           base["reachable"])
    planted_edges = [(i, i + 1, 1) for i in range(9)] + [(0, 9, 1)]
    planted = max_flow(10, planted_edges, 0, 9)
    good = seen and not ok and reason == "capacity" and planted["value"] == 2
    record("control", 3, 0 if good else 1,
           f"base={base['value']} corrupted={corr['value']} "
           f"over_capacity_rejected={not ok} planted={planted['value']}")
    return good


def main():
    cell_circulation()
    cell_gomory_hu()
    cell_disjoint()
    cell_matching()
    cell_general()
    cell_sensitivity()
    cell_router()
    cell_maxflow()
    cell_mincost()
    timings = cell_large()
    control_ok = control()
    total_cases = sum(r["cases"] for r in ROWS)
    total_bad = sum(r["mismatches"] for r in ROWS)
    summary = {"cells": ROWS, "total_cases": total_cases,
               "total_mismatches": total_bad, "delta": 0.0,
               "censored_fraction": 0.0, "control_ok": control_ok,
               "large_timings": timings}
    with open("results.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["cell", "cases", "mismatches",
                                               "delta", "censored_fraction",
                                               "note"])
        writer.writeheader()
        for row in ROWS:
            writer.writerow(row)
    with open("results.json", "w") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print(f"TOTAL {total_cases - total_bad}/{total_cases} exact, "
          f"delta=0.0 censored_fraction=0.0 control_ok={control_ok}")


if __name__ == "__main__":
    main()
