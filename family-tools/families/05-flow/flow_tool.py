#!/usr/bin/env python3
"""Flow family — one working tool, every answer with its certificate.

Doors (all exact, Python stdlib only):
  max_flow            Dinic; certificate = min cut (reachable set),
                      cut capacity == flow value, delta = 0.
  min_cost_flow       successive shortest paths with potentials
                      (negative edge costs allowed, no negative cycles);
                      certificate = potentials with non-negative
                      reduced costs on every residual edge.
  circulation         lower bounds + node demands, reduced to max flow;
                      certificate = the feasible flow itself, or the
                      residual cut when infeasible.
  bipartite_matching  certificate = Koenig minimum vertex cover,
                      |cover| == |matching|.
  disjoint_paths      edge- or vertex-disjoint s-t paths (Menger);
                      certificate = the unit-capacity min cut.
  gomory_hu           all-pairs minimum cuts (undirected) from n-1
                      flows; certificate = tree edge weights, each
                      pair's answer is the minimum edge on its path.
  max_flow_general    multi-source / multi-sink / vertex capacities
                      by splitting, same cut certificate.
  sensitivity         which saturated edges raise the value when given
                      one more unit of capacity (exact recompute).
  route               names the door for a cell, or the hard shore and
                      its theorem. Never approximates silently.

Run directly for a small demonstration.
"""
from collections import deque
import heapq

INF = 10 ** 18


class Dinic:
    def __init__(self, n):
        self.n = n
        self.graph = [[] for _ in range(n)]  # edge: [to, rev, cap, cost, id]

    def add_edge(self, u, v, cap, cost=0, eid=-1):
        fwd = [v, None, cap, cost, eid]
        rev = [u, fwd, 0, -cost, -1]
        fwd[1] = rev
        self.graph[u].append(fwd)
        self.graph[v].append(rev)
        return fwd

    def bfs_level(self, s, t):
        self.level = [-1] * self.n
        self.level[s] = 0
        q = deque([s])
        while q:
            u = q.popleft()
            for e in self.graph[u]:
                if e[2] > 0 and self.level[e[0]] < 0:
                    self.level[e[0]] = self.level[u] + 1
                    q.append(e[0])
        return self.level[t] >= 0

    def dfs(self, u, t, f):
        if u == t:
            return f
        while self.it[u] < len(self.graph[u]):
            e = self.graph[u][self.it[u]]
            if e[2] > 0 and self.level[e[0]] == self.level[u] + 1:
                pushed = self.dfs(e[0], t, min(f, e[2]))
                if pushed:
                    e[2] -= pushed
                    e[1][2] += pushed
                    return pushed
            self.it[u] += 1
        return 0

    def max_flow(self, s, t):
        flow = 0
        import sys
        sys.setrecursionlimit(1000000)
        while self.bfs_level(s, t):
            self.it = [0] * self.n
            while True:
                pushed = self.dfs(s, t, INF)
                if not pushed:
                    break
                flow += pushed
        return flow

    def reachable(self, s):
        seen = [False] * self.n
        seen[s] = True
        q = deque([s])
        while q:
            u = q.popleft()
            for e in self.graph[u]:
                if e[2] > 0 and not seen[e[0]]:
                    seen[e[0]] = True
                    q.append(e[0])
        return seen


def max_flow(n, edges, s, t):
    """edges: list of (u, v, cap). Returns value, per-edge flow, and the
    min-cut certificate (reachable set, cut edges, cut capacity, delta)."""
    dinic = Dinic(n)
    refs = [dinic.add_edge(u, v, cap, eid=i) for i, (u, v, cap) in enumerate(edges)]
    value = dinic.max_flow(s, t)
    flows = [edges[i][2] - refs[i][2] for i in range(len(edges))]
    reach = dinic.reachable(s)
    cut_edges = [i for i, (u, v, cap) in enumerate(edges) if reach[u] and not reach[v]]
    cut_capacity = sum(edges[i][2] for i in cut_edges)
    delta = (cut_capacity - value) / max(1, cut_capacity)
    return {"value": value, "flows": flows, "reachable": reach,
            "cut_edges": cut_edges, "cut_capacity": cut_capacity, "delta": delta}


def check_flow_certificate(n, edges, flows, s, t, reachable):
    """Independent check: capacities, conservation, and cut equality.
    Returns (ok, delta, reason). This is V: it trusts nothing."""
    if len(flows) != len(edges):
        return False, None, "flow length"
    balance = [0] * n
    for (u, v, cap), f in zip(edges, flows):
        if f < 0 or f > cap:
            return False, None, "capacity"
        balance[u] -= f
        balance[v] += f
    for v in range(n):
        if v not in (s, t) and balance[v] != 0:
            return False, None, "conservation"
    value = -balance[s]
    if balance[t] != value:
        return False, None, "source/sink balance"
    if not reachable[s] or reachable[t]:
        return False, None, "cut sides"
    cut_capacity = sum(cap for (u, v, cap) in edges if reachable[u] and not reachable[v])
    delta = (cut_capacity - value) / max(1, cut_capacity)
    if cut_capacity != value:
        return False, delta, "cut != value"
    return True, delta, "ok"


def min_cost_flow(n, edges, s, t, demand=None):
    """edges: list of (u, v, cap, cost). Sends `demand` units (default:
    as many as possible) at minimum total cost. Negative costs allowed;
    no negative cycles. Certificate: potentials making every residual
    reduced cost >= 0, which proves optimality for the value sent."""
    dinic = Dinic(n)
    refs = [dinic.add_edge(u, v, cap, cost, eid=i)
            for i, (u, v, cap, cost) in enumerate(edges)]
    # Initial potentials by Bellman-Ford (handles negative costs).
    potential = [0] * n
    for _ in range(n):
        updated = False
        for u in range(n):
            for e in dinic.graph[u]:
                if e[2] > 0 and potential[e[0]] > potential[u] + e[3]:
                    potential[e[0]] = potential[u] + e[3]
                    updated = True
        if not updated:
            break
    want = INF if demand is None else demand
    sent = 0
    while sent < want:
        dist = [INF] * n
        prev = [None] * n
        dist[s] = 0
        pq = [(0, s)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            for e in dinic.graph[u]:
                if e[2] > 0:
                    nd = d + e[3] + potential[u] - potential[e[0]]
                    if nd < dist[e[0]]:
                        dist[e[0]] = nd
                        prev[e[0]] = (u, e)
                        heapq.heappush(pq, (nd, e[0]))
        if dist[t] == INF:
            break
        for v in range(n):
            if dist[v] < INF:
                potential[v] += dist[v]
        add = want - sent
        v = t
        while v != s:
            u, e = prev[v]
            add = min(add, e[2])
            v = u
        v = t
        while v != s:
            u, e = prev[v]
            e[2] -= add
            e[1][2] += add
            v = u
        sent += add
    flows = [edges[i][2] - refs[i][2] for i in range(len(edges))]
    cost = sum(f * edges[i][3] for i, f in enumerate(flows))
    # Certificate potentials: Bellman-Ford on the residual graph from a
    # virtual source (all-zero start) gives reduced costs >= 0 iff the
    # residual graph has no negative cycle, i.e. the flow is optimal
    # for its value.
    cert = [0] * n
    for _ in range(n):
        updated = False
        for u in range(n):
            for e in dinic.graph[u]:
                if e[2] > 0 and cert[e[0]] > cert[u] + e[3]:
                    cert[e[0]] = cert[u] + e[3]
                    updated = True
        if not updated:
            break
    min_reduced = min((e[3] + cert[u] - cert[e[0]]
                       for u in range(n) for e in dinic.graph[u] if e[2] > 0),
                      default=0)
    return {"value": sent, "cost": cost, "flows": flows,
            "potentials": cert, "min_reduced_cost": min_reduced,
            "demand_met": demand is None or sent == demand}


def circulation(n, edges, demands=None):
    """edges: list of (u, v, lower, upper). demands[v] = required net
    inflow (inflow - outflow) at v, default 0. Returns a feasible flow
    within [lower, upper] meeting demands, or infeasible with the
    residual cut of the reduction as certificate."""
    demands = demands or [0] * n
    bal = [-demands[v] for v in range(n)]
    for (u, v, lo, hi) in edges:
        bal[u] -= lo
        bal[v] += lo
    ss, tt = n, n + 1
    dinic = Dinic(n + 2)
    refs = [dinic.add_edge(u, v, hi - lo, eid=i)
            for i, (u, v, lo, hi) in enumerate(edges)]
    need = 0
    for v in range(n):
        if bal[v] > 0:
            dinic.add_edge(ss, v, bal[v])
            need += bal[v]
        elif bal[v] < 0:
            dinic.add_edge(v, tt, -bal[v])
    sent = dinic.max_flow(ss, tt)
    if sent < need:
        return {"feasible": False, "reachable": dinic.reachable(ss),
                "sent": sent, "need": need}
    flows = [edges[i][2] + (edges[i][3] - edges[i][2] - refs[i][2])
             for i in range(len(edges))]
    return {"feasible": True, "flows": flows}


def bipartite_matching(n_left, n_right, edges):
    """edges: list of (i, j). Certificate: Koenig minimum vertex cover
    with |cover| == |matching|."""
    n = 2 + n_left + n_right
    s, t = 0, n - 1
    dinic = Dinic(n)
    for i in range(n_left):
        dinic.add_edge(s, 1 + i, 1)
    for j in range(n_right):
        dinic.add_edge(1 + n_left + j, t, 1)
    refs = {}
    for (i, j) in edges:
        refs[(i, j)] = dinic.add_edge(1 + i, 1 + n_left + j, 1)
    value = dinic.max_flow(s, t)
    matching = [(i, j) for (i, j), e in refs.items() if e[2] == 0]
    # Alternating reachability from free left vertices (Koenig).
    matched_left = {i for i, _ in matching}
    matched_right = {j: i for i, j in matching}
    adj = {}
    for (i, j) in edges:
        adj.setdefault(i, []).append(j)
    seen_left, seen_right = set(), set()
    q = deque()
    for i in range(n_left):
        if i not in matched_left:
            seen_left.add(i)
            q.append(("L", i))
    while q:
        side, x = q.popleft()
        if side == "L":
            for j in adj.get(x, []):
                if (x, j) not in matching and j not in seen_right:
                    seen_right.add(j)
                    q.append(("R", j))
        else:
            i = matched_right.get(x)
            if i is not None and i not in seen_left:
                seen_left.add(i)
                q.append(("L", i))
    cover_left = [i for i in range(n_left) if i not in seen_left]
    cover_right = [j for j in range(n_right) if j in seen_right]
    return {"matching": matching, "size": value,
            "cover_left": cover_left, "cover_right": cover_right,
            "cover_size": len(cover_left) + len(cover_right)}


def disjoint_paths(n, edges, s, t, vertex=False):
    """Maximum set of edge-disjoint (or vertex-disjoint) s-t paths.
    edges: list of (u, v) directed. Certificate: unit min cut value."""
    if vertex:
        # split v into v_in -> v_out capacity 1 (s, t unlimited)
        def vin(v): return 2 * v
        def vout(v): return 2 * v + 1
        split = [(vin(v), vout(v), INF if v in (s, t) else 1) for v in range(n)]
        arcs = [(vout(u), vin(v), 1) for (u, v) in edges]
        all_edges = split + arcs
        res = max_flow(2 * n, all_edges, vout(s), vin(t))
        flow_arcs = [(edges[i], res["flows"][n + i]) for i in range(len(edges))]
    else:
        all_edges = [(u, v, 1) for (u, v) in edges]
        res = max_flow(n, all_edges, s, t)
        flow_arcs = [(edges[i], res["flows"][i]) for i in range(len(edges))]
    # Cancel cycles in the support, then decompose into paths.
    support = {}
    for (u, v), f in flow_arcs:
        if f > 0:
            support.setdefault(u, []).append(v)
    paths = []
    for _ in range(res["value"]):
        path = [s]
        seen = {s: 0}
        u = s
        while u != t:
            nxt = None
            while support.get(u):
                cand = support[u].pop()
                if cand in seen and cand != t:
                    # a cycle: drop the loop from the path, keep going
                    idx = seen[cand]
                    for w in path[idx + 1:]:
                        seen.pop(w, None)
                    path = path[:idx + 1]
                    u = cand
                    nxt = cand
                    break
                nxt = cand
                break
            if nxt is None:
                break
            if nxt != u:
                path.append(nxt)
                seen[nxt] = len(path) - 1
                u = nxt
        if path[-1] == t:
            paths.append(path)
    return {"count": res["value"], "paths": paths,
            "cut_capacity": res["cut_capacity"], "delta": res["delta"]}


def gomory_hu(n, edges):
    """Undirected edges (u, v, cap). Returns the Gomory-Hu tree: n-1
    edges (u, v, w) such that every pair's min cut is the minimum w on
    their tree path. Built from n-1 max flows."""
    parent = [0] * n
    tree = []
    for s in range(1, n):
        t = parent[s]
        undirected = []
        for (u, v, cap) in edges:
            undirected.append((u, v, cap))
            undirected.append((v, u, cap))
        res = max_flow(n, undirected, s, t)
        reach = res["reachable"]
        for i in range(s + 1, n):
            if parent[i] == t and reach[i]:
                parent[i] = s
        if reach[parent[t]]:
            parent[s] = parent[t]
            parent[t] = s
            tree.append((s, t, res["value"]))
        else:
            tree.append((s, t, res["value"]))
    return {"tree": tree}


def gomory_hu_pair(tree, n, a, b):
    adj = [[] for _ in range(n)]
    for (u, v, w) in tree:
        adj[u].append((v, w))
        adj[v].append((u, w))
    stack = [(a, -1, INF)]
    seen = {a}
    while stack:
        u, p, best = stack.pop()
        if u == b:
            return best
        for (v, w) in adj[u]:
            if v != p and v not in seen:
                seen.add(v)
                stack.append((v, u, min(best, w)))
    return None


def max_flow_general(n, edges, sources, sinks, vertex_caps=None):
    """Multi-source / multi-sink / vertex capacities by splitting.
    Certificate: cut capacity in the transformed graph == value."""
    vertex_caps = vertex_caps or {}
    def vin(v): return 2 * v
    def vout(v): return 2 * v + 1
    ss, tt = 2 * n, 2 * n + 1
    all_edges = [(vin(v), vout(v), vertex_caps.get(v, INF)) for v in range(n)]
    all_edges += [(vout(u), vin(v), cap) for (u, v, cap) in edges]
    all_edges += [(ss, vin(v), INF) for v in sources]
    all_edges += [(vout(v), tt, INF) for v in sinks]
    res = max_flow(2 * n + 2, all_edges, ss, tt)
    res["transformed_edges"] = all_edges
    res["transformed_n"] = 2 * n + 2
    res["source"] = ss
    res["sink"] = tt
    return res


def sensitivity(n, edges, s, t):
    """For every saturated edge, does one more unit of capacity raise
    the max-flow value? Exact recompute per edge."""
    base = max_flow(n, edges, s, t)
    out = []
    for i, (u, v, cap) in enumerate(edges):
        if cap > 0 and base["flows"][i] == cap:
            bumped = list(edges)
            bumped[i] = (u, v, cap + 1)
            new_value = max_flow(n, bumped, s, t)["value"]
            out.append({"edge": i, "raises": new_value > base["value"],
                        "new_value": new_value})
    return {"value": base["value"], "saturated": out}


HARD_SHORE = {
    "integral_multicommodity_directed":
        ("hard shore", "NP-complete already for 2 commodities in directed "
         "graphs (Even-Itai-Shamir 1976); fractional relaxation is an LP"),
    "integral_multicommodity_undirected_k>=3":
        ("hard shore", "NP-hard for k>=3 commodities undirected; "
         "2 commodities undirected is polynomial (Hu), fractional is an LP"),
    "unsplittable_flow":
        ("hard shore", "NP-hard even on a path with two edges of demand "
         "structure (unsplittable flow); splittable relaxation is max flow"),
    "multiway_cut":
        ("hard shore", "NP-hard for k>=3 terminals (Dahlhaus et al.); "
         "k=2 is exactly min s-t cut"),
    "multicut":
        ("hard shore", "NP-hard even for pairs in undirected graphs; "
         "one pair is min cut"),
    "concave_cost_flow":
        ("hard shore", "NP-hard (concave costs); convex costs are "
         "polynomial by successive shortest paths on unit pieces"),
}

DOORS = {
    "max_flow": "Dinic + min-cut certificate, delta=0",
    "min_cut": "same door: reachable set in the residual graph",
    "min_cost_flow": "successive shortest paths with potentials + "
                     "reduced-cost certificate",
    "circulation_lower_bounds": "reduction to max flow",
    "bipartite_matching": "flow + Koenig cover certificate",
    "disjoint_paths": "unit capacities + Menger cut certificate",
    "all_pairs_min_cut": "Gomory-Hu tree, n-1 flows",
    "multi_source_sink": "super-source/sink splitting",
    "vertex_capacities": "vertex splitting",
    "fractional_multicommodity": "linear program (polynomial); "
                                 "named next step: LP door in the tool",
    "flow_over_time": "time-expanded network, then max flow",
    "generalized_flow": "linear program (polynomial); gains break the "
                        "cut certificate, named next step",
}


def route(kind):
    """Name the door for a cell, or the hard shore and its theorem."""
    if kind in DOORS:
        return {"cell": kind, "status": "polynomial door", "route": DOORS[kind]}
    if kind in HARD_SHORE:
        status, theorem = HARD_SHORE[kind]
        return {"cell": kind, "status": status, "route": theorem}
    return {"cell": kind, "status": "unclassified",
            "route": "not in the closure map; classify before solving"}


if __name__ == "__main__":
    edges = [(0, 1, 10), (0, 2, 10), (1, 2, 2), (1, 3, 4), (2, 4, 9),
             (3, 5, 10), (4, 3, 6), (4, 5, 10)]
    res = max_flow(6, edges, 0, 5)
    print("max flow value", res["value"], "cut capacity", res["cut_capacity"],
          "delta", res["delta"])
    print("certificate ok:", check_flow_certificate(
        6, edges, res["flows"], 0, 5, res["reachable"]))
    print(route("integral_multicommodity_directed"))
