#!/usr/bin/env python3
"""One working tool for the network-cuts family.

Input: an undirected weighted graph (nonnegative weights in the declared
scope) plus a named cut question. Output: the partition or label
assignment, its cut value, a guaranteed bound on the optimum, the
certified deficiency delta_cert, the door used, the operation count,
and the closure-map coordinates of the instance.

Questions: min_st, global_min, max_cut, min_bisection, multiway (k=3),
sparsest. Plus gomory_hu(): all-pairs minimum cuts.

Doors, in router order:
  1. flow door (Dinic)            -- exact for min_st
  2. Stoer-Wagner                 -- exact for global_min
  3. bipartite island             -- exact for max_cut on bipartite graphs
  4. certificate door             -- local search + guaranteed bound;
                                     stops the router when delta_cert <= delta_max
  5. exact search door            -- branch and bound (max_cut, bisection,
                                     multiway) or brute force (sparsest),
                                     inside a declared node budget

Bounds: spectral n/4 * lambda_max(L) with residual correction (max_cut),
global minimum cut (bisection), half the sum of isolating cuts
(multiway), global minimum cut / floor(n/2) (sparsest).

Operation, declared per door: one residual-edge scan (flow), one matrix
entry scan (Stoer-Wagner), one branch-and-bound node, one subset
(brute force), one vertex-flip evaluation (local search).
"""
import math
import random
from collections import deque

EPS = 1e-9


# ---------------------------------------------------------------- graph utils

def adjacency(n, edges):
    adj = [[] for _ in range(n)]
    for (u, v, w) in edges:
        if u == v:
            continue
        adj[u].append((v, w))
        adj[v].append((u, w))
    return adj


def cut_value(edges, side):
    return sum(w for (u, v, w) in edges if side[u] != side[v])


def label_cut_value(edges, labels):
    return sum(w for (u, v, w) in edges if labels[u] != labels[v])


def bipartite_coloring(n, edges):
    adj = adjacency(n, edges)
    color = [-1] * n
    for start in range(n):
        if color[start] >= 0:
            continue
        color[start] = 0
        dq = deque([start])
        while dq:
            u = dq.popleft()
            for (v, _w) in adj[u]:
                if color[v] < 0:
                    color[v] = color[u] ^ 1
                    dq.append(v)
                elif color[v] == color[u]:
                    return None
    return color


def components(n, edges):
    adj = adjacency(n, edges)
    seen = [False] * n
    count = 0
    for s in range(n):
        if seen[s]:
            continue
        count += 1
        seen[s] = True
        dq = deque([s])
        while dq:
            u = dq.popleft()
            for (v, _w) in adj[u]:
                if not seen[v]:
                    seen[v] = True
                    dq.append(v)
    return count


def coordinates(n, edges):
    m = len(edges)
    total = sum(w for (_u, _v, w) in edges)
    return {
        "n": n,
        "m": m,
        "density": (2.0 * m / (n * (n - 1))) if n > 1 else 0.0,
        "mean_degree": (2.0 * m / n) if n else 0.0,
        "total_weight": total,
        "bipartite": bipartite_coloring(n, edges) is not None,
        "components": components(n, edges),
    }


# ---------------------------------------------------------------- flow door

class Dinic:
    """Dinic maximum flow. Edge stored as [to, rev_index, cap]."""

    def __init__(self, n):
        self.n = n
        self.graph = [[] for _ in range(n)]
        self.ops = 0

    def add_arc(self, u, v, cap):
        fwd = [v, None, cap]
        rev = [u, fwd, 0]
        fwd[1] = rev
        self.graph[u].append(fwd)
        self.graph[v].append(rev)

    def add_undirected(self, u, v, cap):
        # An undirected edge is two directed arcs of capacity cap.
        self.add_arc(u, v, cap)
        self.add_arc(v, u, cap)

    def max_flow(self, s, t):
        flow = 0.0
        n = self.n
        graph = self.graph
        INF = float("inf")
        while True:
            level = [-1] * n
            level[s] = 0
            dq = deque([s])
            while dq:
                u = dq.popleft()
                for e in graph[u]:
                    self.ops += 1
                    if e[2] > EPS and level[e[0]] < 0:
                        level[e[0]] = level[u] + 1
                        dq.append(e[0])
            if level[t] < 0:
                break
            it = [0] * n

            def dfs(u, f):
                if u == t:
                    return f
                gu = graph[u]
                i = it[u]
                while i < len(gu):
                    it[u] = i
                    e = gu[i]
                    self.ops += 1
                    if e[2] > EPS and level[e[0]] == level[u] + 1:
                        pushed = dfs(e[0], f if f < e[2] else e[2])
                        if pushed > EPS:
                            e[2] -= pushed
                            e[1][2] += pushed
                            return pushed
                    i += 1
                it[u] = i
                return 0.0

            while True:
                pushed = dfs(s, INF)
                if pushed <= EPS:
                    break
                flow += pushed
        # reachable set in the residual graph = source side of a min cut
        seen = [False] * n
        seen[s] = True
        dq = deque([s])
        while dq:
            u = dq.popleft()
            for e in graph[u]:
                self.ops += 1
                if e[2] > EPS and not seen[e[0]]:
                    seen[e[0]] = True
                    dq.append(e[0])
        return flow, seen


def min_st_cut(n, edges, s, t):
    dinic = Dinic(n)
    for (u, v, w) in edges:
        if u != v and w > 0:
            dinic.add_undirected(u, v, w)
    flow, seen = dinic.max_flow(s, t)
    side = [0 if seen[i] else 1 for i in range(n)]
    return flow, side, dinic.ops


# ---------------------------------------------------------------- Stoer-Wagner

def global_min_cut(n, edges):
    """Exact global minimum cut, undirected nonnegative weights."""
    if n < 2:
        return 0.0, [0] * n, 0
    try:
        import numpy as np
        return _stoer_wagner_numpy(n, edges, np)
    except ImportError:
        return _stoer_wagner_pure(n, edges)


def _stoer_wagner_numpy(n, edges, np):
    W = np.zeros((n, n), dtype=float)
    for (u, v, w) in edges:
        if u != v:
            W[u, v] += w
            W[v, u] += w
    groups = [[i] for i in range(n)]
    active = [True] * n
    ops = 0
    best_value = float("inf")
    best_side = None
    remaining = n
    while remaining > 1:
        added = np.zeros(n, dtype=bool)
        weights = np.zeros(n, dtype=float)
        prev = -1
        last = -1
        for _ in range(remaining):
            cand = np.where(np.array(active) & ~added, weights, -np.inf)
            ops += n
            last = int(np.argmax(cand))
            added[last] = True
            if _ == remaining - 1:
                cut = float(weights[last])
                if cut < best_value:
                    best_value = cut
                    side = [1] * n
                    for v in groups[last]:
                        side[v] = 0
                    best_side = side
                # merge last into prev
                W[prev, :] += W[last, :]
                W[:, prev] += W[:, last]
                W[prev, prev] = 0.0
                ops += 2 * n
                groups[prev].extend(groups[last])
                active[last] = False
                remaining -= 1
            else:
                weights += W[last, :]
                ops += n
                prev = last
    return best_value, best_side, ops


def _stoer_wagner_pure(n, edges):
    W = [[0.0] * n for _ in range(n)]
    for (u, v, w) in edges:
        if u != v:
            W[u][v] += w
            W[v][u] += w
    groups = [[i] for i in range(n)]
    active = [True] * n
    ops = 0
    best_value = float("inf")
    best_side = None
    remaining = n
    while remaining > 1:
        added = [False] * n
        weights = [0.0] * n
        prev = -1
        last = -1
        for step in range(remaining):
            last = -1
            for i in range(n):
                ops += 1
                if active[i] and not added[i] and (last < 0 or weights[i] > weights[last]):
                    last = i
            added[last] = True
            if step == remaining - 1:
                if weights[last] < best_value:
                    best_value = weights[last]
                    side = [1] * n
                    for v in groups[last]:
                        side[v] = 0
                    best_side = side
                for i in range(n):
                    ops += 1
                    W[prev][i] += W[last][i]
                    W[i][prev] += W[i][last]
                W[prev][prev] = 0.0
                groups[prev].extend(groups[last])
                active[last] = False
                remaining -= 1
            else:
                for i in range(n):
                    ops += 1
                    weights[i] += W[last][i]
                prev = last
    return best_value, best_side, ops


# ---------------------------------------------------------------- Gomory-Hu

def gomory_hu(n, edges):
    """All-pairs minimum cuts. Returns (tree_edges, all_pairs, ops).

    Recursive group contraction: each step picks a group with at least
    two vertices, contracts every other group to one supernode, runs one
    maximum flow, splits the group by the cut, and reattaches the
    group's tree edges to the side their neighbour fell on.
    """
    if n < 2:
        return [], {}, 0
    groups = {0: list(range(n))}          # gid -> vertices
    tree = {0: []}                        # gid -> [(neighbour_gid, weight)]
    next_gid = 1
    ops = 0
    while True:
        gid = next((g for g, vs in groups.items() if len(vs) >= 2), None)
        if gid is None:
            break
        members = groups[gid]
        s, t = members[0], members[1]
        # contraction map: members stay individual, other groups collapse
        node_of = {}
        for v in members:
            node_of[v] = len(node_of)
        rep_of_group = {}
        for g, vs in groups.items():
            if g == gid:
                continue
            rep_of_group[g] = len(node_of)
            for v in vs:
                node_of[v] = rep_of_group[g]
        cn = len(node_of)
        cedges = []
        for (u, v, w) in edges:
            cu, cv = node_of[u], node_of[v]
            if cu != cv and w > 0:
                cedges.append((cu, cv, w))
        flow, side, fops = min_st_cut(cn, cedges, node_of[s], node_of[t])
        ops += fops
        side_a = [v for v in members if side[node_of[v]] == 0]
        side_b = [v for v in members if side[node_of[v]] == 1]
        ga, gb = next_gid, next_gid + 1
        next_gid += 2
        groups[ga] = side_a
        groups[gb] = side_b
        tree[ga] = [(gb, flow)]
        tree[gb] = [(ga, flow)]
        for (nbr, wgt) in tree[gid]:
            # neighbour supernode fell on side 0 -> attach to ga, else gb
            attach = ga if side[rep_of_group[nbr]] == 0 else gb
            tree[attach].append((nbr, wgt))
            tree[nbr] = [(attach if x == gid else x, w2) for (x, w2) in tree[nbr]]
        del groups[gid]
        del tree[gid]
    # groups are singletons now; build vertex tree
    vertex_of = {g: vs[0] for g, vs in groups.items()}
    tree_edges = []
    tree_adj = [[] for _ in range(n)]
    for g, nbrs in tree.items():
        for (nbr, wgt) in nbrs:
            if g < nbr:
                a, b = vertex_of[g], vertex_of[nbr]
                tree_edges.append((a, b, wgt))
                tree_adj[a].append((b, wgt))
                tree_adj[b].append((a, wgt))
    all_pairs = {}
    for s in range(n):
        # min edge on tree path from s: DFS carrying bottleneck
        best = {s: float("inf")}
        stack = [s]
        parent = {s: -1}
        order = [s]
        while stack:
            u = stack.pop()
            for (v, wgt) in tree_adj[u]:
                if v not in parent:
                    parent[v] = u
                    best[v] = min(best[u], wgt)
                    stack.append(v)
                    order.append(v)
        for t in range(s + 1, n):
            all_pairs[(s, t)] = best[t]
    return tree_edges, all_pairs, ops


# ---------------------------------------------------------------- bounds

def spectral_maxcut_ub(n, edges):
    """UB = min(total positive weight, n/4 * lambda_max(L)).

    lambda_max is bounded above by Rayleigh quotient + residual norm of
    a power-iteration vector, so the bound is guaranteed, not estimated.
    """
    total_pos = sum(w for (_u, _v, w) in edges if w > 0)
    if any(w < 0 for (_u, _v, w) in edges) or n == 0:
        return total_pos, 0
    adj = adjacency(n, edges)
    deg = [sum(w for (_v, w) in adj[i]) for i in range(n)]
    x = [math.sin(12.9898 * (i + 1)) for i in range(n)]
    norm = math.sqrt(sum(v * v for v in x)) or 1.0
    x = [v / norm for v in x]
    ops = 0
    theta = 0.0
    residual = float("inf")
    for _ in range(500):
        y = [deg[i] * x[i] - sum(w * x[v] for (v, w) in adj[i]) for i in range(n)]
        ops += n + 2 * len(edges)
        theta = sum(x[i] * y[i] for i in range(n))
        residual = math.sqrt(sum((y[i] - theta * x[i]) ** 2 for i in range(n)))
        ynorm = math.sqrt(sum(v * v for v in y))
        if ynorm <= EPS or residual <= 1e-10 * max(1.0, abs(theta)):
            break
        x = [v / ynorm for v in y]
    lambda_ub = theta + residual
    ub = min(total_pos, n / 4.0 * lambda_ub)
    return ub * (1.0 + 1e-9), ops


# ---------------------------------------------------------------- heuristics

def maxcut_local_search(n, edges, seed, starts=8):
    adj = adjacency(n, edges)
    rng = random.Random(seed)
    ops = 0
    best_side, best_value = None, -float("inf")
    for start in range(starts):
        if start == 0:
            side = [0] * n
            order = sorted(range(n), key=lambda v: -sum(w for (_x, w) in adj[v]))
            for v in order:
                w0 = sum(w for (u, w) in adj[v] if side[u] == 0 and u != v)
                w1 = sum(w for (u, w) in adj[v] if side[u] == 1)
                side[v] = 0 if w1 >= w0 else 1
                ops += len(adj[v])
        else:
            side = [rng.randrange(2) for _ in range(n)]
        improved = True
        while improved:
            improved = False
            best_gain, best_v = EPS, -1
            for v in range(n):
                internal = crossing = 0.0
                for (u, w) in adj[v]:
                    if side[u] == side[v]:
                        internal += w
                    else:
                        crossing += w
                ops += 1
                gain = internal - crossing
                if gain > best_gain:
                    best_gain, best_v = gain, v
            if best_v >= 0:
                side[best_v] ^= 1
                improved = True
        value = cut_value(edges, side)
        if value > best_value:
            best_value, best_side = value, list(side)
    return best_value, best_side, ops


def bisection_local_search(n, edges, seed, starts=6):
    adj = adjacency(n, edges)
    wmat = {}
    for (u, v, w) in edges:
        wmat[(u, v)] = wmat.get((u, v), 0.0) + w
        wmat[(v, u)] = wmat.get((v, u), 0.0) + w
    rng = random.Random(seed)
    ops = 0
    size_a = (n + 1) // 2
    best_side, best_value = None, float("inf")
    for _ in range(starts):
        perm = list(range(n))
        rng.shuffle(perm)
        side = [1] * n
        for v in perm[:size_a]:
            side[v] = 0
        improved = True
        while improved:
            improved = False
            # D(v) = external - internal weight
            D = [0.0] * n
            for v in range(n):
                ext = internal = 0.0
                for (u, w) in adj[v]:
                    if side[u] == side[v]:
                        internal += w
                    else:
                        ext += w
                D[v] = ext - internal
                ops += 1
            best_gain, best_pair = EPS, None
            for a in range(n):
                if side[a] != 0:
                    continue
                for b in range(n):
                    if side[b] != 1:
                        continue
                    ops += 1
                    gain = D[a] + D[b] - 2.0 * wmat.get((a, b), 0.0)
                    if gain > best_gain:
                        best_gain, best_pair = gain, (a, b)
            if best_pair is not None:
                a, b = best_pair
                side[a], side[b] = 1, 0
                improved = True
        value = cut_value(edges, side)
        if value < best_value:
            best_value, best_side = value, list(side)
    return best_value, best_side, ops


def multiway_isolating(n, edges, terminals):
    """Isolating cuts heuristic + lower bound = half their sum."""
    k = len(terminals)
    ops = 0
    isolating_values = []
    removed = set()
    edge_index = {}
    for i, (u, v, w) in enumerate(edges):
        edge_index.setdefault((min(u, v), max(u, v)), []).append(i)
    for ti, term in enumerate(terminals):
        others = [t for j, t in enumerate(terminals) if j != ti]
        # contract other terminals into one supernode n
        def node_of(v, others=others):
            return n if v in others else v
        cedges = []
        for (u, v, w) in edges:
            cu, cv = node_of(u), node_of(v)
            if cu != cv:
                cedges.append((cu, cv, w))
        flow, side, fops = min_st_cut(n + 1, cedges, term, n)
        ops += fops
        isolating_values.append(flow)
        for i, (u, v, w) in enumerate(edges):
            if side[node_of(u)] != side[node_of(v)]:
                removed.add(i)
    # components after removing the union; label by terminal inside,
    # unlabelled components take label 0, then local label improvement
    adj = [[] for _ in range(n)]
    for i, (u, v, w) in enumerate(edges):
        if i not in removed:
            adj[u].append(v)
            adj[v].append(u)
    labels = [-1] * n
    for ti, term in enumerate(terminals):
        if labels[term] >= 0:
            continue
        labels[term] = ti
        dq = deque([term])
        while dq:
            u = dq.popleft()
            for v in adj[u]:
                if labels[v] < 0:
                    labels[v] = ti
                    dq.append(v)
    labels = [0 if x < 0 else x for x in labels]
    for ti, term in enumerate(terminals):
        labels[term] = ti
    labels, imp_ops = _multiway_label_improve(n, edges, labels, terminals)
    ops += imp_ops
    value = label_cut_value(edges, labels)
    lb = sum(isolating_values) / 2.0
    return value, labels, lb, ops


def _multiway_label_improve(n, edges, labels, terminals):
    adj = adjacency(n, edges)
    fixed = set(terminals)
    k = len(terminals)
    ops = 0
    improved = True
    while improved:
        improved = False
        for v in range(n):
            if v in fixed:
                continue
            cost = [0.0] * k
            for (u, w) in adj[v]:
                for lab in range(k):
                    if lab != labels[u]:
                        cost[lab] += w
            ops += 1
            best_lab = min(range(k), key=lambda lab: cost[lab])
            if cost[best_lab] < cost[labels[v]] - EPS:
                labels[v] = best_lab
                improved = True
    return labels, ops


def sparsest_local_search(n, edges, seed, starts=8):
    adj = adjacency(n, edges)
    rng = random.Random(seed)
    ops = 0

    def ratio(side):
        size = sum(1 for x in side if x == 0)
        denom = min(size, n - size)
        if denom == 0:
            return float("inf")
        return cut_value(edges, side) / denom

    best_side, best_value = None, float("inf")
    starts_list = []
    _gv, gside, _ops = global_min_cut(n, edges)
    ops += _ops
    starts_list.append(gside)
    for _ in range(starts - 1):
        side = [rng.randrange(2) for _ in range(n)]
        if all(x == side[0] for x in side):
            side[0] ^= 1
        starts_list.append(side)
    for side in starts_list:
        side = list(side)
        current = ratio(side)
        improved = True
        while improved:
            improved = False
            for v in range(n):
                side[v] ^= 1
                ops += 1
                r = ratio(side)
                if r < current - EPS:
                    current = r
                    improved = True
                else:
                    side[v] ^= 1
        if current < best_value:
            best_value, best_side = current, list(side)
    return best_value, best_side, ops


# ---------------------------------------------------------------- exact search

def _order_by_degree(n, edges, fixed_first=()):
    adj = adjacency(n, edges)
    deg = [sum(w for (_u, w) in adj[v]) for v in range(n)]
    rest = [v for v in range(n) if v not in fixed_first]
    rest.sort(key=lambda v: -deg[v])
    return list(fixed_first) + rest, adj


def maxcut_branch_and_bound(n, edges, best_value, best_side, node_budget):
    order, adj = _order_by_degree(n, edges, fixed_first=(0,) if n else ())
    total = sum(w for (_u, _v, w) in edges)
    side = [-1] * n
    w_to = [[0.0, 0.0] for _ in range(n)]   # weight to assigned side 0 / 1
    state = {"nodes": 0, "best": best_value, "best_side": list(best_side),
             "complete": True}

    def rec(idx, current_cut, decided):
        if state["nodes"] >= node_budget:
            state["complete"] = False
            return
        state["nodes"] += 1
        if idx == n:
            if current_cut > state["best"] + EPS:
                state["best"] = current_cut
                state["best_side"] = list(side)
            return
        # bound: current + sum over unassigned of max(w0, w1)
        #        + weight of edges with both ends unassigned
        bound = current_cut + (total - decided)
        for v in order[idx:]:
            w0, w1 = w_to[v]
            bound -= min(w0, w1)
        if bound <= state["best"] + EPS:
            return
        v = order[idx]
        choices = (0,) if idx == 0 else (0, 1)
        # try the locally better side first
        if len(choices) == 2 and w_to[v][0] > w_to[v][1]:
            choices = (1, 0)
        for s in choices:
            side[v] = s
            add_cut = w_to[v][1 - s]
            add_decided = w_to[v][0] + w_to[v][1]
            for (u, w) in adj[v]:
                if side[u] < 0:
                    w_to[u][s] += w
            rec(idx + 1, current_cut + add_cut, decided + add_decided)
            for (u, w) in adj[v]:
                if side[u] < 0 and u != v:
                    w_to[u][s] -= w
            side[v] = -1
            if not state["complete"]:
                return

    rec(0, 0.0, 0.0)
    return state["best"], state["best_side"], state["nodes"], state["complete"]


def bisection_branch_and_bound(n, edges, best_value, best_side, node_budget):
    order, adj = _order_by_degree(n, edges, fixed_first=(0,) if n else ())
    cap = (n + 1) // 2
    side = [-1] * n
    w_to = [[0.0, 0.0] for _ in range(n)]
    state = {"nodes": 0, "best": best_value, "best_side": list(best_side),
             "complete": True}

    def rec(idx, current_cut, count0):
        if state["nodes"] >= node_budget:
            state["complete"] = False
            return
        state["nodes"] += 1
        if idx == n:
            if current_cut < state["best"] - EPS:
                state["best"] = current_cut
                state["best_side"] = list(side)
            return
        # lower bound: current + sum over unassigned of min(w0, w1)
        bound = current_cut
        for v in order[idx:]:
            bound += min(w_to[v][0], w_to[v][1])
        if bound >= state["best"] - EPS:
            return
        v = order[idx]
        remaining_after = n - idx - 1
        choices = []
        if idx == 0:
            choices = [0]
        else:
            if count0 < cap:
                choices.append(0)
            if (idx - count0) < cap and (count0 + remaining_after) >= (n - cap):
                choices.append(1)
            if count0 + remaining_after < (n - cap):
                choices = [0] if count0 < cap else []
        # try cheaper side first
        choices.sort(key=lambda s: w_to[v][1 - s])
        for s in choices:
            side[v] = s
            add_cut = w_to[v][1 - s]
            for (u, w) in adj[v]:
                if side[u] < 0:
                    w_to[u][s] += w
            rec(idx + 1, current_cut + add_cut, count0 + (1 if s == 0 else 0))
            for (u, w) in adj[v]:
                if side[u] < 0 and u != v:
                    w_to[u][s] -= w
            side[v] = -1
            if not state["complete"]:
                return

    rec(0, 0.0, 0)
    return state["best"], state["best_side"], state["nodes"], state["complete"]


def multiway_branch_and_bound(n, edges, terminals, best_value, best_labels,
                              node_budget):
    k = len(terminals)
    fixed = {term: i for i, term in enumerate(terminals)}
    order, adj = _order_by_degree(n, edges)
    order = [v for v in order if v not in fixed]
    labels = [-1] * n
    for term, lab in fixed.items():
        labels[term] = lab
    w_to = [[0.0] * k for _ in range(n)]
    for (u, v, w) in edges:
        if labels[u] >= 0 and labels[v] < 0:
            w_to[v][labels[u]] += w
        if labels[v] >= 0 and labels[u] < 0:
            w_to[u][labels[v]] += w
    base_cut = sum(w for (u, v, w) in edges
                   if labels[u] >= 0 and labels[v] >= 0 and labels[u] != labels[v])
    state = {"nodes": 0, "best": best_value, "best_labels": list(best_labels),
             "complete": True}

    def rec(idx, current_cut):
        if state["nodes"] >= node_budget:
            state["complete"] = False
            return
        state["nodes"] += 1
        if idx == len(order):
            if current_cut < state["best"] - EPS:
                state["best"] = current_cut
                state["best_labels"] = list(labels)
            return
        bound = current_cut
        for v in order[idx:]:
            tot = sum(w_to[v])
            bound += tot - max(w_to[v])
        if bound >= state["best"] - EPS:
            return
        v = order[idx]
        tot = sum(w_to[v])
        choices = sorted(range(k), key=lambda lab: tot - w_to[v][lab])
        for lab in choices:
            labels[v] = lab
            add_cut = tot - w_to[v][lab]
            for (u, w) in adj[v]:
                if labels[u] < 0:
                    w_to[u][lab] += w
            rec(idx + 1, current_cut + add_cut)
            for (u, w) in adj[v]:
                if labels[u] < 0 and u != v:
                    w_to[u][lab] -= w
            labels[v] = -1
            if not state["complete"]:
                return

    rec(0, base_cut)
    return state["best"], state["best_labels"], state["nodes"], state["complete"]


def sparsest_brute_force(n, edges, node_budget):
    """Exact sparsest cut by subset enumeration; predicted cost 2^(n-1)."""
    predicted = 2 ** (n - 1) if n >= 1 else 1
    if predicted > node_budget:
        return None, None, 0, False
    adj = adjacency(n, edges)
    deg = [sum(w for (_u, w) in adj[v]) for v in range(n)]
    best_value, best_side = float("inf"), None
    ops = 0
    # masks over vertices 1..n-1 joining vertex 0's side; exclude full set
    for mask in range(2 ** (n - 1)):
        ops += 1
        side = [0] * n
        size = 1
        for i in range(1, n):
            if mask & (1 << (i - 1)):
                side[i] = 0
                size += 1
            else:
                side[i] = 1
        if size == n:
            continue
        denom = min(size, n - size)
        value = cut_value(edges, side) / denom
        if value < best_value - EPS:
            best_value, best_side = value, list(side)
    return best_value, best_side, ops, True


# ---------------------------------------------------------------- router

def solve(n, edges, question, seed=0, delta_max=0.01, node_budget=200000,
          force_exact=False, s=0, t=None, terminals=None):
    if t is None:
        t = n - 1
    if terminals is None:
        terminals = [0, n // 2, n - 1]
    coords = coordinates(n, edges)
    result = {"question": question, "coordinates": coords}

    def finish(value, bound, bound_kind, door, exact, ops, partition,
               cert_delta=None, cert_value=None):
        if bound_kind == "UB":
            delta = (bound - value) / bound if bound > EPS else 0.0
        else:
            delta = (value - bound) / value if value > EPS else 0.0
        delta = max(0.0, delta)
        if delta <= 1e-9:
            exact = True
            delta = 0.0
        result.update({
            "value": value, "bound": bound, "bound_kind": bound_kind,
            "delta_cert": delta, "door": door, "exact": exact,
            "censored": (not exact) and delta > delta_max,
            "operations": ops, "partition": partition,
            "certificate_delta": delta if cert_delta is None else cert_delta,
            "certificate_value": value if cert_value is None else cert_value,
        })
        return result

    if question == "min_st":
        value, side, ops = min_st_cut(n, edges, s, t)
        return finish(value, value, "LB", "flow", True, ops, side)
    if question == "global_min":
        value, side, ops = global_min_cut(n, edges)
        return finish(value, value, "LB", "stoer_wagner", True, ops, side)

    if question == "max_cut":
        coloring = bipartite_coloring(n, edges)
        if coloring is not None and all(w >= 0 for (_u, _v, w) in edges) \
                and not force_exact:
            value = cut_value(edges, coloring)
            return finish(value, value, "UB", "bipartite_island", True,
                          n + len(edges), coloring)
        value, side, ops = maxcut_local_search(n, edges, seed)
        ub, bops = spectral_maxcut_ub(n, edges)
        ops += bops
        ub = max(ub, value)
        delta = (ub - value) / ub if ub > EPS else 0.0
        if not force_exact and delta <= delta_max:
            return finish(value, ub, "UB", "certificate", delta <= 1e-12,
                          ops, side)
        bvalue, bside, nodes, complete = maxcut_branch_and_bound(
            n, edges, value, side, node_budget)
        ops += nodes
        if complete:
            return finish(bvalue, bvalue, "UB", "branch_and_bound", True,
                          ops, bside, cert_delta=delta, cert_value=value)
        return finish(bvalue, ub, "UB", "certificate+bnb_censored", False,
                      ops, bside, cert_delta=delta, cert_value=value)

    if question == "min_bisection":
        value, side, ops = bisection_local_search(n, edges, seed)
        gvalue, _gside, gops = global_min_cut(n, edges)
        ops += gops
        lb = min(gvalue, value) * (1.0 - 1e-9)
        delta = (value - lb) / value if value > EPS else 0.0
        if not force_exact and delta <= delta_max:
            return finish(value, lb, "LB", "certificate", delta <= 1e-12,
                          ops, side)
        bvalue, bside, nodes, complete = bisection_branch_and_bound(
            n, edges, value, side, node_budget)
        ops += nodes
        if complete:
            return finish(bvalue, bvalue, "LB", "branch_and_bound", True,
                          ops, bside, cert_delta=delta, cert_value=value)
        return finish(bvalue, lb, "LB", "certificate+bnb_censored", False,
                      ops, bside, cert_delta=delta, cert_value=value)

    if question == "multiway":
        value, labels, lb, ops = multiway_isolating(n, edges, terminals)
        # a few seeded random-label starts through local improvement
        rng = random.Random(seed)
        for _ in range(4):
            trial = [rng.randrange(len(terminals)) for _ in range(n)]
            for i, term in enumerate(terminals):
                trial[term] = i
            trial, iops = _multiway_label_improve(n, edges, trial, terminals)
            ops += iops
            tvalue = label_cut_value(edges, trial)
            if tvalue < value:
                value, labels = tvalue, trial
        lb = min(lb, value) * (1.0 - 1e-9)
        delta = (value - lb) / value if value > EPS else 0.0
        if not force_exact and delta <= delta_max:
            return finish(value, lb, "LB", "certificate", delta <= 1e-12,
                          ops, labels)
        bvalue, blabels, nodes, complete = multiway_branch_and_bound(
            n, edges, terminals, value, labels, node_budget)
        ops += nodes
        if complete:
            return finish(bvalue, bvalue, "LB", "branch_and_bound", True,
                          ops, blabels, cert_delta=delta, cert_value=value)
        return finish(bvalue, lb, "LB", "certificate+bnb_censored", False,
                      ops, blabels, cert_delta=delta, cert_value=value)

    if question == "sparsest":
        value, side, ops = sparsest_local_search(n, edges, seed)
        gvalue, _gside, gops = global_min_cut(n, edges)
        ops += gops
        denom_cap = max(1, n // 2)
        lb = min(gvalue / denom_cap, value) * (1.0 - 1e-9)
        delta = (value - lb) / value if value > EPS else 0.0
        if not force_exact and delta <= delta_max:
            return finish(value, lb, "LB", "certificate", delta <= 1e-12,
                          ops, side)
        bvalue, bside, bops, complete = sparsest_brute_force(
            n, edges, node_budget)
        ops += bops
        if complete:
            return finish(bvalue, bvalue, "LB", "brute_force", True,
                          ops, bside, cert_delta=delta, cert_value=value)
        return finish(value, lb, "LB", "certificate+exact_closed", False,
                      ops, side, cert_delta=delta, cert_value=value)

    raise ValueError(f"unknown question: {question}")


QUESTIONS = ["min_st", "global_min", "max_cut", "min_bisection",
             "multiway", "sparsest"]

if __name__ == "__main__":
    demo_edges = [(0, 1, 3.0), (1, 2, 2.0), (2, 3, 3.0), (0, 3, 1.0),
                  (0, 2, 2.0), (1, 3, 2.0)]
    for q in QUESTIONS:
        r = solve(4, demo_edges, q, seed=1)
        print(q, round(r["value"], 4), "bound", round(r["bound"], 4),
              "delta_cert", round(r["delta_cert"], 4), r["door"],
              "exact", r["exact"], "ops", r["operations"])
