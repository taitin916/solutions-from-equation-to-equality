#!/usr/bin/env python3
"""Vertex Cover family — one working tool.

Closure map in CLOSURE-MAP-EN.md.  The tool classifies an instance
first (structure decides the route), kernelizes before search, and
never returns an approximation without a lower-bound certificate.

Cells: weighted / unweighted minimum, decision (k / budget),
maximum independent set by complement, maximum clique on the
complement, bipartite (Koenig / minimum cut), tree DP, chordal and
interval graphs, bounded treewidth DP, degree at most 2,
kernelization plus parameterized decision, LP relaxation
(half-integral, persistency, rounding), approximations with
certificates, counting, partial / connected / total vertex cover,
edge cover, hypergraph hitting set, reductions and edge cases.

Python 3 standard library only.  Vertices are 0..n-1, edges are
pairs, weights are non-negative numbers (default 1).  A self-loop
forces its vertex into every cover.  Duplicate edges are merged.
"""
from collections import deque
import itertools
import sys

sys.setrecursionlimit(100000)
INF = float("inf")


# ---------------------------------------------------------------- basics

def normalize(n, edges, weights=None):
    """Return (edges, weights, forced): deduped loopless edges, loop vertices."""
    w = [1] * n if weights is None else list(weights)
    if len(w) != n:
        raise ValueError("weights length must equal n")
    if any(x < 0 for x in w):
        raise ValueError("weights must be non-negative")
    forced = set()
    seen = set()
    out = []
    for e in edges:
        u, v = e
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError("vertex out of range")
        if u == v:
            forced.add(u)
            continue
        if u > v:
            u, v = v, u
        if (u, v) not in seen:
            seen.add((u, v))
            out.append((u, v))
    return out, w, forced


def adjacency(n, edges):
    adj = [set() for _ in range(n)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    return adj


def cost_of(cover, weights):
    return sum(weights[v] for v in cover)


def is_cover(n, edges, cover):
    c = set(cover)
    return all(u in c or v in c for u, v in edges)


def result(route, cover, weights, lower_bound=None, **extra):
    cover = sorted(set(cover))
    r = {"route": route, "cover": cover, "cost": cost_of(cover, weights),
         "size": len(cover)}
    if lower_bound is not None:
        r["lower_bound"] = lower_bound
        r["gap"] = (r["cost"] / lower_bound) if lower_bound else 1.0
    r.update(extra)
    return r


def components(n, adj):
    seen = [False] * n
    comps = []
    for s in range(n):
        if seen[s]:
            continue
        stack, comp = [s], []
        seen[s] = True
        while stack:
            x = stack.pop()
            comp.append(x)
            for y in adj[x]:
                if not seen[y]:
                    seen[y] = True
                    stack.append(y)
        comps.append(comp)
    return comps


# ---------------------------------------------------------------- flow

class Dinic:
    def __init__(self, n):
        self.n = n
        self.graph = [[] for _ in range(n)]

    def add_edge(self, u, v, cap):
        fwd = [v, cap, None]
        rev = [u, 0, fwd]
        fwd[2] = rev
        self.graph[u].append(fwd)
        self.graph[v].append(rev)

    def _bfs(self, s, t, level):
        q = deque([s])
        for i in range(self.n):
            level[i] = -1
        level[s] = 0
        while q:
            u = q.popleft()
            for v, cap, _ in self.graph[u]:
                if cap > 1e-12 and level[v] < 0:
                    level[v] = level[u] + 1
                    q.append(v)
        return level[t] >= 0

    def _dfs(self, u, t, f, level, it):
        if u == t:
            return f
        for i in range(it[u], len(self.graph[u])):
            it[u] = i
            v, cap, rev = self.graph[u][i]
            if cap > 1e-12 and level[v] == level[u] + 1:
                pushed = self._dfs(v, t, min(f, cap), level, it)
                if pushed > 1e-12:
                    self.graph[u][i][1] -= pushed
                    rev[1] += pushed
                    return pushed
        return 0

    def max_flow(self, s, t):
        flow, level = 0, [0] * self.n
        while self._bfs(s, t, level):
            it = [0] * self.n
            while True:
                pushed = self._dfs(s, t, INF, level, it)
                if pushed <= 1e-12:
                    break
                flow += pushed
        return flow

    def reachable(self, s):
        seen = [False] * self.n
        stack = [s]
        seen[s] = True
        while stack:
            u = stack.pop()
            for v, cap, _ in self.graph[u]:
                if cap > 1e-12 and not seen[v]:
                    seen[v] = True
                    stack.append(v)
        return seen


# ---------------------------------------------------------------- bipartite

def bipartition(n, edges):
    """Return colour list 0/1, or None if not bipartite (loops excluded)."""
    adj = adjacency(n, edges)
    colour = [-1] * n
    for s in range(n):
        if colour[s] >= 0:
            continue
        colour[s] = 0
        q = deque([s])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if colour[v] < 0:
                    colour[v] = colour[u] ^ 1
                    q.append(v)
                elif colour[v] == colour[u]:
                    return None
    return colour


def hopcroft_karp(n_left, adj_left):
    """Maximum bipartite matching. adj_left[u] = right neighbours."""
    pair_u = [-1] * n_left
    pair_v = {}
    dist = [0] * n_left

    def bfs():
        q = deque()
        for u in range(n_left):
            if pair_u[u] < 0:
                dist[u] = 0
                q.append(u)
            else:
                dist[u] = -1
        found = False
        while q:
            u = q.popleft()
            for v in adj_left[u]:
                pu = pair_v.get(v, -1)
                if pu >= 0 and dist[pu] < 0:
                    dist[pu] = dist[u] + 1
                    q.append(pu)
                if pu < 0:
                    found = True
        return found

    def dfs(u):
        for v in adj_left[u]:
            pu = pair_v.get(v, -1)
            if pu < 0 or (dist[pu] == dist[u] + 1 and dfs(pu)):
                pair_u[u] = v
                pair_v[v] = u
                return True
        dist[u] = -1
        return False

    matching = 0
    while bfs():
        for u in range(n_left):
            if pair_u[u] < 0 and dfs(u):
                matching += 1
    return matching, pair_u, pair_v


def solve_bipartite(n, edges, weights=None):
    """Koenig (unweighted) / minimum cut (weighted). None if not bipartite."""
    edges, w, forced = normalize(n, edges, weights)
    if forced:
        return None
    colour = bipartition(n, edges)
    if colour is None:
        return None
    left = [v for v in range(n) if colour[v] == 0]
    right = [v for v in range(n) if colour[v] == 1]
    lidx = {v: i for i, v in enumerate(left)}
    ridx = {v: i for i, v in enumerate(right)}
    if all(x == 1 for x in w):
        adj_left = [[] for _ in left]
        for u, v in edges:
            if colour[u] == 0:
                adj_left[lidx[u]].append(ridx[v])
            else:
                adj_left[lidx[v]].append(ridx[u])
        size, pair_u, pair_v = hopcroft_karp(len(left), adj_left)
        # Koenig: Z = alternating-reachable from free left vertices;
        # cover = (L \ Z) union (R in Z).
        adj = adjacency(n, edges)
        matched_edge = set()
        for i, j in enumerate(pair_u):
            if j >= 0:
                matched_edge.add((left[i], right[j]))
                matched_edge.add((right[j], left[i]))
        free_left = [left[i] for i in range(len(left)) if pair_u[i] < 0]
        seen = set(free_left)
        q = deque(free_left)
        while q:
            u = q.popleft()
            for v in adj[u]:
                if v in seen:
                    continue
                # from L follow non-matching edges, from R matching edges
                if colour[u] == 0 and (u, v) in matched_edge:
                    continue
                if colour[u] == 1 and (u, v) not in matched_edge:
                    continue
                seen.add(v)
                q.append(v)
        cover = [v for v in left if v not in seen] + [v for v in right if v in seen]
        return result("bipartite-konig", cover, w, lower_bound=size,
                      matching_size=size)
    # weighted: minimum s-t cut
    source, sink = n, n + 1
    dinic = Dinic(n + 2)
    total = sum(w) + 1
    for v in left:
        dinic.add_edge(source, v, w[v])
    for v in right:
        dinic.add_edge(v, sink, w[v])
    for u, v in edges:
        a, b = (u, v) if colour[u] == 0 else (v, u)
        dinic.add_edge(a, b, total)
    flow = dinic.max_flow(source, sink)
    reach = dinic.reachable(source)
    cover = [v for v in left if not reach[v]] + [v for v in right if reach[v]]
    return result("bipartite-mincut", cover, w, lower_bound=flow)


# ---------------------------------------------------------------- tree / degree<=2

def solve_forest(n, edges, weights=None):
    """Tree DP. None if the graph has a cycle."""
    edges, w, forced = normalize(n, edges, weights)
    if forced:
        return None
    adj = adjacency(n, edges)
    if len(edges) > n - len([c for c in components(n, adj)]):
        return None
    cover = []
    parent = [-1] * n
    for comp in components(n, adj):
        root = comp[0]
        order = [root]
        parent[root] = root
        for u in order:
            for v in adj[u]:
                if parent[v] < 0:
                    parent[v] = u
                    order.append(v)
        dp_in, dp_out = {}, {}
        for u in reversed(order):
            children = [v for v in adj[u] if parent[v] == u]
            dp_in[u] = w[u] + sum(min(dp_in[c], dp_out[c]) for c in children)
            dp_out[u] = sum(dp_in[c] for c in children)
        stack = [(root, dp_in[root] <= dp_out[root])]
        while stack:
            u, take = stack.pop()
            if take:
                cover.append(u)
            for c in adj[u]:
                if parent[c] == u:
                    stack.append((c, True if not take else dp_in[c] <= dp_out[c]))
    return result("tree-dp", cover, w, lower_bound=cost_of(cover, w))


def _path_cover(path, w, cycle=False):
    """Minimum cover of a path (or cycle) given as a vertex list."""
    if not path:
        return []
    if len(path) == 1:
        return [path[0]] if cycle else []
    if cycle:
        a = _path_cover(path[1:], w) + [path[0]]
        b = _path_cover(path[:-1], w) + [path[-1]]
        # b covers edge (last, first) via last; a via first; both cover rest
        return a if cost_of(a, w) <= cost_of(b, w) else b
    # dp[i][take] over prefix
    m = len(path)
    dp = [[0, 0] for _ in range(m)]
    dp[0] = [0, w[path[0]]]
    for i in range(1, m):
        dp[i][0] = dp[i - 1][1]
        dp[i][1] = w[path[i]] + min(dp[i - 1])
    cover, take = [], dp[m - 1][1] <= dp[m - 1][0]
    for i in range(m - 1, -1, -1):
        if take:
            cover.append(path[i])
            take = i > 0 and dp[i - 1][1] <= dp[i - 1][0]
        else:
            take = True
    return cover


def solve_degree2(n, edges, weights=None):
    """Paths and cycles DP. None if some degree exceeds 2."""
    edges, w, forced = normalize(n, edges, weights)
    if forced:
        return None
    adj = adjacency(n, edges)
    if any(len(adj[v]) > 2 for v in range(n)):
        return None
    cover = []
    for comp in components(n, adj):
        if len(comp) == 1:
            continue
        start = next((v for v in comp if len(adj[v]) < 2), comp[0])
        path, prev, cur = [start], -1, start
        while True:
            nxt = [x for x in adj[cur] if x != prev]
            if not nxt:
                break
            prev, cur = cur, nxt[0]
            if cur == start:
                break
            path.append(cur)
        cycle = len(path) == len(comp) and len(adj[start]) == 2
        cover += _path_cover(path, w, cycle=cycle)
    return result("degree2-dp", cover, w, lower_bound=cost_of(cover, w))


# ---------------------------------------------------------------- decomposition DP

def _decomposition_dp(n, edges, w, bags, parents):
    """DP over a tree decomposition. bags[i] vertex list, parents[i] or -1."""
    adj = adjacency(n, edges)
    # a disconnected graph yields a forest of bags: join the roots
    # under one empty dummy bag so every component is solved
    roots = [i for i, p in enumerate(parents) if p < 0]
    if len(roots) > 1:
        bags = bags + [[]]
        parents = parents + [-1]
        for r in roots:
            parents[r] = len(bags) - 1
    children = [[] for _ in bags]
    root = 0
    for i, p in enumerate(parents):
        if p < 0:
            root = i
        else:
            children[p].append(i)
    order = []
    stack = [root]
    while stack:
        u = stack.pop()
        order.append(u)
        stack.extend(children[u])
    dp = [None] * len(bags)
    choice = [None] * len(bags)
    for b in reversed(order):
        bag = bags[b]
        pos = {v: i for i, v in enumerate(bag)}
        # valid masks: complement independent in the bag's induced subgraph
        size = len(bag)
        adj_mask = [0] * size
        for i, u in enumerate(bag):
            for v in adj[u]:
                if v in pos:
                    adj_mask[i] |= 1 << pos[v]
        full = (1 << size) - 1
        # enumerate independent sets of the bag by branching; valid
        # cover masks are their complements (far fewer than 2^size
        # when the bag is clique-like, as filled bags are)
        valid_masks = []

        def gen_independent(remaining, current):
            if not remaining:
                valid_masks.append(full ^ current)
                return
            bit = remaining & -remaining
            i = bit.bit_length() - 1
            gen_independent(remaining ^ bit, current)
            gen_independent(remaining & ~bit & ~adj_mask[i], current | bit)

        gen_independent(full, 0)
        # child best tables keyed by pattern mask over this bag
        child_tables = []
        for c in children[b]:
            inter_mask = 0
            bit_map = []   # child bit -> (pattern bit, shared cost)
            for j, v in enumerate(bags[c]):
                if v in pos:
                    inter_mask |= 1 << pos[v]
                    bit_map.append((j, 1 << pos[v], w[v]))
            table = {}
            for tmask, tcost in dp[c].items():
                pattern = 0
                shared_cost = 0
                for j, pbit, wv in bit_map:
                    if tmask >> j & 1:
                        pattern |= pbit
                        shared_cost += wv
                val = tcost - shared_cost
                if pattern not in table or val < table[pattern][0]:
                    table[pattern] = (val, tmask)
            child_tables.append((inter_mask, table))
        dp[b] = {}
        choice[b] = {}
        for mask in valid_masks:
            total = 0
            bits = mask
            while bits:
                bit = bits & -bits
                total += w[bag[bit.bit_length() - 1]]
                bits ^= bit
            picks = []
            feasible = True
            for inter_mask, table in child_tables:
                entry = table.get(mask & inter_mask)
                if entry is None:
                    feasible = False
                    break
                total += entry[0]
                picks.append(entry[1])
            if feasible:
                dp[b][mask] = total
                choice[b][mask] = picks
    best_mask = min(dp[root], key=lambda m: dp[root][m])
    cover = set()

    def rebuild(b, mask):
        for i, v in enumerate(bags[b]):
            if mask >> i & 1:
                cover.add(v)
        for c, tmask in zip(children[b], choice[b][mask]):
            rebuild(c, tmask)

    rebuild(root, best_mask)
    return sorted(cover), dp[root][best_mask]


def _elimination_bags(n, edges, order):
    """Bags from an elimination order (filled graph clique bags)."""
    adj = adjacency(n, edges)
    pos = {v: i for i, v in enumerate(order)}
    filled = [set(a) for a in adj]
    bags = {}
    for v in order:
        later = [u for u in filled[v] if pos[u] > pos[v]]
        bags[v] = [v] + sorted(later, key=lambda x: pos[x])
        for a, b in itertools.combinations(later, 2):
            filled[a].add(b)
            filled[b].add(a)
    bag_list, parents, index = [], [], {}
    for v in order:
        index[v] = len(bag_list)
        bag_list.append(bags[v])
        parents.append(-1)
    for v in order:
        later = bags[v][1:]
        if later:
            parents[index[v]] = index[later[0]]
    return bag_list, parents


def min_fill_order(n, edges):
    adj = adjacency(n, edges)
    alive = set(range(n))
    order = []
    filled = [set(a) for a in adj]
    while alive:
        def key(v):
            nb = [u for u in filled[v] if u in alive and u != v]
            fill = sum(1 for a, b in itertools.combinations(nb, 2)
                       if b not in filled[a])
            return (fill, len(nb), v)
        v = min(alive, key=key)
        nb = [u for u in filled[v] if u in alive and u != v]
        for a, b in itertools.combinations(nb, 2):
            filled[a].add(b)
            filled[b].add(a)
        alive.discard(v)
        order.append(v)
    return order


def min_degree_order(n, edges):
    adj = adjacency(n, edges)
    alive = set(range(n))
    order = []
    filled = [set(a) for a in adj]
    while alive:
        v = min(alive, key=lambda x: (len(filled[x] & alive), x))
        nb = [u for u in filled[v] if u in alive and u != v]
        for a, b in itertools.combinations(nb, 2):
            filled[a].add(b)
            filled[b].add(a)
        alive.discard(v)
        order.append(v)
    return order


def nested_dissection_order(n, edges):
    """Elimination order by recursive BFS-layer separators: interiors
    first, separator last.  Strong on grids and planar-like graphs."""
    adj = adjacency(n, edges)

    def rec(vertices):
        verts = set(vertices)
        if len(verts) <= 24:
            return sorted(verts)
        # split disconnected induced subgraphs component by component
        comps = []
        unseen = set(verts)
        while unseen:
            start = next(iter(unseen))
            stack, comp = [start], []
            unseen.discard(start)
            while stack:
                x = stack.pop()
                comp.append(x)
                for y in adj[x] & unseen:
                    unseen.discard(y)
                    stack.append(y)
            comps.append(comp)
        if len(comps) > 1:
            out = []
            for comp in comps:
                out += rec(comp)
            return out
        start = min(verts, key=lambda x: len(adj[x] & verts))
        layers = []
        seen = {start}
        frontier = [start]
        while frontier:
            layers.append(frontier)
            nxt = []
            for x in frontier:
                for y in adj[x] & verts:
                    if y not in seen:
                        seen.add(y)
                        nxt.append(y)
            frontier = nxt
        # separator layer balancing the two sides, smallest first
        prefix = 0
        best = None
        for i, layer in enumerate(layers):
            after = len(verts) - prefix - len(layer)
            score = (max(prefix, after), len(layer))
            if prefix and after and (best is None or score < best[0]):
                best = (score, i)
            prefix += len(layer)
        if best is None:
            return sorted(verts)
        i = best[1]
        before = [v for layer in layers[:i] for v in layer]
        separator = layers[i]
        after = [v for layer in layers[i + 1:] for v in layer]
        return rec(before) + rec(after) + separator

    return rec(list(range(n)))


def rcm_order(n, edges):
    """Reverse Cuthill-McKee ordering: BFS with neighbours by degree,
    reversed.  Strong bandwidth/width behaviour on grids."""
    adj = adjacency(n, edges)
    seen = [False] * n
    order = []
    starts = sorted(range(n), key=lambda x: (len(adj[x]), x))
    for start in starts:
        if seen[start]:
            continue
        seen[start] = True
        q = deque([start])
        comp = []
        while q:
            u = q.popleft()
            comp.append(u)
            for v in sorted(adj[u], key=lambda x: (len(adj[x]), x)):
                if not seen[v]:
                    seen[v] = True
                    q.append(v)
        order += reversed(comp)
    return order


def solve_treewidth(n, edges, weights=None, max_width=None):
    """Exact DP over a tree decomposition; the best of the min-fill,
    min-degree, nested-dissection and RCM orderings (by width, then
    total bag state count) decides the decomposition."""
    edges, w, forced = normalize(n, edges, weights)
    if forced:
        return None
    if n == 0:
        return result("treewidth-dp", [], w, lower_bound=0, width=0)
    candidates = []
    for order in (min_fill_order(n, edges), min_degree_order(n, edges),
                  nested_dissection_order(n, edges), rcm_order(n, edges)):
        bags, parents = _elimination_bags(n, edges, order)
        width = max(len(b) for b in bags) - 1
        states = sum(1 << len(b) for b in bags)
        candidates.append((width, states, bags, parents))
    width, _, bags, parents = min(candidates, key=lambda c: (c[0], c[1]))
    if max_width is not None and width > max_width:
        return None
    cover, cost = _decomposition_dp(n, edges, w, bags, parents)
    return result("treewidth-dp", cover, w, lower_bound=cost, width=width)


def chordal_peo(n, edges):
    """Perfect elimination ordering by maximum cardinality search, or None."""
    adj = adjacency(n, edges)
    weight = [0] * n
    unnumbered = [True] * n
    buckets = [set(range(n))]
    current = 0
    order = []
    for _ in range(n):
        while not buckets[current]:
            current -= 1
        v = buckets[current].pop()
        unnumbered[v] = False
        order.append(v)
        for u in adj[v]:
            if unnumbered[u]:
                buckets[weight[u]].discard(u)
                weight[u] += 1
                while weight[u] >= len(buckets):
                    buckets.append(set())
                buckets[weight[u]].add(u)
                if weight[u] > current:
                    current = weight[u]
    peo = list(reversed(order))
    pos = {v: i for i, v in enumerate(peo)}
    for v in range(n):
        later = [u for u in adj[v] if pos[u] > pos[v]]
        if later:
            first = min(later, key=lambda x: pos[x])
            if any(u != first and u not in adj[first] for u in later):
                return None
    return peo


def solve_chordal(n, edges, weights=None):
    """Chordal (hence interval) graphs: PEO clique bags + decomposition DP."""
    edges, w, forced = normalize(n, edges, weights)
    if forced:
        return None
    peo = chordal_peo(n, edges)
    if peo is None:
        return None
    if n == 0:
        return result("chordal-peo-dp", [], w, lower_bound=0, width=0)
    bags, parents = _elimination_bags(n, edges, peo)
    width = max(len(b) for b in bags) - 1
    cover, cost = _decomposition_dp(n, edges, w, bags, parents)
    return result("chordal-peo-dp", cover, w, lower_bound=cost, width=width)


# ---------------------------------------------------------------- LP relaxation

def lp_relaxation(n, edges, weights=None):
    """Half-integral LP optimum via the bipartite double cover.

    Returns x (dict vertex -> 0, 1/2 or 1), value, and the
    Nemhauser-Trotter partition V0 / Vhalf / V1.  Persistency: some
    minimum cover contains V1 and avoids V0.
    """
    edges, w, forced = normalize(n, edges, weights)
    if forced:
        raise ValueError("lp_relaxation expects a loopless graph")
    if all(x == 1 for x in w):
        # unweighted: Koenig cover of the double cover by matching
        adj_left = [[] for _ in range(n)]
        adj = adjacency(n, edges)
        for u, v in edges:
            adj_left[u].append(v)
            adj_left[v].append(u)
        size, pair_u, pair_v = hopcroft_karp(n, adj_left)
        matched = set()
        for i, j in enumerate(pair_u):
            if j >= 0:
                matched.add((i, j))
        # alternating reachability from free left copies:
        # left -> right along non-matching edges, right -> left matching
        seen_left = {i for i in range(n) if pair_u[i] < 0}
        seen_right = set()
        q = deque(("L", i) for i in seen_left)
        while q:
            side, v = q.popleft()
            if side == "L":
                for u in adj[v]:
                    if (v, u) not in matched and u not in seen_right:
                        seen_right.add(u)
                        q.append(("R", u))
            else:
                u = pair_v.get(v, -1)
                if u >= 0 and u not in seen_left:
                    seen_left.add(u)
                    q.append(("L", u))
        x = {}
        for v in range(n):
            x[v] = ((0 if v in seen_left else 1)
                    + (1 if v in seen_right else 0)) / 2
        return {"x": x, "value": size / 2,
                "V0": sorted(v for v in range(n) if x[v] == 0),
                "Vhalf": sorted(v for v in range(n) if x[v] == 0.5),
                "V1": sorted(v for v in range(n) if x[v] == 1)}
    # vertices 0..n-1 left copies, n..2n-1 right copies
    source, sink = 2 * n, 2 * n + 1
    dinic = Dinic(2 * n + 2)
    total = sum(w) + 1
    for v in range(n):
        dinic.add_edge(source, v, w[v])
        dinic.add_edge(n + v, sink, w[v])
    for u, v in edges:
        dinic.add_edge(u, n + v, total)
        dinic.add_edge(v, n + u, total)
    flow = dinic.max_flow(source, sink)
    reach = dinic.reachable(source)
    x = {}
    for v in range(n):
        x[v] = ((0 if reach[v] else 1) + (1 if reach[n + v] else 0)) / 2
    return {"x": x, "value": flow / 2,
            "V0": sorted(v for v in range(n) if x[v] == 0),
            "Vhalf": sorted(v for v in range(n) if x[v] == 0.5),
            "V1": sorted(v for v in range(n) if x[v] == 1)}


def lp_rounding(n, edges, weights=None):
    edges, w, forced = normalize(n, edges, weights)
    lp = lp_relaxation(n, edges, w)
    cover = [v for v in range(n) if lp["x"][v] >= 0.5] + sorted(forced)
    lb = lp["value"] + cost_of(forced, w)
    return result("lp-rounding", cover, w, lower_bound=lb, lp_value=lp["value"])


def solve_nt_branch(n, edges, weights=None):
    """Exact: Nemhauser-Trotter reduction, branch only on the half core."""
    edges, w, forced = normalize(n, edges, weights)
    adj = adjacency(n, edges)
    memo = {}

    def rec(alive):
        alive = frozenset(v for v in alive if adj[v] & alive)
        if not alive:
            return frozenset()
        if alive in memo:
            return memo[alive]
        verts = sorted(alive)
        idx = {v: i for i, v in enumerate(verts)}
        sub_edges = [(idx[u], idx[v]) for u in verts for v in adj[u]
                     if v in alive and u < v]
        lp = lp_relaxation(len(verts), sub_edges, [w[v] for v in verts])
        fixed = {verts[i] for i in lp["V1"]}
        core = {verts[i] for i in lp["Vhalf"]}
        if not core:
            memo[alive] = frozenset(fixed)
            return memo[alive]
        v = max(core, key=lambda x: len(adj[x] & core))
        incl = {v} | set(rec(core - {v}))
        neigh = adj[v] & core
        excl = set(neigh) | set(rec(core - {v} - neigh))
        best = incl if cost_of(incl, w) <= cost_of(excl, w) else excl
        memo[alive] = frozenset(fixed | best)
        return memo[alive]

    cover = set(rec(set(range(n)))) | forced
    return result("nt-branch", cover, w, lower_bound=cost_of(cover, w))


# ---------------------------------------------------------------- approximations

def maximal_matching(n, edges):
    matched = [False] * n
    matching = []
    for u, v in edges:
        if not matched[u] and not matched[v]:
            matched[u] = matched[v] = True
            matching.append((u, v))
    return matching


def matching_approx(n, edges):
    """2-approximation; the matching itself is the certificate."""
    edges, w, forced = normalize(n, edges)
    matching = maximal_matching(n, edges)
    cover = [x for e in matching for x in e] + sorted(forced)
    lb = len(matching) + len(forced)
    return result("matching-approx", cover, w, lower_bound=lb,
                  matching_size=len(matching))


def primal_dual(n, edges, weights=None):
    """Weighted 2-approximation; dual edge weights are the certificate."""
    edges, w, forced = normalize(n, edges, weights)
    residual = list(w)
    dual = {}
    cover = set(forced)
    for u, v in edges:
        if u in cover or v in cover:
            continue
        y = min(residual[u], residual[v])
        if y > 0:
            dual[(u, v)] = y
            residual[u] -= y
            residual[v] -= y
        if residual[u] <= 1e-12:
            cover.add(u)
        if residual[v] <= 1e-12:
            cover.add(v)
    lb = sum(dual.values()) + cost_of(forced, w)
    return result("primal-dual", cover, w, lower_bound=lb, dual=dual)


def greedy_degree(n, edges, weights=None):
    """Degree-greedy heuristic.  No guarantee is claimed for it."""
    edges, w, forced = normalize(n, edges, weights)
    adj = adjacency(n, edges)
    alive = set(range(n))
    cover = set(forced)
    while True:
        cand = [v for v in alive if adj[v] & alive]
        if not cand:
            break
        v = max(cand, key=lambda x: len(adj[x] & alive) / max(w[x], 1e-9))
        cover.add(v)
        alive.discard(v)
    # prune redundant vertices, most expensive first
    for v in sorted(cover - forced, key=lambda x: -w[x]):
        if is_cover(n, edges, cover - {v}):
            cover.discard(v)
    lb = primal_dual(n, edges, w)["lower_bound"]
    return result("greedy-degree", cover, w, lower_bound=lb)


# ---------------------------------------------------------------- general exact engine

def solve_general(n, edges, weights=None):
    """Exact branch and bound: leaf and dominance reductions, dual
    packing lower bound, branch include-v versus exclude-v (which
    forces every neighbour in)."""
    edges, w, forced = normalize(n, edges, weights)
    adj0 = adjacency(n, edges)
    incumbent = primal_dual(n, edges, w)["cover"]
    greedy = greedy_degree(n, edges, w)["cover"]
    if cost_of(greedy, w) < cost_of(incumbent, w):
        incumbent = greedy
    best = [set(incumbent) | forced]
    best_cost = [cost_of(best[0], w)]
    nodes = [0]
    memo = {}

    def dual_lb(adj, alive):
        residual = {v: w[v] for v in alive}
        lb = 0
        seen = set()
        for u in alive:
            for v in adj[u]:
                if v <= u or (u, v) in seen:
                    continue
                seen.add((u, v))
                y = min(residual[u], residual[v])
                if y > 0:
                    lb += y
                    residual[u] -= y
                    residual[v] -= y
        return lb

    def rec(adj, chosen, chosen_cost):
        nodes[0] += 1
        adj = {v: set(adj[v]) for v in adj}
        chosen = set(chosen)
        while True:
            alive = {v for v in adj if adj[v]}
            if not alive:
                if chosen_cost < best_cost[0]:
                    best[0] = set(chosen)
                    best_cost[0] = chosen_cost
                return
            key = frozenset((u, v) for u in alive for v in adj[u] if u < v)
            if memo.get(key, INF) <= chosen_cost:
                return
            memo[key] = chosen_cost
            if chosen_cost + dual_lb(adj, alive) >= best_cost[0]:
                return
            moved = False
            for v in list(alive):
                if w[v] == 0:
                    take = {v}
                elif len(adj[v]) == 1:
                    u = next(iter(adj[v]))
                    if w[u] > w[v]:
                        continue
                    take = {u}
                elif w[v] >= sum(w[u] for u in adj[v]):
                    take = set(adj[v])  # exclude v, neighbours in
                else:
                    continue
                for x in take:
                    if x not in chosen:
                        chosen.add(x)
                        chosen_cost += w[x]
                    for y in list(adj.get(x, ())):
                        adj[y].discard(x)
                    adj[x] = set()
                moved = True
                break
            if not moved:
                break
        alive = {v for v in adj if adj[v]}
        v = max(alive, key=lambda x: len(adj[x]) / max(w[x], 1e-9))
        branches = []
        for take in ({v}, set(adj[v])):
            branches.append((sum(w[x] for x in take), take))
        for _, take in sorted(branches, key=lambda t: t[0]):
            adj2 = {x: set(adj[x]) for x in adj}
            ch, cc = set(chosen), chosen_cost
            for x in take:
                if x not in ch:
                    ch.add(x)
                    cc += w[x]
                for y in list(adj2.get(x, ())):
                    adj2[y].discard(x)
                adj2[x] = set()
            if cc < best_cost[0]:
                rec(adj2, ch, cc)

    rec({v: adj0[v] for v in range(n)}, set(forced), cost_of(forced, w))
    return result("general-branch-and-bound", best[0], w,
                  lower_bound=best_cost[0], nodes=nodes[0])


# ---------------------------------------------------------------- complement cells

def solve_mis(n, edges, weights=None):
    """Maximum (weight) independent set: complement of a minimum cover."""
    edges, w, forced = normalize(n, edges, weights)
    cover = solve_general(n, edges, w)["cover"]
    independent = [v for v in range(n) if v not in set(cover)]
    return {"route": "mis-by-complement", "independent_set": independent,
            "cost": cost_of(independent, w), "size": len(independent),
            "cover": cover}


def max_clique(n, edges):
    """Tomita branch and bound with greedy colouring bound."""
    edges, _, _ = normalize(n, edges)
    adj = adjacency(n, edges)
    best = []

    def colour_sort(cands):
        order, colours = [], []
        classes = []
        cand_set = set(cands)
        for v in sorted(cands, key=lambda x: -len(adj[x] & cand_set)):
            k = 0
            while k < len(classes) and any(u in adj[v] for u in classes[k]):
                k += 1
            if k == len(classes):
                classes.append([])
            classes[k].append(v)
        for k, cls in enumerate(classes):
            for v in cls:
                order.append(v)
                colours.append(k + 1)
        return order, colours

    def expand(clique, cands):
        order, colours = colour_sort(cands)
        for i in range(len(order) - 1, -1, -1):
            if len(clique) + colours[i] <= len(best):
                return
            v = order[i]
            new = [u for u in order[:i] if u in adj[v]]
            clique.append(v)
            if new:
                expand(clique, new)
            elif len(clique) > len(best):
                best[:] = list(clique)
            clique.pop()

    expand([], list(range(n)))
    return {"route": "max-clique-tomita", "clique": sorted(best),
            "size": len(best)}


def max_clique_on_complement(n, edges):
    edges, _, _ = normalize(n, edges)
    edge_set = set(edges)
    comp = [(i, j) for i in range(n) for j in range(i + 1, n)
            if (i, j) not in edge_set]
    r = max_clique(n, comp)
    r["route"] = "max-clique-on-complement"
    return r


# ---------------------------------------------------------------- decision / kernel / FPT

def decision_k(n, edges, k):
    """Parameterized decision by bounded search tree, with witness."""
    edges, w, forced = normalize(n, edges)
    if len(forced) > k:
        return {"route": "fpt-bounded-search", "verdict": False, "witness": None}
    adj0 = adjacency(n, edges)
    nodes = [0]

    def rec(adj, budget, chosen):
        nodes[0] += 1
        adj = {v: set(adj[v]) for v in adj}
        chosen = set(chosen)
        while True:
            alive = {v for v in adj if adj[v]}
            if not alive:
                return chosen
            if budget < 0:
                return None
            matching = maximal_matching(n, [(u, v) for u in alive
                                            for v in adj[u] if u < v])
            if len(matching) > budget:
                return None
            moved = False
            for v in list(alive):
                if len(adj[v]) > budget:
                    take = {v}
                elif len(adj[v]) == 1:
                    take = {next(iter(adj[v]))}
                else:
                    continue
                for x in take:
                    chosen.add(x)
                    budget -= 1
                    for y in list(adj.get(x, ())):
                        adj[y].discard(x)
                    adj[x] = set()
                moved = True
                break
            if not moved:
                break
        alive = {v for v in adj if adj[v]}
        v = max(alive, key=lambda x: len(adj[x]))
        for take in ({v}, set(adj[v])):
            adj2 = {x: set(adj[x]) for x in adj}
            ch = set(chosen)
            for x in take:
                ch.add(x)
                for y in list(adj2.get(x, ())):
                    adj2[y].discard(x)
                adj2[x] = set()
            got = rec(adj2, budget - len(take), ch)
            if got is not None:
                return got
        return None

    witness = rec({v: adj0[v] for v in range(n)}, k - len(forced), set(forced))
    return {"route": "fpt-bounded-search", "verdict": witness is not None,
            "witness": sorted(witness) if witness is not None else None,
            "nodes": nodes[0]}


def kernelize_decision(n, edges, k):
    """Kernel for decision-k: matching bound, then Nemhauser-Trotter core.

    Returns verdict 'no' when a bound already refutes k, else a kernel
    instance (core vertices, core edges, k') with at most 2k vertices
    whose verdict equals the original, plus the fixed-in vertices.
    """
    edges, w, forced = normalize(n, edges)
    adj = adjacency(n, edges)
    alive = [v for v in range(n) if adj[v]]
    matching = maximal_matching(n, edges)
    if len(matching) + len(forced) > k:
        return {"route": "kernel", "verdict": "no", "reason": "matching bound",
                "matching_size": len(matching)}
    lp = lp_relaxation(n, edges)
    if lp["value"] + len(forced) > k:
        return {"route": "kernel", "verdict": "no", "reason": "LP bound",
                "lp_value": lp["value"]}
    core = lp["Vhalf"]
    core_set = set(core)
    core_edges = [(u, v) for u, v in edges if u in core_set and v in core_set]
    fixed_in = sorted(set(lp["V1"]) | forced)
    return {"route": "kernel", "verdict": "kernel", "core": core,
            "core_edges": core_edges, "k_prime": k - len(fixed_in),
            "fixed_in": fixed_in, "fixed_out": lp["V0"],
            "kernel_size": len(core), "matching_size": len(matching),
            "lp_value": lp["value"]}


def decision_budget(n, edges, budget, weights=None):
    edges, w, forced = normalize(n, edges, weights)
    r = solve_general(n, edges, w)
    return {"route": "decision-budget", "verdict": r["cost"] <= budget,
            "witness": r["cover"] if r["cost"] <= budget else None,
            "optimum": r["cost"]}


# ---------------------------------------------------------------- counting

def count_covers(n, edges):
    """Number of vertex covers (= number of independent sets)."""
    edges, _, forced = normalize(n, edges)
    adj = adjacency(n, edges)
    memo = {}

    def rec(alive):
        alive = frozenset(v for v in alive if v not in forced)
        if not alive:
            return 1
        if alive in memo:
            return memo[alive]
        v = next(iter(alive))
        # independent set without v, or with v (then no neighbour)
        total = rec(alive - {v}) + rec(alive - {v} - adj[v])
        memo[alive] = total
        return total

    return rec(set(range(n)))


def count_min_covers(n, edges):
    """(minimum size, number of minimum covers)."""
    edges, _, forced = normalize(n, edges)
    adj = adjacency(n, edges)
    memo = {}

    def rec(alive):
        alive = frozenset(v for v in alive if adj[v] & alive)
        if not alive:
            return (0, 1)
        if alive in memo:
            return memo[alive]
        v = max(alive, key=lambda x: len(adj[x] & alive))
        incl_size, incl_count = rec(alive - {v})
        incl = (incl_size + 1, incl_count)
        neigh = adj[v] & alive
        excl_size, excl_count = rec(alive - {v} - neigh)
        excl = (excl_size + len(neigh), excl_count)
        if incl[0] < excl[0]:
            ans = incl
        elif excl[0] < incl[0]:
            ans = excl
        else:
            ans = (incl[0], incl[1] + excl[1])
        memo[alive] = ans
        return ans

    size, count = rec(set(range(n)) - forced)
    return (size + len(forced), count)


def count_maximal_independent_sets(n, edges):
    """Bron-Kerbosch enumeration on the complement, counting only."""
    edges, _, _ = normalize(n, edges)
    adj = adjacency(n, edges)
    count = [0]

    def bk(r_size, cand, excl):
        if not cand and not excl:
            count[0] += 1
            return
        pivot_pool = cand | excl
        pivot = max(pivot_pool, key=lambda x: len(cand - adj[x] - {x}))
        for v in list(cand - (set(range(n)) - adj[pivot] - {pivot})):
            bk(r_size + 1, cand - {v} - adj[v], excl - adj[v])
            cand.discard(v)
            excl.add(v)

    bk(0, set(range(n)), set())
    return count[0]


def enumerate_min_covers(n, edges, cap=1000):
    edges, _, forced = normalize(n, edges)
    size, _ = count_min_covers(n, edges)
    out = []
    for comb in itertools.combinations(range(n), size):
        if forced <= set(comb) and is_cover(n, edges, comb):
            out.append(list(comb))
            if len(out) >= cap:
                break
    return out


# ---------------------------------------------------------------- partial / connected / total

def partial_max_edges(n, edges, k):
    """Most edges coverable by at most k vertices, exact."""
    edges, w, forced = normalize(n, edges)
    adj = adjacency(n, edges)
    order = sorted(range(n), key=lambda v: -len(adj[v]))
    edge_index = {e: i for i, e in enumerate(edges)}
    incident = [0] * n
    for i, (u, v) in enumerate(edges):
        incident[u] |= 1 << i
        incident[v] |= 1 << i
    suffix = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        suffix[i] = suffix[i + 1] | incident[order[i]]
    best = [0, []]

    def rec(i, chosen, covered):
        got = bin(covered).count("1")
        if got > best[0]:
            best[0] = got
            best[1] = list(chosen)
        if i == n or len(chosen) == k:
            return
        potential = bin(covered | suffix[i]).count("1")
        if potential <= best[0]:
            return
        v = order[i]
        rec(i + 1, chosen + [v], covered | incident[v])
        rec(i + 1, chosen, covered)

    rec(0, [], 0)
    return {"route": "partial-exact", "max_edges": best[0],
            "cover": sorted(best[1]), "size": len(best[1])}


def partial_min_vertices(n, edges, t):
    """Fewest vertices covering at least t edges, exact."""
    edges, w, forced = normalize(n, edges)
    if t > len(edges):
        return {"route": "partial-exact", "verdict": False, "cover": None}
    for k in range(n + 1):
        r = partial_max_edges(n, edges, k)
        if r["max_edges"] >= t:
            return {"route": "partial-exact", "verdict": True,
                    "cover": r["cover"], "size": k,
                    "edges_covered": r["max_edges"]}
    return {"route": "partial-exact", "verdict": False, "cover": None}


def _connected(n, adj, cover):
    if not cover:
        return True
    seen = {cover[0]}
    stack = [cover[0]]
    cover_set = set(cover)
    while stack:
        u = stack.pop()
        for v in adj[u]:
            if v in cover_set and v not in seen:
                seen.add(v)
                stack.append(v)
    return seen == cover_set


def connected_cover(n, edges, weights=None):
    """Minimum connected vertex cover, exact.  Edgeless: empty cover.
    Infeasible when edges lie in two components."""
    edges, w, forced = normalize(n, edges, weights)
    adj = adjacency(n, edges)
    edge_comps = [c for c in components(n, adj) if any(adj[v] for v in c)]
    if not edges and not forced:
        return {"route": "connected-exact", "verdict": True, "cover": [],
                "cost": 0}
    if len(edge_comps) > 1:
        return {"route": "connected-exact", "verdict": False, "cover": None}
    best = [None, INF]
    seen_states = set()

    def rec(chosen):
        chosen = frozenset(chosen)
        if chosen in seen_states:
            return
        seen_states.add(chosen)
        c = cost_of(chosen, w)
        if c >= best[1]:
            return
        uncovered = [(u, v) for u, v in edges if u not in chosen and v not in chosen]
        if not uncovered and forced <= chosen:
            if _connected(n, adj, sorted(chosen)):
                best[0], best[1] = sorted(chosen), c
                return
            # add a connector vertex
            for v in range(n):
                if v not in chosen:
                    rec(chosen | {v})
            return
        if forced - chosen:
            rec(chosen | forced)
            return
        u, v = uncovered[0]
        rec(chosen | {u})
        rec(chosen | {v})

    rec(set())
    if best[0] is None:
        return {"route": "connected-exact", "verdict": False, "cover": None}
    return {"route": "connected-exact", "verdict": True, "cover": best[0],
            "cost": best[1]}


def total_cover(n, edges, weights=None):
    """Minimum total vertex cover: every vertex has a neighbour in the
    cover (which also covers every edge).  Isolated vertex: infeasible."""
    edges, w, forced = normalize(n, edges, weights)
    adj = adjacency(n, edges)
    if any(len(adj[v]) == 0 for v in range(n)):
        return {"route": "total-exact", "verdict": False, "cover": None}
    best = [None, INF]
    seen_states = set()

    def rec(chosen):
        chosen = frozenset(chosen)
        if chosen in seen_states:
            return
        seen_states.add(chosen)
        c = cost_of(chosen, w)
        if c >= best[1]:
            return
        unsatisfied = [v for v in range(n) if not (adj[v] & chosen)]
        uncovered = [(u, v) for u, v in edges if u not in chosen and v not in chosen]
        if not unsatisfied and not uncovered and forced <= chosen:
            best[0], best[1] = sorted(chosen), c
            return
        if forced - chosen:
            rec(chosen | forced)
            return
        if uncovered:
            u, v = uncovered[0]
            rec(chosen | {u})
            rec(chosen | {v})
        else:
            v = unsatisfied[0]
            for u in sorted(adj[v]):
                rec(chosen | {u})

    rec(set())
    if best[0] is None:
        return {"route": "total-exact", "verdict": False, "cover": None}
    return {"route": "total-exact", "verdict": True, "cover": best[0],
            "cost": best[1]}


# ---------------------------------------------------------------- edge cover / hypergraph

def _max_matching_general(n, edges):
    """Maximum matching by subset DP (n at most 24)."""
    adj_mask = [0] * n
    for u, v in edges:
        adj_mask[u] |= 1 << v
        adj_mask[v] |= 1 << u
    from functools import lru_cache

    @lru_cache(maxsize=None)
    def dp(mask):
        if not mask:
            return (0, ())
        v = (mask & -mask).bit_length() - 1
        best = dp(mask & ~(1 << v))
        partners = adj_mask[v] & mask
        while partners:
            bit = partners & -partners
            u = bit.bit_length() - 1
            size, pairs = dp(mask & ~(1 << v) & ~bit)
            if size + 1 > best[0]:
                best = (size + 1, pairs + ((v, u),))
            partners ^= bit
        return best

    return dp((1 << n) - 1)


def edge_cover(n, edges):
    """Minimum edge cover = n - maximum matching (no isolated vertex)."""
    edges, w, forced = normalize(n, edges)
    adj = adjacency(n, edges)
    if any(len(adj[v]) == 0 for v in range(n)):
        return {"route": "edge-cover", "verdict": False, "edges": None}
    colour = bipartition(n, edges)
    if colour is not None:
        left = [v for v in range(n) if colour[v] == 0]
        right = [v for v in range(n) if colour[v] == 1]
        lidx = {v: i for i, v in enumerate(left)}
        ridx = {v: i for i, v in enumerate(right)}
        adj_left = [[] for _ in left]
        for u, v in edges:
            a, b = (u, v) if colour[u] == 0 else (v, u)
            adj_left[lidx[a]].append(ridx[b])
        size, pair_u, pair_v = hopcroft_karp(len(left), adj_left)
        matching = [(left[i], right[j]) for i, j in enumerate(pair_u) if j >= 0]
        route = "edge-cover-bipartite-matching"
    elif n <= 24:
        size, matching = _max_matching_general(n, edges)
        matching = list(matching)
        route = "edge-cover-subset-dp"
    else:
        matching = maximal_matching(n, edges)
        route = "edge-cover-maximal-matching"
    chosen = list(matching)
    covered = {x for e in chosen for x in e}
    for v in range(n):
        if v not in covered:
            u = next(iter(adj[v]))
            chosen.append((min(u, v), max(u, v)))
            covered.add(v)
            covered.add(u)
    exact = route != "edge-cover-maximal-matching"
    return {"route": route, "verdict": True, "edges": chosen,
            "size": len(chosen), "exact": exact,
            "lower_bound": len(chosen) if exact else -(-n // 2)}


def hypergraph_cover(n, hyperedges, weights=None):
    """Minimum hitting set for a hypergraph (uniformity 2 = vertex cover)."""
    w = [1] * n if weights is None else list(weights)
    sets = []
    for h in hyperedges:
        s = frozenset(h)
        if not s:
            return {"route": "hypergraph-branch", "verdict": False, "cover": None}
        sets.append(s)
    # keep only inclusion-minimal hyperedges
    sets = [s for s in sets if not any(t < s for t in sets)]
    best = [None, INF]
    seen_states = set()

    def rec(chosen, remaining):
        key = (frozenset(chosen), frozenset(remaining))
        if key in seen_states:
            return
        seen_states.add(key)
        c = cost_of(chosen, w)
        if c >= best[1]:
            return
        if not remaining:
            best[0], best[1] = sorted(chosen), c
            return
        # packing lower bound: disjoint hyperedges need distinct vertices
        used, lb = set(), 0
        for s in remaining:
            if not (s & used):
                used |= s
                lb += min(w[v] for v in s)
        if c + lb >= best[1]:
            return
        s = min(remaining, key=len)
        for v in sorted(s, key=lambda x: w[x]):
            rec(chosen | {v}, [t for t in remaining if v not in t])

    rec(set(), sets)
    return {"route": "hypergraph-branch", "verdict": best[0] is not None,
            "cover": best[0], "cost": best[1] if best[0] is not None else None}


# ---------------------------------------------------------------- classifier

def classify(n, edges, weights=None):
    edges, w, forced = normalize(n, edges, weights)
    adj = adjacency(n, edges)
    colour = bipartition(n, edges) if not forced else None
    return {
        "n": n, "m": len(edges), "forced_by_loops": sorted(forced),
        "isolated": [v for v in range(n) if not adj[v]],
        "max_degree": max((len(adj[v]) for v in range(n)), default=0),
        "bipartite": colour is not None,
        "forest": len(edges) <= n - len(components(n, adj)),
        "chordal": chordal_peo(n, edges) is not None if not forced else False,
        "weighted": any(x != 1 for x in w),
    }


def solve(n, edges, weights=None):
    """Classify first, route to the island, else the exact engine.
    The certificate lower bound travels with every answer."""
    edges, w, forced = normalize(n, edges, weights)
    if forced:
        rest = [v for v in range(n) if v not in forced]
        idx = {v: i for i, v in enumerate(rest)}
        sub = solve(len(rest),
                    [(idx[u], idx[v]) for u, v in edges
                     if u in idx and v in idx],
                    [w[v] for v in rest])
        cover = sorted(forced) + [rest[i] for i in sub["cover"]]
        return result(sub["route"] + "+loops", cover, w,
                      lower_bound=sub["lower_bound"] + cost_of(forced, w))
    info = classify(n, edges, w)
    if info["max_degree"] <= 2:
        return solve_degree2(n, edges, w)
    if info["bipartite"]:
        return solve_bipartite(n, edges, w)
    if info["chordal"]:
        r = solve_chordal(n, edges, w)
        if r is not None and r["width"] <= 16:
            return r
    if n <= 300:
        r = solve_treewidth(n, edges, w, max_width=12)
        if r is not None:
            return r
    return solve_general(n, edges, w)


if __name__ == "__main__":
    demo_n, demo_edges = 6, [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0), (0, 3)]
    print(classify(demo_n, demo_edges))
    print(solve(demo_n, demo_edges))
    print(matching_approx(demo_n, demo_edges))
    print(lp_relaxation(demo_n, demo_edges))
