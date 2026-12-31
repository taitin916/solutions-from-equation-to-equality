#!/usr/bin/env python3
"""Steiner family — one working tool, standard library only.

Graph Steiner tree and its family: directed arborescence,
node-weighted, prize-collecting, forest, group, quota/k-Steiner,
bounded-degree and survivable (enumeration door), Euclidean and
rectilinear.  Exact doors are Dreyfus-Wagner subset DP inside a
declared budget (3^k * n <= 12,000,000); outside it the tool routes
to a named approximation (best of metric-closure MST,
shortest-path heuristic, primal-dual moat growing) carrying a
proved lower bound, so every answer ships with delta_cert =
(UB - LB) / max(1, UB).  Weights are non-negative; negative
weights are named out of scope by the router, never solved
silently.  Edges are (u, v, w) tuples; a tree is a list of edge
indices into that list.

Ali Sheikh - co-authored Humanity
My deficiency is that I cannot try this for you, so try it yourself.
"""
import heapq
import itertools
import json
import math
import sys

INF = float("inf")
EXACT_BUDGET = 12_000_000
ENUM_BUDGET = 24


class InfeasibleError(Exception):
    """Terminals cannot be connected at all."""


class CensoredError(Exception):
    """Instance is outside the declared exact/enumeration cap."""


# ---------------------------------------------------------------- basics

def adjacency(n, edges, directed=False, reverse=False):
    adj = [[] for _ in range(n)]
    for i, (u, v, w) in enumerate(edges):
        if reverse:
            u, v = v, u
        adj[u].append((v, w, i))
        if not directed:
            adj[v].append((u, w, i))
    return adj


def dijkstra(n, adj, sources):
    """Multi-source Dijkstra. sources: dict node -> initial distance
    (default 0). Returns (dist, prev_node, prev_edge, source_label)."""
    if isinstance(sources, int):
        sources = {sources: 0.0}
    dist = [INF] * n
    prev_node = [-1] * n
    prev_edge = [-1] * n
    label = [-1] * n
    heap = []
    for s, d0 in sources.items():
        if d0 < dist[s]:
            dist[s] = d0
            label[s] = s
            heapq.heappush(heap, (d0, s))
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        for v, w, ei in adj[u]:
            nd = d + w
            if nd < dist[v] - 1e-12:
                dist[v] = nd
                prev_node[v] = u
                prev_edge[v] = ei
                label[v] = label[u]
                heapq.heappush(heap, (nd, v))
    return dist, prev_node, prev_edge, label


def path_edges(prev_node, prev_edge, target):
    """Edge indices on the prev-chain from target back to its source."""
    out = []
    x = target
    while prev_node[x] != -1:
        out.append(prev_edge[x])
        x = prev_node[x]
    return out


class DSU:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, x):
        p = self.p
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        self.p[ra] = rb
        return True


def kruskal(n, edges, allowed=None):
    idx = list(range(len(edges))) if allowed is None else list(allowed)
    idx.sort(key=lambda i: edges[i][2])
    dsu = DSU(n)
    out = []
    for i in idx:
        u, v, _ = edges[i]
        if dsu.union(u, v):
            out.append(i)
    return out


def tree_cost(edges, tree):
    return sum(edges[i][2] for i in tree)


def tree_nodes(edges, tree):
    nodes = set()
    for i in tree:
        nodes.add(edges[i][0])
        nodes.add(edges[i][1])
    return nodes


def clean_tree(n, edges, tree, terminals):
    """MST of the given edges, then prune non-terminal leaves."""
    term = set(terminals)
    keep = kruskal(n, edges, tree)
    changed = True
    while changed:
        changed = False
        deg = {}
        for i in keep:
            deg[edges[i][0]] = deg.get(edges[i][0], 0) + 1
            deg[edges[i][1]] = deg.get(edges[i][1], 0) + 1
        new = []
        for i in keep:
            u, v, _ = edges[i]
            if (deg.get(u, 0) == 1 and u not in term) or \
               (deg.get(v, 0) == 1 and v not in term):
                changed = True
                continue
            new.append(i)
        keep = new
    return sorted(keep)


def terminals_connected(n, edges, tree, terminals):
    if len(terminals) <= 1:
        return True
    dsu = DSU(n)
    for i in tree:
        dsu.union(edges[i][0], edges[i][1])
    r = dsu.find(terminals[0])
    return all(dsu.find(t) == r for t in terminals)


def verify_tree(n, edges, tree, terminals, claimed_cost=None, lb=None):
    """Certificate check, O(m): connects terminals, acyclic, leaves
    only at terminals, recomputed cost matches, LB <= cost.
    Returns (ok, reason)."""
    term = set(terminals)
    if len(set(tree)) != len(tree):
        return False, "duplicate edge"
    if any(i < 0 or i >= len(edges) for i in tree):
        return False, "edge index out of range"
    dsu = DSU(n)
    deg = {}
    for i in tree:
        u, v, _ = edges[i]
        if not dsu.union(u, v):
            return False, "cycle"
        deg[u] = deg.get(u, 0) + 1
        deg[v] = deg.get(v, 0) + 1
    if len(terminals) > 1:
        r = dsu.find(terminals[0])
        if any(dsu.find(t) != r for t in terminals):
            return False, "terminal disconnected"
    for node, d in deg.items():
        if d == 1 and node not in term and len(terminals) > 1:
            return False, "non-terminal leaf"
    cost = tree_cost(edges, tree)
    if claimed_cost is not None and abs(cost - claimed_cost) > 1e-9 * max(1.0, abs(cost)):
        return False, "claimed cost does not match recomputed cost"
    if lb is not None and lb > cost + 1e-9 * max(1.0, abs(cost)):
        return False, "lower bound above tree cost"
    return True, "ok"


def classify_instance(n, edges, terminals, kind="graph", directed=False):
    """Name the door before solving."""
    k = len(set(terminals))
    m = len(edges)
    neg = any(w < 0 for _, _, w in edges)
    info = {"kind": kind, "n": n, "m": m, "k": k, "directed": directed,
            "negative_weights": neg,
            "terminal_fraction": (k / n if n else 0.0),
            "exact_budget_used": (3 ** k) * n if k else 0}
    if neg:
        info["door"] = "out-of-scope-negative-weights"
    elif k <= 1:
        info["door"] = "trivial"
    elif kind != "graph":
        info["door"] = kind
    elif k == 2 and not directed:
        info["door"] = "shortest-path"
    elif k == n and not directed:
        info["door"] = "mst"
    elif not directed and m == n - 1 and terminals_connected(
            n, edges, list(range(m)), list(range(n))):
        info["door"] = "tree-union-of-paths"
    elif info["exact_budget_used"] <= EXACT_BUDGET:
        info["door"] = "exact-dreyfus-wagner"
    else:
        info["door"] = "approximation-best-of-three"
    return info


# ------------------------------------------------- Dreyfus-Wagner core

def _dw(n, edges, init, base_edges, directed=False):
    """Subset DP. init[i][v] = cost of a tree for singleton {i}
    rooted at v; base_edges(i, v) -> edge indices realising it.
    Undirected propagation: DP[mask][v] = min_u DP0[mask][u]+dist(u,v).
    Directed: DP[mask][v] = min_u dist(v,u)+DP0[mask][u] (arborescence
    rooted at v reaching the mask). Returns (DP, recon) where
    recon(mask, v) -> edge indices."""
    k = len(init)
    adj = adjacency(n, edges, directed=directed, reverse=directed)
    size = 1 << k
    DP = [None] * size
    split = [None] * size
    source = [None] * size
    prev_node = [None] * size
    prev_edge = [None] * size
    masks = sorted(range(1, size), key=lambda x: bin(x).count("1"))
    for mask in masks:
        if mask & (mask - 1) == 0:
            i = mask.bit_length() - 1
            dp0 = list(init[i])
            split_row = [0] * n
        else:
            lsb = mask & (-mask)
            rest = mask ^ lsb
            dp0 = [INF] * n
            split_row = [0] * n
            sub = rest
            first = True
            while True:
                submask = sub | lsb
                other = mask ^ submask
                if other:
                    A = DP[submask]
                    B = DP[other]
                    if first:
                        dp0 = [a + b for a, b in zip(A, B)]
                        split_row = [submask] * n
                        first = False
                    else:
                        for v, (a, b) in enumerate(zip(A, B)):
                            s = a + b
                            if s < dp0[v]:
                                dp0[v] = s
                                split_row[v] = submask
                if sub == 0:
                    break
                sub = (sub - 1) & rest
        dist, pn, pe, label = dijkstra(n, adj, {v: dp0[v] for v in range(n)
                                                 if dp0[v] < INF})
        DP[mask] = dist
        split[mask] = split_row
        source[mask] = label
        prev_node[mask] = pn
        prev_edge[mask] = pe

    sys.setrecursionlimit(10000)

    def recon(mask, v):
        u = source[mask][v]
        out = path_edges(prev_node[mask], prev_edge[mask], v)
        if mask & (mask - 1) == 0:
            i = mask.bit_length() - 1
            out += base_edges(i, u)
        else:
            sub = split[mask][u]
            out += recon(sub, u)
            out += recon(mask ^ sub, u)
        return out

    return DP, recon


def _check_budget(n, k):
    if (3 ** k) * n > EXACT_BUDGET:
        raise CensoredError(
            f"exact budget exceeded: 3^{k}*{n} > {EXACT_BUDGET}")


def exact_steiner(n, edges, terminals):
    """Exact graph Steiner tree by Dreyfus-Wagner."""
    terminals = list(dict.fromkeys(terminals))
    k = len(terminals)
    if k <= 1:
        return {"cost": 0.0, "tree": [], "method": "trivial", "exact": True}
    _check_budget(n, k)
    adj = adjacency(n, edges)
    init = []
    prevs = []
    for t in terminals:
        dist, pn, pe, _ = dijkstra(n, adj, t)
        init.append(dist)
        prevs.append((pn, pe))
    DP, recon = _dw(n, edges, init,
                    lambda i, u: path_edges(prevs[i][0], prevs[i][1], u))
    full = (1 << k) - 1
    v = min(range(n), key=lambda x: DP[full][x])
    if DP[full][v] == INF:
        raise InfeasibleError("terminals are disconnected")
    tree = clean_tree(n, edges, recon(full, v), terminals)
    return {"cost": tree_cost(edges, tree), "tree": tree,
            "method": "exact-dreyfus-wagner", "exact": True,
            "dp_optimum": DP[full][v]}


# ------------------------------------------------------ approximations

def metric_closure_mst(n, edges, terminals):
    terminals = list(dict.fromkeys(terminals))
    adj = adjacency(n, edges)
    dists, prevs = [], []
    for t in terminals:
        dist, pn, pe, _ = dijkstra(n, adj, t)
        if any(dist[x] == INF for x in terminals):
            raise InfeasibleError("terminals are disconnected")
        dists.append(dist)
        prevs.append((pn, pe))
    k = len(terminals)
    complete = [(i, j, dists[i][terminals[j]])
                for i in range(k) for j in range(i + 1, k)]
    chosen = kruskal(k, complete)
    closure_cost = tree_cost(complete, chosen)
    expanded = []
    for ci in chosen:
        i, j, _ = complete[ci]
        expanded += path_edges(prevs[i][0], prevs[i][1], terminals[j])
    tree = clean_tree(n, edges, expanded, terminals)
    return {"cost": tree_cost(edges, tree), "tree": tree,
            "method": "metric-closure-mst", "closure_mst_cost": closure_cost}


def shortest_path_heuristic(n, edges, terminals, start=None):
    """Takahashi-Matsuyama: repeatedly attach the closest terminal."""
    terminals = list(dict.fromkeys(terminals))
    adj = adjacency(n, edges)
    start = terminals[0] if start is None else start
    in_tree = {start}
    tree = []
    remaining = set(terminals) - {start}
    while remaining:
        dist, pn, pe, _ = dijkstra(n, adj, {x: 0.0 for x in in_tree})
        t = min(remaining, key=lambda x: dist[x])
        if dist[t] == INF:
            raise InfeasibleError("terminals are disconnected")
        path = path_edges(pn, pe, t)
        tree += path
        for i in path:
            in_tree.add(edges[i][0])
            in_tree.add(edges[i][1])
        remaining.discard(t)
    tree = clean_tree(n, edges, tree, terminals)
    return {"cost": tree_cost(edges, tree), "tree": tree,
            "method": "shortest-path-heuristic"}


def primal_dual_forest(n, edges, demands):
    """Goemans-Williamson moat growing for Steiner forest.
    Returns forest edges and the dual lower bound (sum of moat
    duals), a proved LB on the forest optimum."""
    demands = [(s, t) for s, t in demands if s != t]
    if not demands:
        return {"cost": 0.0, "tree": [], "dual_lb": 0.0,
                "method": "primal-dual"}
    residual = [float(w) for _, _, w in edges]
    dsu = DSU(n)
    forest = []
    dual_lb = 0.0
    while True:
        active = set()
        for s, t in demands:
            rs, rt = dsu.find(s), dsu.find(t)
            if rs != rt:
                active.add(rs)
                active.add(rt)
        if not active:
            break
        best_dt = INF
        for i, (u, v, _) in enumerate(edges):
            ru, rv = dsu.find(u), dsu.find(v)
            if ru == rv:
                continue
            rate = (ru in active) + (rv in active)
            if rate:
                best_dt = min(best_dt, residual[i] / rate)
        if best_dt == INF:
            raise InfeasibleError("a demand pair is disconnected")
        dual_lb += best_dt * len(active)
        for i, (u, v, _) in enumerate(edges):
            ru, rv = dsu.find(u), dsu.find(v)
            if ru == rv:
                continue
            rate = (ru in active) + (rv in active)
            if rate:
                residual[i] -= rate * best_dt
        for i, (u, v, _) in enumerate(edges):
            if residual[i] <= 1e-9 and dsu.union(u, v):
                forest.append(i)
    # reverse delete
    keep = list(forest)
    for i in reversed(forest):
        trial = [j for j in keep if j != i]
        d = DSU(n)
        for j in trial:
            d.union(edges[j][0], edges[j][1])
        if all(d.find(s) == d.find(t) for s, t in demands):
            keep = trial
    return {"cost": tree_cost(edges, keep), "tree": sorted(keep),
            "dual_lb": dual_lb, "method": "primal-dual"}


def approx_steiner(n, edges, terminals):
    terminals = list(dict.fromkeys(terminals))
    k = len(terminals)
    candidates = []
    mc = metric_closure_mst(n, edges, terminals)
    candidates.append(mc)
    if n > 2000:
        starts = []  # metric-closure door only at this scale
    elif k <= 20:
        starts = terminals
    else:
        starts = terminals[:5]
    for s in starts:
        candidates.append(shortest_path_heuristic(n, edges, terminals, s))
    dual_lb = 0.0
    if n <= 2000:
        pd = primal_dual_forest(n, edges,
                                [(terminals[0], t) for t in terminals[1:]])
        pd["tree"] = clean_tree(n, edges, pd["tree"], terminals)
        pd["cost"] = tree_cost(edges, pd["tree"])
        dual_lb = pd["dual_lb"]
        candidates.append(pd)
    best = min(candidates, key=lambda c: c["cost"])
    mst_lb = mc["closure_mst_cost"] / (2.0 * (1.0 - 1.0 / k)) if k >= 2 else 0.0
    lb = max(dual_lb, mst_lb)
    return {"cost": best["cost"], "tree": best["tree"],
            "method": "approximation:" + best["method"], "exact": False,
            "lb": lb, "dual_lb": dual_lb, "mst_lb": mst_lb,
            "closure_mst_cost": mc["closure_mst_cost"],
            "delta_cert": (best["cost"] - lb) / max(1.0, best["cost"])}


def solve_steiner(n, edges, terminals):
    """Router: classify, then cheapest exact door, else approximation
    with certificate."""
    terminals = list(dict.fromkeys(terminals))
    info = classify_instance(n, edges, terminals)
    door = info["door"]
    if door == "out-of-scope-negative-weights":
        raise ValueError("negative weights: out of scope for this tool")
    if door == "trivial":
        return {"cost": 0.0, "tree": [], "method": door, "exact": True,
                "lb": 0.0, "delta_cert": 0.0, "classification": info}
    if door == "shortest-path":
        adj = adjacency(n, edges)
        dist, pn, pe, _ = dijkstra(n, adj, terminals[0])
        if dist[terminals[1]] == INF:
            raise InfeasibleError("terminals are disconnected")
        tree = sorted(path_edges(pn, pe, terminals[1]))
        cost = tree_cost(edges, tree)
        return {"cost": cost, "tree": tree, "method": door, "exact": True,
                "lb": cost, "delta_cert": 0.0, "classification": info}
    if door == "mst":
        tree = sorted(kruskal(n, edges))
        if not terminals_connected(n, edges, tree, terminals):
            raise InfeasibleError("graph is disconnected")
        cost = tree_cost(edges, tree)
        return {"cost": cost, "tree": tree, "method": door, "exact": True,
                "lb": cost, "delta_cert": 0.0, "classification": info}
    if door == "tree-union-of-paths":
        tree = clean_tree(n, edges, list(range(len(edges))), terminals)
        cost = tree_cost(edges, tree)
        return {"cost": cost, "tree": tree, "method": door, "exact": True,
                "lb": cost, "delta_cert": 0.0, "classification": info}
    if door == "exact-dreyfus-wagner":
        out = exact_steiner(n, edges, terminals)
        out.update({"lb": out["cost"], "delta_cert": 0.0,
                    "classification": info})
        return out
    out = approx_steiner(n, edges, terminals)
    out["classification"] = info
    return out


# ------------------------------------------- enumeration-door cells

def _minimal_trees(n, edges, terminals, extra_ok=None):
    """All minimal feasible trees by subset enumeration (m <= 24).
    A tree here: acyclic, connects terminals, non-terminal leaves
    none. extra_ok(tree_tuple) filters further."""
    if len(edges) > ENUM_BUDGET:
        raise CensoredError(f"enumeration budget exceeded: m={len(edges)}")
    term = set(terminals)
    out = []
    for r in range(len(edges) + 1):
        for subset in itertools.combinations(range(len(edges)), r):
            dsu = DSU(n)
            deg = {}
            ok = True
            for i in subset:
                u, v, _ = edges[i]
                if not dsu.union(u, v):
                    ok = False
                    break
                deg[u] = deg.get(u, 0) + 1
                deg[v] = deg.get(v, 0) + 1
            if not ok:
                continue
            if len(terminals) > 1:
                root = dsu.find(terminals[0])
                if any(dsu.find(t) != root for t in terminals):
                    continue
            if any(d == 1 and node not in term for node, d in deg.items()):
                continue
            if extra_ok is not None and not extra_ok(subset):
                continue
            out.append((tree_cost(edges, subset), subset))
    out.sort(key=lambda x: (x[0], x[1]))
    return out


def count_optimal(n, edges, terminals):
    trees = _minimal_trees(n, edges, terminals)
    if not trees:
        raise InfeasibleError("terminals are disconnected")
    opt = trees[0][0]
    optimal = [t for c, t in trees if abs(c - opt) <= 1e-9]
    return {"cost": opt, "count": len(optimal),
            "lex_smallest": list(min(optimal)), "method": "enumeration"}


def k_best(n, edges, terminals, k=5):
    trees = _minimal_trees(n, edges, terminals)
    if not trees:
        raise InfeasibleError("terminals are disconnected")
    return [{"cost": c, "tree": list(t)} for c, t in trees[:k]]


def bounded_degree_steiner(n, edges, terminals, max_degree):
    """Degree bound applies to Steiner (non-terminal) nodes."""
    term = set(terminals)

    def ok(subset):
        deg = {}
        for i in subset:
            deg[edges[i][0]] = deg.get(edges[i][0], 0) + 1
            deg[edges[i][1]] = deg.get(edges[i][1], 0) + 1
        return all(d <= max_degree for node, d in deg.items()
                   if node not in term)

    trees = _minimal_trees(n, edges, terminals, ok)
    if not trees:
        raise InfeasibleError("no bounded-degree Steiner tree")
    c, t = trees[0]
    return {"cost": c, "tree": list(t), "method": "enumeration"}


def survivable_steiner(n, edges, terminals):
    """2-edge-connected w.r.t. terminals: removing any single tree
    edge keeps terminals connected (enumeration door)."""
    if len(edges) > ENUM_BUDGET:
        raise CensoredError(f"enumeration budget exceeded: m={len(edges)}")
    best = None
    for r in range(len(edges) + 1):
        for subset in itertools.combinations(range(len(edges)), r):
            if not terminals_connected(n, edges, list(subset), terminals):
                continue
            if all(terminals_connected(
                    n, edges, [j for j in subset if j != i], terminals)
                   for i in subset):
                c = tree_cost(edges, subset)
                if best is None or c < best[0]:
                    best = (c, subset)
    if best is None:
        raise InfeasibleError("no survivable Steiner tree")
    return {"cost": best[0], "tree": list(best[1]), "method": "enumeration"}


# --------------------------------------------- sensitivity / replacement

def replacement_sensitivity(n, edges, terminals):
    """For each tree edge: cheapest tree without it (replacement)
    and how much its weight may rise before the optimum changes.
    For each non-tree edge: cheapest tree forced to use it
    (contraction) and how much its weight must fall to enter."""
    base = exact_steiner(n, edges, terminals)
    opt, tree = base["cost"], base["tree"]
    tree_set = set(tree)
    rows = []
    for i, (u, v, w) in enumerate(edges):
        if i in tree_set:
            sub_edges = [e for j, e in enumerate(edges) if j != i]
            try:
                repl = exact_steiner(n, sub_edges, terminals)["cost"]
            except InfeasibleError:
                repl = INF
            rows.append({"edge": i, "in_tree": True,
                         "replacement_cost": repl,
                         "rise_tolerance": repl - opt})
        else:
            # contract i
            mapping = {}
            def mp(x):
                if x == v:
                    x = u
                if x not in mapping:
                    mapping[x] = len(mapping)
                return mapping[x]
            c_edges, c_index = [], []
            for j, (a, b, w2) in enumerate(edges):
                if j == i:
                    continue
                ma, mb = mp(a), mp(b)
                if ma == mb:
                    continue
                c_edges.append((ma, mb, w2))
                c_index.append(j)
            c_term = sorted({mp(t) for t in terminals})
            cn = len(mapping)
            try:
                forced = w + exact_steiner(cn, c_edges, c_term)["cost"]
            except InfeasibleError:
                forced = INF
            rows.append({"edge": i, "in_tree": False,
                         "forced_cost": forced,
                         "fall_slack": forced - opt})
    return {"cost": opt, "tree": tree, "rows": rows}


# ------------------------------------------- subset-DP family variants

def _dw_over_terminals(n, edges, terminals):
    adj = adjacency(n, edges)
    init, prevs = [], []
    for t in terminals:
        dist, pn, pe, _ = dijkstra(n, adj, t)
        init.append(dist)
        prevs.append((pn, pe))
    return _dw(n, edges, init,
               lambda i, u: path_edges(prevs[i][0], prevs[i][1], u))


def prize_collecting(n, edges, root, terminals, penalties):
    """Rooted prize-collecting Steiner tree, exact over subsets.
    penalties: dict terminal -> penalty for leaving it out.
    The root is always included."""
    terminals = list(dict.fromkeys([root] + list(terminals)))
    k = len(terminals)
    _check_budget(n, k)
    DP, recon = _dw_over_terminals(n, edges, terminals)
    best = None
    for mask in range(1, 1 << k):
        if not mask & 1:
            continue
        pen = sum(penalties.get(terminals[i], 0.0)
                  for i in range(k) if not mask & (1 << i))
        total = DP[mask][root] + pen
        if best is None or total < best[0]:
            best = (total, mask)
    if best is None or best[0] == INF:
        raise InfeasibleError("root cannot reach any terminal set")
    _, mask = best
    included = [terminals[i] for i in range(k) if mask & (1 << i)]
    tree = clean_tree(n, edges, recon(mask, root), included)
    nodes = tree_nodes(edges, tree) | {root}
    actually_in = [t for t in terminals if t in nodes]
    total = tree_cost(edges, tree) + sum(
        penalties.get(t, 0.0) for t in terminals if t not in nodes)
    return {"cost": total, "tree_cost": tree_cost(edges, tree),
            "tree": tree, "included": actually_in,
            "method": "exact-subset-dp", "exact": True}


def quota_steiner(n, edges, root, terminals, profits, quota):
    """Cheapest tree containing root collecting profit >= quota
    (k-Steiner is profits all 1). Exact over subsets."""
    terminals = list(dict.fromkeys([root] + list(terminals)))
    k = len(terminals)
    _check_budget(n, k)
    DP, recon = _dw_over_terminals(n, edges, terminals)
    best = None
    for mask in range(1, 1 << k):
        if not mask & 1:
            continue
        profit = sum(profits.get(terminals[i], 0.0) for i in range(k)
                     if mask & (1 << i))
        if profit < quota:
            continue
        if best is None or DP[mask][root] < best[0]:
            best = (DP[mask][root], mask, profit)
    if best is None or best[0] == INF:
        raise InfeasibleError("quota cannot be collected")
    _, mask, profit = best
    included = [terminals[i] for i in range(k) if mask & (1 << i)]
    tree = clean_tree(n, edges, recon(mask, root), included)
    nodes = tree_nodes(edges, tree) | {root}
    return {"cost": tree_cost(edges, tree), "tree": tree,
            "profit": sum(profits.get(t, 0.0) for t in terminals
                          if t in nodes),
            "included": [t for t in terminals if t in nodes],
            "method": "exact-subset-dp", "exact": True}


def node_weighted_steiner(n, edges, terminals, node_weights):
    """Cost = edge weights + node weights of Steiner nodes used
    (terminals are free). Exact by directed node splitting."""
    term = set(terminals)
    # node v -> v_in = 2v, v_out = 2v+1; arc v_in->v_out carries
    # the node weight; original edge u-v becomes arcs u_out->v_in
    # and v_out->u_in; solve as directed Steiner arborescence from
    # a root terminal. (Undirected splitting leaks: v_in reaches
    # neighbours' out-nodes without paying v's weight.)
    split_edges, origin = [], []
    for v in range(n):
        w = 0.0 if v in term else float(node_weights[v])
        split_edges.append((2 * v, 2 * v + 1, w))
        origin.append(None)
    for i, (u, v, w) in enumerate(edges):
        split_edges.append((2 * u + 1, 2 * v, w))
        origin.append(i)
        split_edges.append((2 * v + 1, 2 * u, w))
        origin.append(i)
    root = terminals[0]
    out = directed_steiner(2 * n, split_edges, 2 * root + 1,
                           [2 * t + 1 for t in terminals if t != root])
    tree = sorted({origin[i] for i in out["tree"] if origin[i] is not None})
    tree = clean_tree(n, edges, tree, terminals)
    nodes = tree_nodes(edges, tree)
    cost = tree_cost(edges, tree) + sum(
        float(node_weights[v]) for v in nodes if v not in term)
    return {"cost": cost, "tree": tree, "method": "exact-node-splitting",
            "exact": True}


def directed_steiner(n, edges, root, terminals):
    """Directed Steiner arborescence rooted at root, exact subset DP.
    edges are directed (u, v, w)."""
    terminals = [t for t in dict.fromkeys(terminals) if t != root]
    k = len(terminals)
    if k == 0:
        return {"cost": 0.0, "tree": [], "method": "trivial", "exact": True}
    _check_budget(n, k)
    radj = adjacency(n, edges, directed=True, reverse=True)
    init, prevs = [], []
    for t in terminals:
        dist, pn, pe, _ = dijkstra(n, radj, t)  # dist[v] = dist_orig(v, t)
        init.append(dist)
        prevs.append((pn, pe))
    DP, recon = _dw(n, edges, init,
                    lambda i, u: path_edges(prevs[i][0], prevs[i][1], u),
                    directed=True)
    full = (1 << k) - 1
    if DP[full][root] == INF:
        raise InfeasibleError("root cannot reach every terminal")
    tree = sorted(set(recon(full, root)))
    # greedy prune: drop any edge whose removal keeps reachability
    def reaches(tree):
        adj = [[] for _ in range(n)]
        for i in tree:
            adj[edges[i][0]].append(edges[i][1])
        seen, stack = {root}, [root]
        while stack:
            x = stack.pop()
            for y in adj[x]:
                if y not in seen:
                    seen.add(y)
                    stack.append(y)
        return all(t in seen for t in terminals)
    for i in list(tree):
        trial = [j for j in tree if j != i]
        if reaches(trial):
            tree = trial
    return {"cost": tree_cost(edges, tree), "tree": tree,
            "method": "exact-directed-subset-dp", "exact": True}


def steiner_forest_exact(n, edges, demands):
    """Exact Steiner forest by partition DP over demand pairs on top
    of one Dreyfus-Wagner table over all endpoints."""
    demands = [(s, t) for s, t in demands if s != t]
    if not demands:
        return {"cost": 0.0, "tree": [], "method": "trivial", "exact": True}
    endpoints = list(dict.fromkeys(
        [x for pair in demands for x in pair]))
    _check_budget(n, len(endpoints))
    DP, recon = _dw_over_terminals(n, edges, endpoints)
    pos = {node: i for i, node in enumerate(endpoints)}
    p = len(demands)
    # tree cost of connecting endpoints of a set of pairs
    def block(mask):
        emask = 0
        for i in range(p):
            if mask & (1 << i):
                emask |= (1 << pos[demands[i][0]]) | (1 << pos[demands[i][1]])
        v = min(range(n), key=lambda x: DP[emask][x])
        return DP[emask][v], emask, v
    F = [INF] * (1 << p)
    choice = [0] * (1 << p)
    F[0] = 0.0
    for mask in range(1, 1 << p):
        lsb = mask & (-mask)
        sub = mask
        while sub:
            if sub & lsb:
                c, _, _ = block(sub)
                if c + F[mask ^ sub] < F[mask]:
                    F[mask] = c + F[mask ^ sub]
                    choice[mask] = sub
            sub = (sub - 1) & mask
    if F[(1 << p) - 1] == INF:
        raise InfeasibleError("a demand pair is disconnected")
    tree, mask = [], (1 << p) - 1
    while mask:
        sub = choice[mask]
        _, emask, v = block(sub)
        tree += recon(emask, v)
        mask ^= sub
    tree = sorted(set(tree))
    for i in list(tree):
        trial = [j for j in tree if j != i]
        if all(terminals_connected(n, edges, trial, [s, t])
               for s, t in demands):
            tree = trial
    return {"cost": tree_cost(edges, tree), "tree": tree,
            "method": "exact-partition-dp", "exact": True}


def group_steiner(n, edges, groups):
    """Cheapest tree hitting at least one node from every group,
    exact subset DP."""
    groups = [list(dict.fromkeys(g)) for g in groups if g]
    k = len(groups)
    if k == 0:
        return {"cost": 0.0, "tree": [], "method": "trivial", "exact": True}
    _check_budget(n, k)
    adj = adjacency(n, edges)
    init, prevs = [], []
    for g in groups:
        dist, pn, pe, _ = dijkstra(n, adj, {x: 0.0 for x in g})
        init.append(dist)
        prevs.append((pn, pe))
    DP, recon = _dw(n, edges, init,
                    lambda i, u: path_edges(prevs[i][0], prevs[i][1], u))
    full = (1 << k) - 1
    v = min(range(n), key=lambda x: DP[full][x])
    if DP[full][v] == INF:
        raise InfeasibleError("groups cannot be connected")
    tree = sorted(set(recon(full, v)))
    def hits(tree):
        nodes = tree_nodes(edges, tree)
        if not tree:
            return all(any(x == v for x in g) for g in groups)
        # one connected component must hit every group
        dsu = DSU(n)
        for i in tree:
            dsu.union(edges[i][0], edges[i][1])
        comps = {}
        for x in nodes:
            comps.setdefault(dsu.find(x), set()).add(x)
        return any(all(any(x in comp for x in g) for g in groups)
                   for comp in comps.values())
    for i in list(tree):
        trial = [j for j in tree if j != i]
        if hits(trial):
            tree = trial
    nodes = tree_nodes(edges, tree)
    return {"cost": tree_cost(edges, tree), "tree": tree,
            "representatives": [next((x for x in g if x in nodes), None)
                                for g in groups],
            "method": "exact-group-subset-dp", "exact": True}


# ------------------------------------------------ Euclidean / rectilinear

def _dist(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


def fermat_point(a, b, c):
    """Exact Fermat point of triangle abc (a vertex if some angle
    is >= 120 degrees), by Melzak's construction."""
    for p, q, r in ((a, b, c), (b, a, c), (c, a, b)):
        v1 = (q[0] - p[0], q[1] - p[1])
        v2 = (r[0] - p[0], r[1] - p[1])
        dot = v1[0] * v2[0] + v1[1] * v2[1]
        if dot <= -0.5 * math.hypot(*v1) * math.hypot(*v2) + 1e-12:
            return p
    # equilateral point on bc, outward (away from a)
    mx, my = (b[0] + c[0]) / 2, (b[1] + c[1]) / 2
    dx, dy = c[0] - b[0], c[1] - b[1]
    h = math.sqrt(3) / 2
    cand = [(mx - h * dy, my + h * dx), (mx + h * dy, my - h * dx)]
    e = max(cand, key=lambda p: _dist(p, a))
    # Fermat point: intersection of segment a-e with circumcircle of b,c,e
    # parametrise p = a + t (e - a); solve |p - o|^2 = R^2
    ax_, ay_ = b
    bx_, by_ = c
    cx_, cy_ = e
    d = 2 * (ax_ * (by_ - cy_) + bx_ * (cy_ - ay_) + cx_ * (ay_ - by_))
    ux = ((ax_ ** 2 + ay_ ** 2) * (by_ - cy_) +
          (bx_ ** 2 + by_ ** 2) * (cy_ - ay_) +
          (cx_ ** 2 + cy_ ** 2) * (ay_ - by_)) / d
    uy = ((ax_ ** 2 + ay_ ** 2) * (cx_ - bx_) +
          (bx_ ** 2 + by_ ** 2) * (ax_ - cx_) +
          (cx_ ** 2 + cy_ ** 2) * (bx_ - ax_)) / d
    R = math.hypot(ax_ - ux, ay_ - uy)
    fx, fy = e[0] - a[0], e[1] - a[1]
    gx, gy = a[0] - ux, a[1] - uy
    A = fx * fx + fy * fy
    B = 2 * (fx * gx + fy * gy)
    C = gx * gx + gy * gy - R * R
    disc = max(0.0, B * B - 4 * A * C)
    ts = [(-B - math.sqrt(disc)) / (2 * A), (-B + math.sqrt(disc)) / (2 * A)]
    t = min((t for t in ts if -1e-9 <= t <= 1 + 1e-9),
            key=lambda t: abs(t - 0.5), default=0.5)
    return (a[0] + t * fx, a[1] + t * fy)


def fermat_cost(a, b, c):
    """Closed-form Euclidean Steiner cost for three terminals."""
    sides2 = [_dist(a, b) ** 2, _dist(b, c) ** 2, _dist(c, a) ** 2]
    area = abs((b[0] - a[0]) * (c[1] - a[1]) -
               (c[0] - a[0]) * (b[1] - a[1])) / 2
    for p, q, r in ((a, b, c), (b, a, c), (c, a, b)):
        v1 = (q[0] - p[0], q[1] - p[1])
        v2 = (r[0] - p[0], r[1] - p[1])
        if v1[0] * v2[0] + v1[1] * v2[1] <= \
                -0.5 * math.hypot(*v1) * math.hypot(*v2) + 1e-12:
            return _dist(p, q) + _dist(p, r)
    return math.sqrt(sum(sides2) / 2 + 2 * math.sqrt(3) * area)


def euclidean_mst(points):
    k = len(points)
    complete = [(i, j, _dist(points[i], points[j]))
                for i in range(k) for j in range(i + 1, k)]
    tree = kruskal(k, complete)
    return tree_cost(complete, tree), [(complete[i][0], complete[i][1])
                                       for i in tree]


def euclidean_steiner(points):
    """Triple-insertion heuristic with local Fermat optimisation.
    Certificate: OPT >= (sqrt(3)/2) * MST (Steiner ratio bound)."""
    points = [tuple(map(float, p)) for p in points]
    k = len(points)
    if k <= 1:
        return {"cost": 0.0, "steiner_points": [], "tree": [],
                "mst_cost": 0.0, "lb": 0.0, "delta_cert": 0.0,
                "method": "trivial", "exact": True}
    if k == 2:
        c = _dist(points[0], points[1])
        return {"cost": c, "steiner_points": [], "tree": [(0, 1)],
                "mst_cost": c, "lb": c, "delta_cert": 0.0,
                "method": "segment", "exact": True}
    if k == 3:
        f = fermat_point(*points)
        steiner = [] if f in points else [f]
        nodes = points + steiner
        cost, tree = euclidean_mst(nodes)
        return {"cost": fermat_cost(*points), "steiner_points": steiner,
                "tree": tree, "mst_cost": euclidean_mst(points)[0],
                "lb": fermat_cost(*points), "delta_cert": 0.0,
                "method": "fermat-exact", "exact": True}
    mst_cost, _ = euclidean_mst(points)
    nodes = list(points)
    cost, tree = euclidean_mst(nodes)
    for _ in range(k):
        cand = []
        # candidate triples: each node with pairs of its 6 nearest
        # neighbours (all triples is O(N^3) Fermat evaluations)
        triples = set()
        for i in range(len(nodes)):
            near = sorted(range(len(nodes)),
                          key=lambda j: _dist(nodes[i], nodes[j]))[1:7]
            for a, b in itertools.combinations(sorted(near), 2):
                triples.add(tuple(sorted((i, a, b))))
        for i, j, l in triples:
            a, b, c = nodes[i], nodes[j], nodes[l]
            f = fermat_point(a, b, c)
            if any(_dist(f, x) < 1e-9 for x in nodes):
                continue
            star = _dist(f, a) + _dist(f, b) + _dist(f, c)
            sides = sorted((_dist(a, b), _dist(b, c), _dist(c, a)))
            gain = sides[0] + sides[1] - star
            if gain > 1e-9:
                cand.append((gain, f))
        if not cand:
            break
        cand.sort(key=lambda x: -x[0])
        improved = False
        for _, f in cand[:20]:
            trial_cost, trial_tree = euclidean_mst(nodes + [f])
            if trial_cost < cost - 1e-9:
                nodes.append(f)
                cost, tree = trial_cost, trial_tree
                improved = True
                break
        if not improved:
            break
    # local optimisation: move each Steiner point to the Fermat /
    # Weber point of its tree neighbours, keep only improvements
    for _ in range(50):
        neighbours = {i: [] for i in range(len(nodes))}
        for u, v in tree:
            neighbours[u].append(v)
            neighbours[v].append(u)
        moved = False
        for s in range(k, len(nodes)):
            nb = neighbours[s]
            if len(nb) == 3:
                f = fermat_point(*(nodes[x] for x in nb))
            elif len(nb) >= 2:
                f = tuple(sum(nodes[x][d] for x in nb) / len(nb)
                          for d in (0, 1))
            else:
                continue
            if _dist(f, nodes[s]) < 1e-12:
                continue
            trial = list(nodes)
            trial[s] = f
            trial_cost, trial_tree = euclidean_mst(trial)
            if trial_cost < cost - 1e-12:
                nodes, cost, tree = trial, trial_cost, trial_tree
                moved = True
        if not moved:
            break
    lb = (math.sqrt(3) / 2) * mst_cost
    return {"cost": cost, "steiner_points": nodes[k:], "tree": tree,
            "mst_cost": mst_cost, "lb": lb,
            "delta_cert": (cost - lb) / max(1.0, cost),
            "method": "triple-insertion+local-fermat", "exact": False}


def rectilinear_steiner(points):
    """Exact rectilinear Steiner tree on the Hanan grid."""
    points = [tuple(map(float, p)) for p in points]
    xs = sorted({p[0] for p in points})
    ys = sorted({p[1] for p in points})
    xi = {x: i for i, x in enumerate(xs)}
    yi = {y: i for i, y in enumerate(ys)}
    nx, ny = len(xs), len(ys)
    def node(i, j):
        return j * nx + i
    edges = []
    for j in range(ny):
        for i in range(nx - 1):
            edges.append((node(i, j), node(i + 1, j), xs[i + 1] - xs[i]))
    for j in range(ny - 1):
        for i in range(nx):
            edges.append((node(i, j), node(i, j + 1), ys[j + 1] - ys[j]))
    terminals = [node(xi[x], yi[y]) for x, y in points]
    out = exact_steiner(nx * ny, edges, terminals)
    # rectilinear MST cost for comparison
    k = len(points)
    complete = [(i, j, abs(points[i][0] - points[j][0]) +
                 abs(points[i][1] - points[j][1]))
                for i in range(k) for j in range(i + 1, k)]
    mst_cost = tree_cost(complete, kruskal(k, complete))
    return {"cost": out["cost"], "tree": out["tree"],
            "grid_edges": edges, "grid_n": nx * ny,
            "terminals": terminals, "mst_cost": mst_cost,
            "method": "hanan-grid-exact", "exact": True}


# ------------------------------------------------------------------- CLI

def _demo():
    # square with centre: terminals are the corners
    edges = [(0, 1, 2), (1, 2, 2), (2, 3, 2), (3, 0, 2),
             (0, 4, 1.5), (1, 4, 1.5), (2, 4, 1.5), (3, 4, 1.5)]
    out = solve_steiner(5, edges, [0, 1, 2, 3])
    out.pop("classification", None)
    print(json.dumps(out, indent=2))
    print(json.dumps(euclidean_steiner(
        [(0, 0), (1, 0), (0, 1), (1, 1)]), indent=2, default=str))


if __name__ == "__main__":
    _demo()
