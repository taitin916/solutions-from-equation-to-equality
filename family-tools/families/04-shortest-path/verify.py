#!/usr/bin/env python3
"""Witness for the shortest-path family tool. Every number in the
report comes from here. References are written independently of the
tool: Floyd-Warshall, and brute-force enumeration of simple paths."""
import csv
import json
import math
import random
import statistics
import time
from pathlib import Path

from shortest_path import Graph, verify_certificate, INF

HERE = Path(__file__).parent
cells = []


def record(name, checked, mismatches, censored=0, detail=""):
    cells.append({"cell": name, "checked": checked,
                  "mismatches": mismatches, "censored": censored,
                  "delta": mismatches / checked if checked else None,
                  "censored_fraction": censored / checked if checked else None,
                  "detail": detail})
    print(f"{name}: checked={checked} mismatches={mismatches} "
          f"censored={censored} {detail}")


# ------------------------------------------------------------ references
def ref_floyd(n, edges):
    d = [[INF] * n for _ in range(n)]
    for i in range(n):
        d[i][i] = 0
    for (u, v, w) in edges:
        d[u][v] = min(d[u][v], w)
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if d[i][k] + d[k][j] < d[i][j]:
                    d[i][j] = d[i][k] + d[k][j]
    for i in range(n):
        if d[i][i] < 0:
            for a in range(n):
                for b in range(n):
                    if d[a][i] < INF and d[i][b] < INF:
                        d[a][b] = -INF
    return d


def brute_paths(n, edges, s, t):
    adj = [[] for _ in range(n)]
    for (u, v, w) in edges:
        adj[u].append((v, w))
    out = []

    def dfs(u, path, cost):
        if u == t:
            out.append((cost, list(path)))
            return
        for (v, w) in adj[u]:
            if v not in path:
                dfs(v, path + [v], cost + w)

    if s == t:
        return [(0, [s])]
    dfs(s, [s], 0)
    return sorted(out)


def stored(edges, directed):
    if directed:
        return list(edges)
    return list(edges) + [(v, u, w) for (u, v, w) in edges if u != v]


def rand_edges(rng, n, p, wlo, whi, directed=True, dag=False, potential=False):
    pot = [rng.randint(0, 10) for _ in range(n)] if potential else None
    edges = []
    for u in range(n):
        for v in range(n):
            if u == v or (dag and u >= v) or (not directed and u > v):
                continue
            if rng.random() < p:
                w = rng.randint(wlo, whi)
                if potential:
                    w = w + pot[u] - pot[v]
                edges.append((u, v, w))
    return edges


def close(a, b):
    return a == b or (a != INF and a != -INF and b != INF and b != -INF
                      and abs(a - b) < 1e-9)


# ------------------------------------------------- cell 1+16: router doors
def cell_router():
    checked = mism = 0
    routes = {}
    families = [
        ("unweighted", dict(wlo=1, whi=1)),
        ("zero_one", dict(wlo=0, whi=1)),
        ("small_integer", dict(wlo=0, whi=4)),
        ("nonnegative", dict(wlo=1, whi=30)),
        ("dag_negative", dict(wlo=-5, whi=9, dag=True)),
        ("negative_potential", dict(wlo=0, whi=9, potential=True)),
    ]
    for fi, (fam, kw) in enumerate(families):
        for rep in range(40):
            rng = random.Random(73000000 + 100000 + fi * 1000 + rep)
            n = rng.randint(5, 11)
            directed = rep % 3 != 0
            if kw.get("dag"):
                directed = True
            edges = rand_edges(rng, n, 0.35, directed=directed, **kw)
            g = Graph(n, edges, directed=directed)
            s = rng.randrange(n)
            r = g.single_source(s)
            routes[r["algorithm"]] = routes.get(r["algorithm"], 0) + 1
            ref = ref_floyd(n, stored(edges, directed))[s]
            checked += 1
            if not all(close(a, b) for a, b in zip(r["dist"], ref)):
                mism += 1
    record("router_single_source", checked, mism, detail=f"routes={routes}")


# ------------------------------------------------------- cell 2: certificate
def cell_certificate():
    checked = mism = caught = 0
    for rep in range(200):
        rng = random.Random(73000000 + 200000 + rep)
        n = rng.randint(6, 12)
        edges = (rand_edges(rng, n, 0.4, -5, 9, dag=True) if rep % 2 == 0
                 else rand_edges(rng, n, 0.4, 0, 9))
        # guarantee a path 0 -> n-1
        edges += [(i, i + 1, rng.randint(1, 5)) for i in range(n - 1)]
        g = Graph(n, edges, directed=True)
        r = g.single_source(0)
        path = g.path_from(r, n - 1)
        cert = verify_certificate(g, 0, r["dist"], t=n - 1, path=path)
        checked += 1
        if not cert["ok"] or cert["delta_cert"] != 0:
            mism += 1
        bad = list(r["dist"])
        bad[path[-2]] -= 1          # corrupt one label in the data itself
        if not verify_certificate(g, 0, bad, t=n - 1, path=path)["ok"]:
            caught += 1
    record("certificate", checked, mism,
           detail=f"corrupted_label_caught={caught}/{checked}")


# ---------------------------------------------------- cell 3: negative cycle
def cell_negative_cycle():
    checked = mism = 0
    for rep in range(200):
        rng = random.Random(73000000 + 300000 + rep)
        n = 9
        edges = rand_edges(rng, 5, 0.4, 1, 9)          # component A: 0..4
        # component B: 5..8 with a negative cycle 5->6->7->5 (cost -2)
        edges += [(5, 6, 1), (6, 7, 1), (7, 5, -4), (7, 8, 2)]
        reachable = rep % 2 == 0
        if reachable:
            edges.append((0, 5, 3))
        g = Graph(n, edges, directed=True)
        r = g.single_source(0)
        ref = ref_floyd(n, edges)[0]
        nc = g.negative_cycle(0)
        ok = all(close(a, b) for a, b in zip(r["dist"], ref))
        if reachable:
            cyc = nc["cycle"]
            wmap = {(u, v): w for (u, v, w) in edges}
            cyc_cost = sum(wmap[(a, b)] for a, b in
                           zip(cyc, cyc[1:] + cyc[:1])) if cyc else 0
            ok = ok and cyc is not None and cyc_cost < 0
            ok = ok and nc["neg_inf"] == {5, 6, 7, 8}
        else:
            ok = ok and nc["cycle"] is None and nc["neg_inf"] == set()
            ok = ok and all(d > -INF for d in r["dist"])
        checked += 1
        mism += 0 if ok else 1
    record("negative_cycle", checked, mism)


# ------------------------------------------- cells 4-5: count / lexicographic
def cell_count_lex():
    checked = mism = 0
    for rep in range(220):
        rng = random.Random(73000000 + 400000 + rep)
        n = rng.randint(5, 9)
        edges = rand_edges(rng, n, 0.4, 1, 4)
        g = Graph(n, edges, directed=True)
        s, t = 0, n - 1
        paths = brute_paths(n, edges, s, t)
        if paths:
            best = paths[0][0]
            want_count = sum(1 for c, _ in paths if c == best)
            want_lex = min(p for c, p in paths if c == best)
        else:
            want_count, want_lex = 0, None
        ok = (g.count_shortest(s, t) == want_count
              and g.lexicographically_smallest(s, t) == want_lex)
        checked += 1
        mism += 0 if ok else 1
    # zero-cost tight cycle: infinitely many shortest walks
    g = Graph(4, [(0, 1, 1), (1, 2, 0), (2, 1, 0), (2, 3, 1), (1, 3, 1)])
    zero_ok = g.count_shortest(0, 3) == INF
    record("count_and_lexicographic", checked, mism,
           detail=f"zero_cycle_count_inf={zero_ok}")


# --------------------------------------------------------- cell 6: k shortest
def cell_k():
    checked = mism = 0
    for rep in range(220):
        rng = random.Random(73000000 + 600000 + rep)
        n = rng.randint(6, 10)
        edges = rand_edges(rng, n, 0.45, 1, 9)
        g = Graph(n, edges, directed=True)
        want = [c for c, _ in brute_paths(n, edges, 0, n - 1)][:5]
        got = g.k_shortest(0, n - 1, 5)
        ok = [c for c, _ in got] == want and \
            len({tuple(p) for _, p in got}) == len(got)
        checked += 1
        mism += 0 if ok else 1
    record("k_shortest_yen", checked, mism)


# ------------------------------------------------------- cell 7: replacement
def cell_replacement():
    checked = mism = 0
    for rep in range(220):
        rng = random.Random(73000000 + 700000 + rep)
        n = rng.randint(6, 10)
        edges = rand_edges(rng, n, 0.45, 1, 9)
        g = Graph(n, edges, directed=True)
        rows = g.replacement_paths(0, n - 1)
        ok = True
        for row in rows:
            a, b = row["edge"]
            rest = [(u, v, w) for (u, v, w) in edges
                    if not (u == a and v == b and w == row["weight"])]
            paths = brute_paths(n, rest, 0, n - 1)
            want = paths[0][0] if paths else INF
            if row["replacement_dist"] != want or row["slack"] != 0:
                ok = False
        checked += 1
        mism += 0 if ok else 1
    record("replacement_and_slack", checked, mism)


# ---------------------------------------------------------- cell 8: disjoint
def cell_disjoint():
    checked = mism = 0
    for rep in range(220):
        rng = random.Random(73000000 + 800000 + rep)
        n = rng.randint(6, 9)
        edges = rand_edges(rng, n, 0.5, 1, 9)
        g = Graph(n, edges, directed=True)
        paths = brute_paths(n, edges, 0, n - 1)
        want = INF
        for i, (c1, p1) in enumerate(paths):
            e1 = set(zip(p1, p1[1:]))
            for c2, p2 in paths[i:]:
                if not e1 & set(zip(p2, p2[1:])):
                    want = min(want, c1 + c2)
        got = g.disjoint_pair(0, n - 1)
        got_total = got[0] if got else INF
        ok = got_total == want
        if got:
            e1 = set(zip(got[1], got[1][1:]))
            e2 = set(zip(got[2], got[2][1:]))
            ok = ok and not e1 & e2
        checked += 1
        mism += 0 if ok else 1
    record("disjoint_pair_suurballe", checked, mism)


# --------------------------------------------------- cell 9: widest / minimax
def cell_widest():
    checked = mism = 0
    for rep in range(220):
        rng = random.Random(73000000 + 900000 + rep)
        n = rng.randint(6, 10)
        edges = rand_edges(rng, n, 0.45, 1, 20)
        g = Graph(n, edges, directed=True)
        wmap = {(u, v): w for (u, v, w) in edges}
        paths = brute_paths(n, edges, 0, n - 1)
        if paths:
            want_wide = max(min(wmap[e] for e in zip(p, p[1:]))
                            for _, p in paths)
            want_mm = min((max(wmap[e] for e in zip(p, p[1:])), c)
                          for c, p in paths)
        else:
            want_wide, want_mm = None, (None, INF)
        wide = g.widest_path(0, n - 1)
        mm = g.minimax_path(0, n - 1)
        ok = (wide["bottleneck"] == want_wide
              and mm["max_edge"] == want_mm[0] and mm["dist"] == want_mm[1])
        checked += 1
        mism += 0 if ok else 1
    record("widest_and_minimax", checked, mism)


# ------------------------------------------------------- cell 10: multi-source
def cell_multi():
    checked = mism = 0
    for rep in range(220):
        rng = random.Random(73000000 + 1000000 + rep)
        n = rng.randint(6, 11)
        edges = rand_edges(rng, n, 0.4, 1, 9)
        g = Graph(n, edges, directed=True)
        sources = rng.sample(range(n), 3)
        ref = ref_floyd(n, edges)
        want = [min(ref[s][v] for s in sources) for v in range(n)]
        got = g.multi_source(sources)
        ok = all(close(a, b) for a, b in zip(got["dist"], want))
        checked += 1
        mism += 0 if ok else 1
    record("multi_source", checked, mism)


# ---------------------------------------------------------- cell 11: all pairs
def cell_all_pairs():
    checked = mism = 0
    methods = {}
    for rep in range(210):
        rng = random.Random(73000000 + 1100000 + rep)
        n = rng.randint(5, 10)
        kind = rep % 3
        if kind == 0:
            edges = rand_edges(rng, n, 0.4, 1, 1)
        elif kind == 1:
            edges = rand_edges(rng, n, 0.85, 1, 20)
        else:
            edges = rand_edges(rng, n, 0.35, 0, 9, potential=True)
        g = Graph(n, edges, directed=True)
        out = g.all_pairs()
        methods[out["algorithm"]] = methods.get(out["algorithm"], 0) + 1
        ref = ref_floyd(n, edges)
        ok = all(close(out["dist"][i][j], ref[i][j])
                 for i in range(n) for j in range(n))
        # also force the other exact doors on the same instance
        for m in ("johnson", "floyd_warshall"):
            alt = g.all_pairs(method=m)["dist"]
            ok = ok and all(close(alt[i][j], ref[i][j])
                            for i in range(n) for j in range(n))
        checked += 1
        mism += 0 if ok else 1
    record("all_pairs", checked, mism, detail=f"chosen={methods}")


# ------------------------------------------------------------- cell 12: Pareto
def cell_pareto():
    checked = mism = cens = 0
    for rep in range(220):
        rng = random.Random(73000000 + 1200000 + rep)
        n = rng.randint(6, 9)
        edges = rand_edges(rng, n, 0.45, 1, 9)
        second = {(u, v): rng.randint(0, 9) for (u, v, _) in edges}
        g = Graph(n, edges, directed=True)
        got, censored = g.pareto_paths(0, n - 1, second)
        cens += 1 if censored else 0
        pts = set()
        for c, p in brute_paths(n, edges, 0, n - 1):
            pts.add((c, sum(second[e] for e in zip(p, p[1:]))))
        want = {(a, b) for (a, b) in pts
                if not any(x <= a and y <= b and (x, y) != (a, b)
                           for (x, y) in pts)}
        ok = {(a, b) for a, b, _ in got} == want
        checked += 1
        mism += 0 if ok else 1
    record("pareto_bicriteria", checked, mism, censored=cens)


# -------------------------------------------------------- cell 13: constrained
def cell_constrained():
    checked = mism = 0
    for rep in range(220):
        rng = random.Random(73000000 + 1300000 + rep)
        n = rng.randint(6, 10)
        edges = rand_edges(rng, n, 0.45, 1, 9)
        resource = {(u, v): rng.randint(0, 3) for (u, v, _) in edges}
        budget = 6
        g = Graph(n, edges, directed=True)
        got = g.constrained_shortest(0, n - 1, resource, budget)
        feas = [c for c, p in brute_paths(n, edges, 0, n - 1)
                if sum(resource[e] for e in zip(p, p[1:])) <= budget]
        want = min(feas) if feas else INF
        ok = got["dist"] == want and \
            (got["path"] is None or got["resource_used"] <= budget)
        checked += 1
        mism += 0 if ok else 1
    record("constrained_shortest", checked, mism)


# ------------------------------------------------------------ cell 14: longest
def cell_longest():
    checked = mism = 0
    for rep in range(220):
        rng = random.Random(73000000 + 1400000 + rep)
        n = rng.randint(5, 9)
        dag_edges = rand_edges(rng, n, 0.45, -3, 9, dag=True)
        g = Graph(n, dag_edges, directed=True)
        paths = brute_paths(n, dag_edges, 0, n - 1)
        want = max((c for c, _ in paths), default=-INF)
        got = g.longest_path_dag(0, n - 1)["dist"]
        edges = rand_edges(rng, n, 0.45, 1, 9)
        g2 = Graph(n, edges, directed=True)
        paths2 = brute_paths(n, edges, 0, n - 1)
        want2 = max((c for c, _ in paths2), default=-INF)
        got2 = g2.longest_simple_path(0, n - 1)["dist"]
        ok = close(got, want) and close(got2, want2)
        checked += 1
        mism += 0 if ok else 1
    record("longest_dag_and_simple", checked, mism)


# ---------------------------------------------- cell 15: A* / bidirectional
def cell_point_to_point():
    checked = mism = 0
    for rep in range(220):
        rng = random.Random(73000000 + 1500000 + rep)
        n = rng.randint(8, 14)
        pts = [(rng.random(), rng.random()) for _ in range(n)]
        edges = []
        for u in range(n):
            for v in range(n):
                if u != v and rng.random() < 0.3:
                    d = math.dist(pts[u], pts[v])
                    edges.append((u, v, d * rng.uniform(1.0, 1.5)))
        g = Graph(n, edges, directed=True)
        ref = ref_floyd(n, edges)[0][n - 1]
        bi = g.bidirectional(0, n - 1)
        ast = g.astar(0, n - 1, lambda v: math.dist(pts[v], pts[n - 1]))
        ok = close(bi["dist"], ref) and close(ast["dist"], ref)
        checked += 1
        mism += 0 if ok else 1
    record("astar_and_bidirectional", checked, mism)


# ---------------------------------------------------------- performance cells
def perf():
    out = {}
    # P3: grid bidirectional settled ratio
    N = 201
    edges = []
    for x in range(N):
        for y in range(N):
            if x + 1 < N:
                edges.append((x * N + y, (x + 1) * N + y, 1))
            if y + 1 < N:
                edges.append((x * N + y, x * N + y + 1, 1))
    g = Graph(N * N, edges, directed=False)
    s, t = 100 * N + 20, 100 * N + 180
    uni = g._dijkstra(s, target=t)
    bi = g.bidirectional(s, t)
    out["grid"] = {"uni_settled": uni[3], "bi_settled": bi["settled"],
                   "ratio": bi["settled"] / uni[3], "dist": bi["dist"]}
    print("P3 grid", out["grid"])

    # P4: geometric A* settled ratio
    ratios = []
    for rep in range(20):
        rng = random.Random(74000000 + rep)
        n = 5000
        pts = [(rng.random(), rng.random()) for _ in range(n)]
        # connect each node to its 8 nearest by a coarse grid bucket
        cell = 0.05
        buckets = {}
        for i, (x, y) in enumerate(pts):
            buckets.setdefault((int(x / cell), int(y / cell)), []).append(i)
        edges = []
        for i, (x, y) in enumerate(pts):
            cand = []
            cx, cy = int(x / cell), int(y / cell)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    cand += buckets.get((cx + dx, cy + dy), [])
            cand.sort(key=lambda j: math.dist(pts[i], pts[j]))
            for j in cand[1:9]:
                edges.append((i, j, math.dist(pts[i], pts[j])))
        g = Graph(n, edges, directed=False)
        s = min(range(n), key=lambda i: pts[i][0] + pts[i][1])
        t = max(range(n), key=lambda i: pts[i][0] + pts[i][1])
        uni = g._dijkstra(s, target=t)
        ast = g.astar(s, t, lambda v: math.dist(pts[v], pts[t]))
        assert close(uni[0][t], ast["dist"])
        ratios.append(ast["settled"] / uni[3])
    out["astar"] = {"median_ratio": statistics.median(ratios),
                    "ratios": ratios}
    print("P4 astar median ratio", out["astar"]["median_ratio"])

    # P5: all-pairs crossover
    def timed(fn, reps=5):
        ts = []
        for _ in range(reps):
            t0 = time.perf_counter(); fn(); ts.append(time.perf_counter() - t0)
        return statistics.median(ts)

    rng = random.Random(75000000)
    n = 150
    sparse = [(u, v, rng.randint(1, 20)) for u in range(n) for v in range(n)
              if u != v and rng.random() < 600 / (n * n)]
    dense = [(u, v, rng.randint(1, 20)) for u in range(n) for v in range(n)
             if u != v and rng.random() < 0.5]
    gs, gd = Graph(n, sparse), Graph(n, dense)
    out["all_pairs"] = {
        "sparse_m": len(sparse), "dense_m": len(dense),
        "sparse_johnson_s": timed(lambda: gs.all_pairs("johnson")),
        "sparse_floyd_s": timed(lambda: gs.all_pairs("floyd_warshall")),
        "dense_johnson_s": timed(lambda: gd.all_pairs("johnson")),
        "dense_floyd_s": timed(lambda: gd.all_pairs("floyd_warshall")),
    }
    print("P5 all-pairs", out["all_pairs"])

    # P6: 0-1 BFS vs heap
    rng = random.Random(76000000)
    n, m = 20000, 80000
    edges = [(rng.randrange(n), rng.randrange(n), rng.randint(0, 1))
             for _ in range(m)]
    edges = [(u, v, w) for (u, v, w) in edges if u != v]
    g = Graph(n, edges, directed=True)
    out["zero_one"] = {
        "m": len(edges),
        "zero_one_bfs_s": timed(lambda: g.single_source(0, route="zero_one_bfs")),
        "dijkstra_s": timed(lambda: g.single_source(0, route="dijkstra")),
    }
    print("P6 zero-one", out["zero_one"])

    # cell 17: large sparse
    rng = random.Random(77000000)
    n, m = 50000, 200000
    edges = [(rng.randrange(n), rng.randrange(n), rng.randint(1, 100))
             for _ in range(m)]
    edges = [(u, v, w) for (u, v, w) in edges if u != v]
    edges += [(i, i + 1, 1) for i in range(n - 1)]
    g = Graph(n, edges, directed=True)
    t0 = time.perf_counter()
    r = g.single_source(0)
    dt = time.perf_counter() - t0
    cert = verify_certificate(g, 0, r["dist"], t=n - 1,
                              path=g.path_from(r, n - 1))
    out["large_sparse"] = {"n": n, "m": len(edges), "seconds": dt,
                           "algorithm": r["algorithm"],
                           "settled": r["settled"],
                           "dist_last": r["dist"][n - 1],
                           "certificate_ok": cert["ok"],
                           "delta_cert": cert["delta_cert"]}
    print("large sparse", out["large_sparse"])
    return out


def main():
    cell_router()
    cell_certificate()
    cell_negative_cycle()
    cell_count_lex()
    cell_k()
    cell_replacement()
    cell_disjoint()
    cell_widest()
    cell_multi()
    cell_all_pairs()
    cell_pareto()
    cell_constrained()
    cell_longest()
    cell_point_to_point()
    perf_out = perf()
    summary = {"cells": cells, "performance": perf_out,
               "total_checked": sum(c["checked"] for c in cells),
               "total_mismatches": sum(c["mismatches"] for c in cells),
               "total_censored": sum(c["censored"] for c in cells)}
    (HERE / "results.json").write_text(
        json.dumps(summary, indent=2, default=str), encoding="utf-8")
    with open(HERE / "results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["cell", "checked", "mismatches",
                                          "censored", "delta",
                                          "censored_fraction", "detail"])
        w.writeheader()
        w.writerows(cells)
    print(json.dumps({k: summary[k] for k in
                      ("total_checked", "total_mismatches", "total_censored")}))


if __name__ == "__main__":
    main()
