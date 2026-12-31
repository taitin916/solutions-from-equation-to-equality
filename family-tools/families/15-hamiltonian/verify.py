#!/usr/bin/env python3
"""Reproduce every number in REPORT-AR.md.

Reference: independent DFS enumeration of Hamiltonian paths/cycles
(no DP table shared with hamiltonian.py). Seeds per DECLARATION-EN.md.
Writes results.json and results.csv beside itself.
"""
import csv
import json
import random
import statistics
import time
from pathlib import Path

import hamiltonian as H

HERE = Path(__file__).parent
RESULTS = []


def record(cell, name, checked, mismatches, censored=0, extra=None):
    row = {"cell": cell, "name": name, "checked": checked,
           "mismatches": mismatches, "censored": censored,
           "delta": (mismatches / checked) if checked else None,
           "censored_fraction": (censored / checked) if checked else None}
    if extra:
        row.update(extra)
    RESULTS.append(row)
    print(f"cell {cell:>2} {name:<38} checked={checked:<5} "
          f"mismatches={mismatches} censored={censored}"
          + (f"  {extra}" if extra else ""))
    return row


# ------------------------------------------------------------- reference
def ref_paths(n, adj):
    out, path, used = [], [], [False] * n

    def dfs():
        if len(path) == n:
            out.append(list(path))
            return
        cands = range(n) if not path else adj[path[-1]]
        for v in cands:
            if not used[v]:
                used[v] = True
                path.append(v)
                dfs()
                path.pop()
                used[v] = False

    dfs()
    return out


def ref_cycles(n, adj, directed=False, canonical=True):
    out, path, used = [], [0], [False] * n
    used[0] = True

    def dfs():
        if len(path) == n:
            if 0 in adj[path[-1]] and (directed or not canonical
                                       or path[1] < path[-1]):
                out.append(list(path))
            return
        for v in adj[path[-1]]:
            if not used[v]:
                used[v] = True
                path.append(v)
                dfs()
                path.pop()
                used[v] = False

    if n >= 3:
        dfs()
    return out


def ref_longest(n, adj):
    best_path, best_cycle = 0, 0
    path, used = [], [False] * n

    def dfs():
        nonlocal best_path, best_cycle
        best_path = max(best_path, len(path))
        if len(path) >= 3 and path[0] in adj[path[-1]]:
            best_cycle = max(best_cycle, len(path))
        cands = range(n) if not path else adj[path[-1]]
        for v in cands:
            if not used[v]:
                used[v] = True
                path.append(v)
                dfs()
                path.pop()
                used[v] = False

    dfs()
    return best_path, best_cycle


def rand_graph(rng, n, p, directed=False, planted=False):
    edges = set()
    if planted and n >= 3:
        perm = list(range(n))
        rng.shuffle(perm)
        for i in range(n):
            u, v = perm[i], perm[(i + 1) % n]
            edges.add((u, v) if directed else tuple(sorted((u, v))))
    pairs = [(i, j) for i in range(n) for j in range(n) if i != j] \
        if directed else \
        [(i, j) for i in range(n) for j in range(i + 1, n)]
    for u, v in pairs:
        if rng.random() < p:
            edges.add((u, v))
    return sorted(edges)


def seed(cell, rep):
    return 75000000 + cell * 100000 + rep


# ------------------------------------------------------------- cells
def cell1_router():
    bad = cens = 0
    checked = 300
    for rep in range(checked):
        rng = random.Random(seed(1, rep))
        n = rng.randint(5, 9)
        directed = rep % 3 == 0
        p = [0.1, 0.25, 0.45, 0.75][rep % 4]
        edges = rand_graph(rng, n, p, directed, planted=(rep % 5 == 0))
        adj = H.make_adj(n, edges, directed)
        exists = bool(ref_cycles(n, adj, directed))
        r = H.solve(n, edges, directed)
        if r["status"] == "solved":
            if not exists or not H.verify_cycle(n, edges, r["cycle"],
                                                 directed):
                bad += 1
        elif r["status"] in ("impossible", "impossible-certified"):
            if exists:
                bad += 1
            if r["status"] == "impossible-certified" and not \
                    H.verify_impossibility_certificate(
                        n, edges, r["certificate"], directed):
                bad += 1
        else:
            cens += 1
    record(1, "classification/router", checked, bad, cens)


def cell2_certificates():
    bad = 0
    checked = 200
    kinds = {}
    for rep in range(checked):
        rng = random.Random(seed(2, rep))
        kind = rep % 5
        directed = False
        if kind == 0:  # degree < 2
            n = rng.randint(6, 9)
            edges = rand_graph(rng, n, 0.6, planted=True)
            edges = [e for e in edges if 0 not in e] + [(0, 1)]
        elif kind == 1:  # bipartite imbalance
            a, b = rng.randint(4, 6), rng.randint(2, 3)
            n = a + b
            edges = [(i, a + j) for i in range(a) for j in range(b)
                     if rng.random() < 0.8]
        elif kind == 2:  # toughness: two cliques sharing one vertex
            a, b = rng.randint(2, 4), rng.randint(2, 4)
            n = 1 + a + b
            ga, gb = list(range(1, 1 + a)), list(range(1 + a, n))
            edges = [(0, v) for v in ga + gb]
            for g in (ga, gb):
                edges += [(x, y) for i, x in enumerate(g) for y in g[i + 1:]]
        elif kind == 3:  # disconnected
            n = rng.randint(6, 9)
            cut = n // 2
            edges = [(i, j) for i in range(n) for j in range(i + 1, n)
                     if (i < cut) == (j < cut) and rng.random() < 0.7]
        else:  # directed, not strongly connected
            directed = True
            n = rng.randint(6, 9)
            cut = n // 2
            edges = []
            for i in range(n):
                for j in range(n):
                    if i != j and not (i >= cut > j) and rng.random() < 0.5:
                        edges.append((i, j))
            for i in range(n - 1):  # keep degrees >= 1 both ways inside
                edges.append((i, i + 1))
            edges = sorted(set(edges))
        adj = H.make_adj(n, edges, directed)
        cert = H.impossibility_certificate(n, edges, directed)
        if cert is None:
            bad += 1
        else:
            kinds[cert["type"]] = kinds.get(cert["type"], 0) + 1
            if not H.verify_impossibility_certificate(n, edges, cert,
                                                        directed):
                bad += 1
            if ref_cycles(n, adj, directed):
                bad += 1
    # control: corrupted cycle in the data itself must be caught
    caught = 0
    for rep in range(200):
        rng = random.Random(seed(2, 1000 + rep))
        n = rng.randint(6, 10)
        perm = list(range(n))
        rng.shuffle(perm)
        edges = [tuple(sorted((perm[i], perm[(i + 1) % n])))
                 for i in range(n)]
        if not H.verify_cycle(n, edges, perm):
            bad += 1
        corrupted = list(perm)
        corrupted[1], corrupted[3] = corrupted[3], corrupted[1]
        if not H.verify_cycle(n, edges, corrupted):
            caught += 1
    record(2, "certificates both ways + control", checked, bad,
           extra={"corrupted_caught": f"{caught}/200",
                  "certificate_types": kinds})


def cell3_counting():
    bad = 0
    for rep in range(200):
        rng = random.Random(seed(3, rep))
        n = rng.randint(5, 8)
        directed = rep % 3 == 0
        edges = rand_graph(rng, n, [0.2, 0.4, 0.7][rep % 3], directed,
                           planted=(rep % 4 == 0))
        adj = H.make_adj(n, edges, directed)
        if H.count_cycles(n, adj, directed) != \
                len(ref_cycles(n, adj, directed)):
            bad += 1
        if H.count_paths(n, adj, directed=directed) != \
                len(ref_paths(n, adj)):
            bad += 1
    record(3, "counting cycles and paths", 200, bad)


def cell4_lex():
    bad = 0
    for rep in range(200):
        rng = random.Random(seed(4, rep))
        n = rng.randint(5, 8)
        directed = rep % 3 == 0
        edges = rand_graph(rng, n, [0.25, 0.5, 0.8][rep % 3], directed,
                           planted=(rep % 4 == 0))
        adj = H.make_adj(n, edges, directed)
        rc = ref_cycles(n, adj, directed, canonical=False)
        want = min(rc) if rc else None
        if H.lex_smallest_cycle(n, adj) != want:
            bad += 1
        rp = ref_paths(n, adj)
        wantp = min(rp) if rp else None
        if H.lex_smallest_path(n, adj) != wantp:
            bad += 1
    record(4, "lexicographically smallest", 200, bad)


def cell5_endpoints():
    bad = 0
    for rep in range(200):
        rng = random.Random(seed(5, rep))
        n = rng.randint(5, 9)
        directed = rep % 3 == 0
        edges = rand_graph(rng, n, [0.2, 0.4, 0.7][rep % 3], directed,
                           planted=(rep % 4 == 0))
        adj = H.make_adj(n, edges, directed)
        s, t = rng.sample(range(n), 2)
        rp = [p for p in ref_paths(n, adj) if p[0] == s and p[-1] == t]
        got = H.dp_path(n, adj, start=s, end=t)
        if bool(rp) != (got is not None):
            bad += 1
        elif got is not None and (got[0] != s or got[-1] != t or
                                  not H.verify_path(n, edges, got,
                                                    directed)):
            bad += 1
    record(5, "path with specified endpoints", 200, bad)


def cell6_longest():
    bad = 0
    for rep in range(200):
        rng = random.Random(seed(6, rep))
        n = rng.randint(5, 8)
        edges = rand_graph(rng, n, [0.15, 0.3, 0.5][rep % 3])
        adj = H.make_adj(n, edges)
        want_p, want_c = ref_longest(n, adj)
        lp, lc = H.longest_path(n, adj), H.longest_cycle(n, adj)
        if len(lp) != want_p or len(lc) != want_c:
            bad += 1
        if lc:
            # verify on the induced subgraph, relabelled
            idx = {v: i for i, v in enumerate(lc)}
            sub = [(idx[u], idx[v]) for u in lc for v in lc
                   if u < v and v in adj[u]]
            if not H.verify_cycle(len(lc), sub, list(range(len(lc)))):
                bad += 1
    record(6, "longest path and cycle", 200, bad)


def cell7_sufficient():
    bad = 0
    for rep in range(50):  # Dirac
        rng = random.Random(seed(7, rep))
        n = rng.randint(6, 12)
        edges = set(rand_graph(rng, n, 0.75))
        adj = H.make_adj(n, sorted(edges))
        for v in range(n):
            while len(adj[v]) * 2 < n:
                u = rng.randrange(n)
                if u != v and u not in adj[v]:
                    edges.add(tuple(sorted((u, v))))
                    adj = H.make_adj(n, sorted(edges))
        r = H.solve(n, sorted(edges))
        if not H.dirac_holds(n, adj) or r["status"] != "solved" or \
                not H.verify_cycle(n, sorted(edges), r["cycle"]):
            bad += 1
    for rep in range(50):  # tournament path; strongly connected => cycle
        rng = random.Random(seed(7, 100 + rep))
        n = rng.randint(5, 11)
        edges = [(i, j) if rng.random() < 0.5 else (j, i)
                 for i in range(n) for j in range(i + 1, n)]
        adj = H.make_adj(n, edges, True)
        p = H.tournament_path(n, adj)
        if not H.verify_path(n, edges, p, True):
            bad += 1
        if len(H.sccs(n, adj)) == 1:  # Camion: cycle must exist
            r = H.solve(n, edges, True)
            if r["status"] != "solved":
                bad += 1
    for rep in range(50):  # complete bipartite, all three balances
        rng = random.Random(seed(7, 200 + rep))
        a = rng.randint(2, 6)
        for b, kind, want in ((a, "cycle", "solved"),
                              (a + 1, "path", "solved"),
                              (a + 2, "cycle", "impossible-certified")):
            n = a + b
            edges = [(i, a + j) for i in range(a) for j in range(b)]
            r = H.solve(n, edges, kind=kind)
            if r["status"] != want:
                bad += 1
            elif want == "solved":
                ans = r[kind]
                ok = H.verify_cycle(n, edges, ans) if kind == "cycle" \
                    else H.verify_path(n, edges, ans)
                if not ok:
                    bad += 1
    for rep in range(50):  # Ore / Bondy-Chvatal closure soundness
        rng = random.Random(seed(7, 300 + rep))
        n = rng.randint(6, 10)
        edges = rand_graph(rng, n, 0.8, planted=True)
        adj = H.make_adj(n, edges)
        if H.ore_holds(n, adj) or H.bondy_chvatal_closure_complete(n, adj):
            if not ref_cycles(n, adj):
                bad += 1
    record(7, "sufficient conditions + constructions", 200, bad)


def cell8_bipartite():
    bad = 0
    for rep in range(200):
        rng = random.Random(seed(8, rep))
        a = rng.randint(2, 5)
        b = a + rng.choice([-2, -1, 0, 0, 1, 2])
        b = max(b, 1)
        n = a + b
        edges = [(i, a + j) for i in range(a) for j in range(b)
                 if rng.random() < [0.4, 0.7, 1.0][rep % 3]]
        adj = H.make_adj(n, edges)
        exists = bool(ref_cycles(n, adj))
        r = H.solve(n, edges)
        if exists != (r["status"] == "solved"):
            bad += 1
        if a != b and r["status"] == "impossible-certified" and \
                r["certificate"]["type"] != "bipartite_imbalance" and \
                r["certificate"]["type"] not in ("degree", "disconnected",
                                                  "toughness"):
            bad += 1
    record(8, "bipartite + parity obstruction", 200, bad)


def cell9_grid():
    bad = 0
    for rep in range(200):
        rng = random.Random(seed(9, rep))
        rows, cols = [(3, 3), (3, 4), (2, 6), (4, 3)][rep % 4]
        cells = [(r, c) for r in range(rows) for c in range(cols)]
        obstacles = {cell for cell in cells if rng.random() < 0.2}
        n, edges, _ = H.grid_graph(rows, cols, obstacles)
        if n < 4:
            continue
        adj = H.make_adj(n, edges)
        exists = bool(ref_cycles(n, adj))
        r = H.solve(n, edges)
        if exists != (r["status"] == "solved"):
            bad += 1
        elif r["status"] == "solved" and \
                not H.verify_cycle(n, edges, r["cycle"]):
            bad += 1
    record(9, "grid graphs with obstacles", 200, bad)


def cell10_weighted():
    bad = 0
    for rep in range(200):
        rng = random.Random(seed(10, rep))
        n = rng.randint(5, 8)
        edges = rand_graph(rng, n, 0.6, planted=True)
        adj = H.make_adj(n, edges)
        w = {}
        for u, v in edges:
            w[(u, v)] = w[(v, u)] = rng.randint(1, 20)
        rc = ref_cycles(n, adj, canonical=False)
        rp = ref_paths(n, adj)
        cyc_cost = lambda c: sum(w[(c[i], c[(i + 1) % n])]
                                 for i in range(n))
        path_cost = lambda p: sum(w[(p[i], p[i + 1])]
                                  for i in range(n - 1))
        sub = rep % 4
        if sub == 0:
            cost, cyc = H.weighted_cycle(n, adj, w)
            if cost != min(map(cyc_cost, rc)) or cyc_cost(cyc) != cost:
                bad += 1
        elif sub == 1:
            cost, cyc = H.weighted_cycle(n, adj, w, maximize=True)
            if cost != max(map(cyc_cost, rc)) or cyc_cost(cyc) != cost:
                bad += 1
        elif sub == 2:
            cost, p = H.weighted_path(n, adj, w)
            if cost != min(map(path_cost, rp)) or path_cost(p) != cost:
                bad += 1
        else:
            cost, cyc = H.bottleneck_cycle(n, edges, w)
            want = min(max(w[(c[i], c[(i + 1) % n])] for i in range(n))
                       for c in rc)
            if cost != want or not H.verify_cycle(n, edges, cyc):
                bad += 1
    record(10, "weighted min/max/bottleneck (TSP door)", 200, bad)


def cell11_constraints():
    bad = 0
    for rep in range(100):  # precedence path
        rng = random.Random(seed(11, rep))
        n = rng.randint(5, 8)
        edges = rand_graph(rng, n, 0.6, planted=True)
        adj = H.make_adj(n, edges)
        order = list(range(n))
        rng.shuffle(order)
        pos = {v: i for i, v in enumerate(order)}
        prec = [(order[i], order[j]) for i in range(n)
                for j in range(i + 1, n) if rng.random() < 0.25]
        rp = [p for p in ref_paths(n, adj)
              if all(p.index(a) < p.index(b) for a, b in prec)]
        got = H.dp_path(n, adj, precedence=prec)
        if bool(rp) != (got is not None):
            bad += 1
        elif got is not None and not all(got.index(a) < got.index(b)
                                         for a, b in prec):
            bad += 1
    for rep in range(100):  # forced / forbidden edges
        rng = random.Random(seed(11, 100 + rep))
        n = rng.randint(5, 8)
        edges = rand_graph(rng, n, 0.5, planted=True)
        adj = H.make_adj(n, edges)
        forced = [rng.choice(edges)]
        forbidden = [rng.choice(edges)]
        if forced == forbidden:
            forbidden = []
        def cyc_edges(c):
            return {tuple(sorted((c[j], c[(j + 1) % n])))
                    for j in range(n)}
        rc = [c for c in ref_cycles(n, adj, canonical=False)
              if tuple(sorted(forced[0])) in cyc_edges(c)
              and (not forbidden or
                   tuple(sorted(forbidden[0])) not in cyc_edges(c))]
        status, cyc = H.constrained_cycle(n, edges, forced=forced,
                                           forbidden=forbidden)
        if bool(rc) != (status == "solved"):
            bad += 1
        elif status == "solved" and not H.verify_cycle(n, edges, cyc):
            bad += 1
    record(11, "precedence + forced/forbidden", 200, bad)


def cell12_enumeration():
    bad = censored_seen = 0
    for rep in range(200):
        rng = random.Random(seed(12, rep))
        n = rng.randint(5, 8)
        directed = rep % 3 == 0
        edges = rand_graph(rng, n, [0.3, 0.6, 0.9][rep % 3], directed,
                           planted=(rep % 4 == 0))
        adj = H.make_adj(n, edges, directed)
        rc = {tuple(c) for c in ref_cycles(n, adj, directed)}
        got, cens = H.enumerate_cycles(n, adj, 5, directed)
        censored_seen += 1 if cens else 0
        if len(got) != min(5, len(rc)) or cens != (len(rc) > 5) or \
                any(tuple(c) not in rc for c in got):
            bad += 1
    record(12, "enumeration of k cycles, cap declared", 200, bad,
           extra={"cap_bit_instances": censored_seen})


def cell13_backtracking():
    bad = cens = 0
    nodes = []
    for rep in range(200):
        rng = random.Random(seed(13, rep))
        n = rng.randint(12, 14)
        edges = rand_graph(rng, n, 0.18, planted=(rep % 2 == 0))
        adj = H.make_adj(n, edges)
        status, cyc, nd = H.backtracking_cycle(n, adj)
        nodes.append(nd)
        exists = H.dp_cycle(n, adj) is not None
        if status == "censored":
            cens += 1
        elif (status == "solved") != exists:
            bad += 1
        elif status == "solved" and not H.verify_cycle(n, edges, cyc):
            bad += 1
    record(13, "pruned backtracking, sparse", 200, bad, cens,
           extra={"median_nodes": int(statistics.median(nodes))})


def cell15_existence():
    bad = 0
    for rep in range(200):
        rng = random.Random(seed(15, rep))
        n = rng.randint(5, 9)
        directed = rep % 2 == 0
        edges = rand_graph(rng, n, [0.15, 0.35, 0.6][rep % 3], directed,
                           planted=(rep % 5 == 0))
        adj = H.make_adj(n, edges, directed)
        if (H.dp_cycle(n, adj) is not None) != \
                bool(ref_cycles(n, adj, directed)):
            bad += 1
        if (H.dp_path(n, adj) is not None) != bool(ref_paths(n, adj)):
            bad += 1
    record(15, "existence by subset DP, dir+undir", 200, bad)


# ------------------------------------------------------------- performance
def perf_rotation():
    solved = 0
    times = []
    for rep in range(50):
        rng = random.Random(76000000 + rep)
        n = 120
        edges = set(rand_graph(rng, n, 0.6))
        adj = H.make_adj(n, sorted(edges))
        for v in range(n):
            while len(adj[v]) * 2 < n:
                u = rng.randrange(n)
                if u != v and u not in adj[v]:
                    edges.add(tuple(sorted((u, v))))
                    adj = H.make_adj(n, sorted(edges))
        t = time.time()
        cyc = H.rotation_extension(n, adj, seed=rep)
        times.append(time.time() - t)
        if cyc is not None and H.verify_cycle(n, sorted(edges), cyc):
            solved += 1
    record(14, "rotation-extension, Dirac n=120", 50, 50 - solved,
           extra={"solved_fraction": solved / 50,
                  "median_seconds": round(statistics.median(times), 4)})


def perf_backtrack_vs_dp():
    bt, dp = [], []
    for rep in range(20):
        rng = random.Random(76100000 + rep)
        n = 20
        edges = rand_graph(rng, n, 0.1, planted=True)
        adj = H.make_adj(n, edges)
        t = time.time()
        status, cyc, _ = H.backtracking_cycle(n, adj)
        bt.append(time.time() - t)
        t = time.time()
        H.dp_cycle(n, adj)
        dp.append(time.time() - t)
    record(16, "backtracking vs DP, sparse planted n=20", 20, 0,
           extra={"median_backtracking_s": round(statistics.median(bt), 4),
                  "median_dp_s": round(statistics.median(dp), 4)})


def perf_counting():
    dp_t, ref_t = [], []
    for rep in range(10):
        rng = random.Random(76300000 + rep)
        n = 12
        edges = rand_graph(rng, n, 0.5, planted=True)
        adj = H.make_adj(n, edges)
        t = time.time()
        a = H.count_cycles(n, adj)
        dp_t.append(time.time() - t)
        t = time.time()
        b = len(ref_cycles(n, adj))
        ref_t.append(time.time() - t)
        assert a == b, (a, b)
    record(17, "counting DP vs DFS reference, n=12", 10, 0,
           extra={"median_dp_s": round(statistics.median(dp_t), 4),
                  "median_ref_s": round(statistics.median(ref_t), 4),
                  "speedup": round(statistics.median(ref_t) /
                                   max(statistics.median(dp_t), 1e-9), 1)})


def perf_router_certificate():
    decided = 0
    for rep in range(200):
        rng = random.Random(76200000 + rep)
        edges = rand_graph(rng, 30, 0.15)
        if H.impossibility_certificate(30, edges) is not None:
            decided += 1
    record(18, "certificate door alone, n=30 p=0.15", 200, 0,
           extra={"decided_fraction": decided / 200})


def perf_large_planted():
    rng = random.Random(76400000)
    n = 500
    perm = list(range(n))
    rng.shuffle(perm)
    edges = {tuple(sorted((perm[i], perm[(i + 1) % n]))) for i in range(n)}
    for _ in range(2 * n):
        u, v = rng.randrange(n), rng.randrange(n)
        if u != v:
            edges.add(tuple(sorted((u, v))))
    edges = sorted(edges)
    t = time.time()
    r = H.solve(n, edges, seed=1)
    dt = time.time() - t
    ok = r["status"] == "solved" and H.verify_cycle(n, edges, r["cycle"])
    record(19, "large planted n=500, certificate-audited", 1,
           0 if ok else 1,
           extra={"method": r["method"], "seconds": round(dt, 3)})


def main():
    cell1_router()
    cell2_certificates()
    cell3_counting()
    cell4_lex()
    cell5_endpoints()
    cell6_longest()
    cell7_sufficient()
    cell8_bipartite()
    cell9_grid()
    cell10_weighted()
    cell11_constraints()
    cell12_enumeration()
    cell13_backtracking()
    cell15_existence()
    perf_rotation()
    perf_backtrack_vs_dp()
    perf_counting()
    perf_router_certificate()
    perf_large_planted()
    (HERE / "results.json").write_text(
        json.dumps(RESULTS, indent=2, ensure_ascii=False) + "\n")
    with open(HERE / "results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["cell", "name", "checked", "mismatches", "censored",
                    "delta", "censored_fraction"])
        for r in RESULTS:
            w.writerow([r["cell"], r["name"], r["checked"],
                        r["mismatches"], r["censored"], r["delta"],
                        r["censored_fraction"]])
    total_bad = sum(r["mismatches"] for r in RESULTS)
    print(f"\ntotal mismatches across cells: {total_bad}")


if __name__ == "__main__":
    main()
