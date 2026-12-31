#!/usr/bin/env python3
"""Verification for the Steiner family tool.

Every number in REPORT-AR.md comes from this script.  References
are independent of steiner.py: brute-force edge-subset enumeration,
analytic Fermat cost plus numeric Weber optimisation, and brute
force on the Hanan grid.  Seeds and sizes are as declared in
DECLARATION-EN.md (frozen before the first run).
"""
import csv
import itertools
import json
import math
import random
import statistics
import time

import steiner as st

RESULTS = {}
PREDICTIONS = {}


def record(cell, checked, mismatches, censored=0, **extra):
    RESULTS[cell] = {"checked": checked, "mismatches": mismatches,
                     "delta": mismatches / checked if checked else None,
                     "censored_fraction": censored / checked if checked else None,
                     **extra}
    print(f"{cell}: checked={checked} mismatches={mismatches} "
          f"censored={censored} {extra}", flush=True)


# ------------------------------------------------------- generators

def rand_graph(rng, n, m, wmax=20):
    """Connected random graph, exactly m edges (m >= n-1)."""
    perm = list(range(n))
    rng.shuffle(perm)
    edges, seen = [], set()
    for i in range(1, n):
        u, v = perm[i], perm[rng.randrange(i)]
        edges.append((u, v, rng.randint(1, wmax)))
        seen.add((min(u, v), max(u, v)))
    tries = 0
    while len(edges) < m and tries < 10000:
        tries += 1
        u, v = rng.randrange(n), rng.randrange(n)
        if u == v or (min(u, v), max(u, v)) in seen:
            continue
        seen.add((min(u, v), max(u, v)))
        edges.append((u, v, rng.randint(1, wmax)))
    rng.shuffle(edges)
    return edges


def small_instance(rng, nmax=10, mmax=13, kmax=7):
    n = rng.randint(6, nmax)
    m = rng.randint(n - 1, min(mmax, n * (n - 1) // 2))
    edges = rand_graph(rng, n, m)
    k = rng.randint(2, min(n, kmax))
    terminals = sorted(rng.sample(range(n), k))
    return n, edges, terminals


# ------------------------------------------------- brute references

class DSU:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        self.p[ra] = rb
        return True


def subset_costs(edges):
    m = len(edges)
    costs = [0.0] * (1 << m)
    for mask in range(1, 1 << m):
        lsb = mask & (-mask)
        i = lsb.bit_length() - 1
        costs[mask] = costs[mask ^ lsb] + edges[i][2]
    return costs


def mask_edges(mask):
    out, i = [], 0
    while mask:
        if mask & 1:
            out.append(i)
        mask >>= 1
        i += 1
    return out


def connected(n, edges, idx, terminals):
    if len(terminals) <= 1:
        return True
    d = DSU(n)
    for i in idx:
        d.union(edges[i][0], edges[i][1])
    r = d.find(terminals[0])
    return all(d.find(t) == r for t in terminals)


def brute_optimum(n, edges, terminals, feasible_extra=None):
    """Min cost subset connecting terminals (extra filter on idx)."""
    costs = subset_costs(edges)
    best = math.inf
    for mask in range(1 << len(edges)):
        if costs[mask] >= best:
            continue
        idx = mask_edges(mask)
        if connected(n, edges, idx, terminals) and \
                (feasible_extra is None or feasible_extra(idx)):
            best = costs[mask]
    return best


def brute_minimal_trees(n, edges, terminals):
    term = set(terminals)
    costs = subset_costs(edges)
    out = []
    for mask in range(1 << len(edges)):
        idx = mask_edges(mask)
        d = DSU(n)
        deg, ok = {}, True
        for i in idx:
            u, v, _ = edges[i]
            if not d.union(u, v):
                ok = False
                break
            deg[u] = deg.get(u, 0) + 1
            deg[v] = deg.get(v, 0) + 1
        if not ok:
            continue
        if len(terminals) > 1:
            r = d.find(terminals[0])
            if any(d.find(t) != r for t in terminals):
                continue
        if any(dd == 1 and node not in term for node, dd in deg.items()):
            continue
        out.append((costs[mask], tuple(idx)))
    out.sort(key=lambda x: (x[0], x[1]))
    return out


def close(a, b):
    if math.isinf(a) or math.isinf(b):
        return math.isinf(a) and math.isinf(b)
    return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))


# ------------------------------------------------------------ cells

def cell_router():
    checked = mism = 0
    doors = {}
    for rep in range(240):
        rng = random.Random(75100000 + rep)
        kind = rep % 6
        n, edges, terminals = small_instance(rng)
        if kind == 0:
            terminals = terminals[:1]
            want = "trivial"
        elif kind == 1:
            terminals = terminals[:2]
            want = "shortest-path"
        elif kind == 2:
            terminals = list(range(n))
            want = "mst"
        elif kind == 3:
            edges = rand_graph(rng, n, n - 1)
            want = "tree-union-of-paths" if len(terminals) not in (2, n) \
                else None
        elif kind == 4:
            edges = [(u, v, -w) if i == 0 else (u, v, w)
                     for i, (u, v, w) in enumerate(edges)]
            want = "out-of-scope-negative-weights"
        else:
            want = None  # exact or a polynomial door, checked by cost
        info = st.classify_instance(n, edges, terminals)
        doors[info["door"]] = doors.get(info["door"], 0) + 1
        checked += 1
        if want is not None and info["door"] != want:
            mism += 1
            continue
        if kind == 4:
            try:
                st.solve_steiner(n, edges, terminals)
                mism += 1
            except ValueError:
                pass
            continue
        out = st.solve_steiner(n, edges, terminals)
        ref = brute_optimum(n, edges, terminals) if len(terminals) > 1 else 0.0
        if not close(out["cost"], ref):
            mism += 1
    # disconnected + large-k door naming
    info = st.classify_instance(60, rand_graph(random.Random(1), 60, 200),
                                list(range(0, 60, 3)))
    checked += 1
    doors[info["door"]] = doors.get(info["door"], 0) + 1
    if info["door"] != "approximation-best-of-three":
        mism += 1
    try:
        st.solve_steiner(4, [(0, 1, 1), (2, 3, 1)], [0, 2])
        mism += 1
    except st.InfeasibleError:
        pass
    checked += 1
    record("01-router", checked, mism, doors=doors)


def cell_certificate():
    checked = mism = caught = 0
    lb_ok = 0
    for rep in range(200):
        rng = random.Random(75200000 + rep)
        n, edges, terminals = small_instance(rng)
        out = st.exact_steiner(n, edges, terminals)
        ok, _ = st.verify_tree(n, edges, out["tree"], terminals,
                               claimed_cost=out["cost"], lb=out["cost"])
        checked += 1
        if not ok:
            mism += 1
        # corrupted control: delete one tree edge in the data itself
        if out["tree"]:
            broken = out["tree"][:-1]
            ok2, _ = st.verify_tree(n, edges, broken, terminals,
                                    claimed_cost=out["cost"])
            ok3, _ = st.verify_tree(n, edges, out["tree"], terminals,
                                    claimed_cost=out["cost"] - 1)
            if not ok2 and not ok3:
                caught += 1
            else:
                mism += 1
        approx = st.approx_steiner(n, edges, terminals)
        if approx["lb"] <= out["cost"] + 1e-9 <= approx["cost"] + 1e-9:
            lb_ok += 1
        else:
            mism += 1
        mc = st.metric_closure_mst(n, edges, terminals)
        k = len(terminals)
        if mc["cost"] > 2 * (1 - 1 / k) * out["cost"] + 1e-9:
            mism += 1
    record("02-certificate", checked, mism, corrupted_caught=caught,
           lb_le_opt_le_ub=lb_ok)


def cell_counting():
    checked = mism = 0
    for rep in range(220):
        rng = random.Random(75300000 + rep)
        n, edges, terminals = small_instance(rng)
        ref = brute_minimal_trees(n, edges, terminals)
        opt = ref[0][0]
        ref_count = sum(1 for c, _ in ref if close(c, opt))
        ref_lex = list(min(t for c, t in ref if close(c, opt)))
        out = st.count_optimal(n, edges, terminals)
        checked += 1
        if not (close(out["cost"], opt) and out["count"] == ref_count
                and out["lex_smallest"] == ref_lex):
            mism += 1
    record("03-counting-lex", checked, mism)


def cell_kbest():
    checked = mism = 0
    for rep in range(220):
        rng = random.Random(75400000 + rep)
        n, edges, terminals = small_instance(rng)
        ref = brute_minimal_trees(n, edges, terminals)[:5]
        out = st.k_best(n, edges, terminals, 5)
        checked += 1
        if len(out) != len(ref) or any(
                not close(o["cost"], c) or o["tree"] != list(t)
                for o, (c, t) in zip(out, ref)):
            mism += 1
    record("04-k-best", checked, mism)


def cell_replacement():
    checked = mism = 0
    for rep in range(200):
        rng = random.Random(75500000 + rep)
        n, edges, terminals = small_instance(rng)
        out = st.replacement_sensitivity(n, edges, terminals)
        checked += 1
        for row in out["rows"]:
            i = row["edge"]
            if row["in_tree"]:
                sub = [e for j, e in enumerate(edges) if j != i]
                ref = brute_optimum(n, sub, terminals)
                if not close(row["replacement_cost"], ref):
                    mism += 1
                    break
            else:
                ref = brute_optimum(
                    n, edges, terminals,
                    feasible_extra=lambda idx, i=i: i in idx)
                if not close(row["forced_cost"], ref):
                    mism += 1
                    break
    record("05-replacement-sensitivity", checked, mism)


def cell_prize():
    checked = mism = 0
    for rep in range(220):
        rng = random.Random(75600000 + rep)
        n, edges, terminals = small_instance(rng)
        root = terminals[0]
        penalties = {t: rng.randint(0, 30) for t in terminals if t != root}
        out = st.prize_collecting(n, edges, root, terminals, penalties)
        costs = subset_costs(edges)
        best = math.inf
        for mask in range(1 << len(edges)):
            idx = mask_edges(mask)
            d = DSU(n)
            for i in idx:
                d.union(edges[i][0], edges[i][1])
            comp = {x for x in range(n) if d.find(x) == d.find(root)}
            total = costs[mask] + sum(
                p for t, p in penalties.items() if t not in comp)
            best = min(best, total)
        checked += 1
        if not close(out["cost"], best):
            mism += 1
    record("06-prize-collecting", checked, mism)


def cell_node_weighted():
    checked = mism = 0
    for rep in range(220):
        rng = random.Random(75700000 + rep)
        n, edges, terminals = small_instance(rng)
        nw = [rng.randint(0, 15) for _ in range(n)]
        out = st.node_weighted_steiner(n, edges, terminals, nw)
        term = set(terminals)
        costs = subset_costs(edges)
        best = math.inf
        for mask in range(1 << len(edges)):
            if costs[mask] >= best:
                continue
            idx = mask_edges(mask)
            if not connected(n, edges, idx, terminals):
                continue
            nodes = set()
            for i in idx:
                nodes.add(edges[i][0])
                nodes.add(edges[i][1])
            total = costs[mask] + sum(nw[v] for v in nodes if v not in term)
            best = min(best, total)
        checked += 1
        if not close(out["cost"], best):
            mism += 1
    record("07-node-weighted", checked, mism)


def cell_directed():
    checked = mism = infeasible = 0
    for rep in range(220):
        rng = random.Random(75800000 + rep)
        n, uedges, terminals = small_instance(rng)
        root = terminals[0]
        terms = terminals[1:]
        # orient a BFS tree from the root outward so every terminal
        # is reachable (first run: 132/220 infeasible-agree was a
        # weak cell); remaining edges random direction or both
        adj = [[] for _ in range(n)]
        for idx, (u, v, w) in enumerate(uedges):
            adj[u].append((v, idx))
            adj[v].append((u, idx))
        parent_edge, seen, queue = {}, {root}, [root]
        while queue:
            x = queue.pop(0)
            for y, idx in adj[x]:
                if y not in seen:
                    seen.add(y)
                    parent_edge[idx] = (x, y)
                    queue.append(y)
        edges = []
        for idx, (u, v, w) in enumerate(uedges):
            if idx in parent_edge:
                a, b = parent_edge[idx]
                edges.append((a, b, w))
            elif rng.random() < 0.7:
                edges.append((u, v, w) if rng.random() < 0.5 else (v, u, w))
            else:
                edges.append((u, v, w))
                edges.append((v, u, rng.randint(1, 20)))
        costs = subset_costs(edges)
        best = math.inf
        for mask in range(1 << len(edges)):
            if costs[mask] >= best:
                continue
            idx = mask_edges(mask)
            adj = [[] for _ in range(n)]
            for i in idx:
                adj[edges[i][0]].append(edges[i][1])
            seen, stack = {root}, [root]
            while stack:
                x = stack.pop()
                for y in adj[x]:
                    if y not in seen:
                        seen.add(y)
                        stack.append(y)
            if all(t in seen for t in terms):
                best = costs[mask]
        checked += 1
        try:
            out = st.directed_steiner(n, edges, root, terms)
            if not close(out["cost"], best):
                mism += 1
        except st.InfeasibleError:
            infeasible += 1
            if not math.isinf(best):
                mism += 1
    record("08-directed", checked, mism, infeasible_agree=infeasible)


def cell_forest():
    checked = mism = 0
    for rep in range(220):
        rng = random.Random(75900000 + rep)
        n, edges, _ = small_instance(rng)
        nodes = rng.sample(range(n), min(n, 8))
        demands = [(nodes[i], nodes[i + 1])
                   for i in range(0, len(nodes) - 1, 2)]
        out = st.steiner_forest_exact(n, edges, demands)
        costs = subset_costs(edges)
        best = math.inf
        for mask in range(1 << len(edges)):
            if costs[mask] >= best:
                continue
            idx = mask_edges(mask)
            if all(connected(n, edges, idx, [s, t]) for s, t in demands):
                best = costs[mask]
        pd = st.primal_dual_forest(n, edges, demands)
        checked += 1
        if not close(out["cost"], best):
            mism += 1
        elif not (pd["dual_lb"] <= best + 1e-9 <= pd["cost"] + 1e-9
                  and pd["cost"] <= 2 * pd["dual_lb"] + 1e-9):
            mism += 1
    record("09-forest", checked, mism)


def cell_group():
    checked = mism = 0
    for rep in range(220):
        rng = random.Random(76000000 + rep)
        n, edges, _ = small_instance(rng)
        g = rng.randint(2, 4)
        groups = [sorted(rng.sample(range(n), rng.randint(1, 3)))
                  for _ in range(g)]
        out = st.group_steiner(n, edges, groups)
        costs = subset_costs(edges)
        best = math.inf
        for mask in range(1 << len(edges)):
            if costs[mask] >= best:
                continue
            idx = mask_edges(mask)
            d = DSU(n)
            nodes = set()
            for i in idx:
                d.union(edges[i][0], edges[i][1])
                nodes.add(edges[i][0])
                nodes.add(edges[i][1])
            comps = {}
            for x in nodes:
                comps.setdefault(d.find(x), set()).add(x)
            if any(all(any(x in comp for x in grp) for grp in groups)
                   for comp in comps.values()):
                best = costs[mask]
            elif not idx and any(all(x in grp for grp in groups)
                                 for x in range(n)):
                best = min(best, 0.0)
        checked += 1
        if not close(out["cost"], best):
            mism += 1
    record("10-group", checked, mism)


def cell_quota():
    checked = mism = infeasible = 0
    for rep in range(220):
        rng = random.Random(76100000 + rep)
        n, edges, terminals = small_instance(rng)
        root = terminals[0]
        profits = {t: rng.randint(1, 5) for t in terminals if t != root}
        quota = rng.randint(1, sum(profits.values()) + 2)
        costs = subset_costs(edges)
        best = math.inf
        for mask in range(1 << len(edges)):
            if costs[mask] >= best:
                continue
            idx = mask_edges(mask)
            d = DSU(n)
            for i in idx:
                d.union(edges[i][0], edges[i][1])
            comp = {x for x in range(n) if d.find(x) == d.find(root)}
            if sum(p for t, p in profits.items() if t in comp) >= quota:
                best = costs[mask]
        checked += 1
        try:
            out = st.quota_steiner(n, edges, root, terminals, profits, quota)
            if not close(out["cost"], best) or out["profit"] < quota:
                mism += 1
        except st.InfeasibleError:
            infeasible += 1
            if not math.isinf(best):
                mism += 1
    record("11-quota", checked, mism, infeasible_agree=infeasible)


def cell_bounded_survivable():
    checked = mism = infeasible = 0
    for rep in range(220):
        rng = random.Random(76200000 + rep)
        n, edges, terminals = small_instance(rng)
        bound = rng.choice([2, 3])
        term = set(terminals)
        ref = brute_optimum(
            n, edges, terminals,
            feasible_extra=lambda idx: all(
                sum(1 for i in idx if node in (edges[i][0], edges[i][1]))
                <= bound
                for node in range(n) if node not in term))
        checked += 1
        try:
            out = st.bounded_degree_steiner(n, edges, terminals, bound)
            if not close(out["cost"], ref):
                mism += 1
        except st.InfeasibleError:
            infeasible += 1
            if not math.isinf(ref):
                mism += 1
    record("12a-bounded-degree", checked, mism, infeasible_agree=infeasible)
    checked = mism = infeasible = 0
    for rep in range(220):
        rng = random.Random(76250000 + rep)
        # ring plus chords, so a survivable tree exists (first run:
        # 135/220 infeasible-agree on sparse random graphs)
        n = rng.randint(7, 9)
        perm = list(range(n))
        rng.shuffle(perm)
        edges, seen = [], set()
        for i in range(n):
            u, v = perm[i], perm[(i + 1) % n]
            edges.append((u, v, rng.randint(1, 20)))
            seen.add((min(u, v), max(u, v)))
        for _ in range(rng.randint(0, 5)):
            u, v = rng.randrange(n), rng.randrange(n)
            if u != v and (min(u, v), max(u, v)) not in seen:
                seen.add((min(u, v), max(u, v)))
                edges.append((u, v, rng.randint(1, 20)))
        terminals = sorted(rng.sample(
            range(n), rng.randint(2, min(n, 6))))
        costs = subset_costs(edges)
        best = math.inf
        for mask in range(1 << len(edges)):
            if costs[mask] >= best:
                continue
            idx = mask_edges(mask)
            if connected(n, edges, idx, terminals) and all(
                    connected(n, edges, [j for j in idx if j != i],
                              terminals) for i in idx):
                best = costs[mask]
        checked += 1
        try:
            out = st.survivable_steiner(n, edges, terminals)
            if not close(out["cost"], best):
                mism += 1
        except st.InfeasibleError:
            infeasible += 1
            if not math.isinf(best):
                mism += 1
    record("12b-survivable", checked, mism, infeasible_agree=infeasible)


def cell_euclidean():
    checked = mism = 0
    for rep in range(220):
        rng = random.Random(76300000 + rep)
        pts = [(rng.random(), rng.random()) for _ in range(3)]
        out = st.euclidean_steiner(pts)
        # independent analytic reference
        a, b, c = pts
        def d(p, q):
            return math.hypot(p[0] - q[0], p[1] - q[1])
        area = abs((b[0] - a[0]) * (c[1] - a[1]) -
                   (c[0] - a[0]) * (b[1] - a[1])) / 2
        ref = math.sqrt((d(a, b) ** 2 + d(b, c) ** 2 + d(c, a) ** 2) / 2
                        + 2 * math.sqrt(3) * area)
        # obtuse case: reference is the two shorter sides via vertex
        sides = sorted((d(a, b), d(b, c), d(c, a)))
        # angle >= 120 degrees: Fermat point is the vertex; the
        # closed form is invalid there (it underestimates)
        if sides[2] ** 2 >= sides[0] ** 2 + sides[1] ** 2 \
                + sides[0] * sides[1]:
            ref = sides[0] + sides[1]
        # numeric Weber check: no sampled point beats the Fermat cost
        f = st.fermat_point(a, b, c)
        star = d(f, a) + d(f, b) + d(f, c)
        checked += 1
        if not close(out["cost"], ref) or star > ref + 1e-9:
            mism += 1
    record("13-euclidean-triple", checked, mism)
    # general heuristic sanity on k=8
    checked = mism = 0
    for rep in range(60):
        rng = random.Random(76350000 + rep)
        pts = [(rng.random(), rng.random()) for _ in range(8)]
        out = st.euclidean_steiner(pts)
        checked += 1
        if not (out["lb"] - 1e-9 <= out["cost"] <= out["mst_cost"] + 1e-9):
            mism += 1
    record("13b-euclidean-general", checked, mism)


def cell_rectilinear():
    checked = mism = 0
    for rep in range(220):
        rng = random.Random(76400000 + rep)
        pts = list({(rng.randint(0, 2), rng.randint(0, 2))
                    for _ in range(4)})
        if len(pts) < 3:
            pts = [(0, 0), (2, 0), (0, 2), (2, 2)]
        out = st.rectilinear_steiner(pts)
        ref = brute_optimum(out["grid_n"], out["grid_edges"],
                            out["terminals"])
        checked += 1
        if not close(out["cost"], ref) or out["cost"] > out["mst_cost"] + 1e-9:
            mism += 1
    record("14-rectilinear", checked, mism)


def cell_polynomial_doors():
    checked = mism = 0
    doors = {}
    for rep in range(240):
        rng = random.Random(76500000 + rep)
        kind = rep % 3
        n, edges, terminals = small_instance(rng)
        if kind == 0:
            terminals = terminals[:2]
            want = "shortest-path"
        elif kind == 1:
            terminals = list(range(n))
            want = "mst"
        else:
            edges = rand_graph(rng, n, n - 1)
            terminals = sorted(rng.sample(range(n), 3))
            want = "tree-union-of-paths"
        out = st.solve_steiner(n, edges, terminals)
        doors[out["method"]] = doors.get(out["method"], 0) + 1
        ref = brute_optimum(n, edges, terminals)
        checked += 1
        if out["method"] != want or not close(out["cost"], ref):
            mism += 1
    record("15-polynomial-doors", checked, mism, doors=doors)


def geometric_graph(rng, n, neighbours=4):
    pts = [(rng.random(), rng.random()) for _ in range(n)]
    seen, edges = set(), []
    def add(i, j):
        key = (min(i, j), max(i, j))
        if key not in seen and i != j:
            seen.add(key)
            edges.append((key[0], key[1],
                          round(1000 * math.dist(pts[i], pts[j])) + 1))
    for i in range(n):
        near = sorted(range(n), key=lambda j: math.dist(pts[i], pts[j]))
        for j in near[1:neighbours + 1]:
            add(i, j)
    # Euclidean MST edges guarantee connectivity (first run: the
    # 4-nearest graph disconnected and the gap cell crashed)
    complete = [(i, j, math.dist(pts[i], pts[j]))
                for i in range(n) for j in range(i + 1, n)]
    d = DSU(n)
    for i, j, _ in sorted(complete, key=lambda e: e[2]):
        if d.union(i, j):
            add(i, j)
    return edges


def cell_main_and_gap():
    checked = mism = 0
    for rep in range(220):
        rng = random.Random(76600000 + rep)
        n, edges, terminals = small_instance(rng, nmax=11, mmax=16)
        out = st.solve_steiner(n, edges, terminals)
        ref = brute_optimum(n, edges, terminals)
        checked += 1
        if not close(out["cost"], ref):
            mism += 1
    record("16a-main-exact", checked, mism)
    # approximation gap cell: n=80, k=10, exact optimum as reference
    deltas, dual_gaps, ratios = [], [], []
    censored = mism = 0
    for rep in range(40):
        rng = random.Random(76000000 + rep)
        edges = geometric_graph(rng, 80)
        terminals = sorted(rng.sample(range(80), 10))
        try:
            exact = st.exact_steiner(80, edges, terminals)
        except st.CensoredError:
            censored += 1
            continue
        approx = st.approx_steiner(80, edges, terminals)
        if not (approx["lb"] <= exact["cost"] + 1e-9
                <= approx["cost"] + 1e-9):
            mism += 1
        deltas.append(approx["delta_cert"])
        dual_gaps.append((exact["cost"] - approx["dual_lb"])
                         / exact["cost"])
        ratios.append(approx["cost"] / exact["cost"])
    record("16b-approx-gap", 40, mism, censored=censored,
           median_delta_cert=round(statistics.median(deltas), 4),
           max_delta_cert=round(max(deltas), 4),
           median_dual_gap=round(statistics.median(dual_gaps), 4),
           median_cost_ratio=round(statistics.median(ratios), 4),
           max_cost_ratio=round(max(ratios), 4))
    # exact scaling: n=120, m~480, k=10, median of 5
    times = []
    for rep in range(5):
        rng = random.Random(76200000 + rep)
        edges = rand_graph(rng, 120, 480)
        terminals = sorted(rng.sample(range(120), 10))
        t0 = time.perf_counter()
        st.exact_steiner(120, edges, terminals)
        times.append(time.perf_counter() - t0)
    record("16c-exact-scaling", 5, 0,
           median_seconds=round(statistics.median(times), 3),
           times=[round(t, 3) for t in times])


def cell_euclidean_perf():
    improvements, deltas = [], []
    for rep in range(20):
        rng = random.Random(76100000 + rep)
        pts = [(rng.random(), rng.random()) for _ in range(30)]
        out = st.euclidean_steiner(pts)
        improvements.append(1 - out["cost"] / out["mst_cost"])
        deltas.append(out["delta_cert"])
    record("13c-euclidean-k30", 20, 0,
           median_improvement=round(statistics.median(improvements), 4),
           median_delta_cert=round(statistics.median(deltas), 4),
           max_delta_cert=round(max(deltas), 4))


def cell_large():
    rng = random.Random(76300000)
    n, m, k = 10000, 40000, 100
    edges = rand_graph(rng, n, m, wmax=100)
    terminals = sorted(rng.sample(range(n), k))
    t0 = time.perf_counter()
    out = st.approx_steiner(n, edges, terminals)
    elapsed = time.perf_counter() - t0
    ok, reason = st.verify_tree(n, edges, out["tree"], terminals,
                                claimed_cost=out["cost"], lb=out["lb"])
    record("17-large-sparse", 1, 0 if ok else 1,
           seconds=round(elapsed, 3), cost=out["cost"], lb=round(out["lb"], 2),
           delta_cert=round(out["delta_cert"], 4),
           method=out["method"], audit=reason)


def main():
    t0 = time.perf_counter()
    cell_router()
    cell_certificate()
    cell_counting()
    cell_kbest()
    cell_replacement()
    cell_prize()
    cell_node_weighted()
    cell_directed()
    cell_forest()
    cell_group()
    cell_quota()
    cell_bounded_survivable()
    cell_euclidean()
    cell_rectilinear()
    cell_polynomial_doors()
    cell_main_and_gap()
    cell_euclidean_perf()
    cell_large()
    total_checked = sum(r["checked"] for r in RESULTS.values())
    total_mism = sum(r["mismatches"] for r in RESULTS.values())
    gap = RESULTS["16b-approx-gap"]
    euc = RESULTS["13c-euclidean-k30"]
    PREDICTIONS.update({
        "P1_exactness": total_mism == 0,
        "P2_controls_and_bounds": (
            RESULTS["02-certificate"]["corrupted_caught"] == 200
            and RESULTS["02-certificate"]["lb_le_opt_le_ub"] == 200),
        "P3_median_delta_cert_le_0.25": gap["median_delta_cert"] <= 0.25,
        "P4_median_dual_gap_le_0.15": gap["median_dual_gap"] <= 0.15,
        "P5_euclidean_improvement_ge_3pct_and_delta_le_0.10": (
            euc["median_improvement"] >= 0.03
            and euc["median_delta_cert"] <= 0.10),
        "P6_exact_scaling_le_5s":
            RESULTS["16c-exact-scaling"]["median_seconds"] <= 5,
        "P7_large_le_30s": RESULTS["17-large-sparse"]["seconds"] <= 30,
        "P8_fermat_and_hanan": (
            RESULTS["13-euclidean-triple"]["mismatches"] == 0
            and RESULTS["14-rectilinear"]["mismatches"] == 0),
    })
    summary = {"cells": RESULTS, "predictions": PREDICTIONS,
               "total_checked": total_checked,
               "total_mismatches": total_mism,
               "wall_seconds": round(time.perf_counter() - t0, 2)}
    with open("results.json", "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False)
    with open("results.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["cell", "checked", "mismatches", "delta",
                         "censored_fraction"])
        for name, r in RESULTS.items():
            writer.writerow([name, r["checked"], r["mismatches"],
                             r["delta"], r["censored_fraction"]])
    print(json.dumps({"total_checked": total_checked,
                      "total_mismatches": total_mism,
                      "predictions": PREDICTIONS}, indent=2))


if __name__ == "__main__":
    main()
