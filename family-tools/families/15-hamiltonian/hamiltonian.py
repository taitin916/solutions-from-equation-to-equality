#!/usr/bin/env python3
"""Hamiltonian family — one tool, certificates before search.

Standard library only. A graph is (n, edges, directed); vertices are
0..n-1, edges are pairs. Every answer is one of:

  solved               a cycle/path, checkable edge by edge in O(n)
  impossible-certified an impossibility certificate, re-derivable
                       from the graph alone in polynomial time
  censored             a declared cap was hit; never reported as
                       "impossible" and never approximated silently

Router order: impossibility certificate -> sufficient-condition
construction -> subset DP (n <= 22) -> pruned backtracking (sparse)
-> rotation-extension (large dense). Heuristic failure is censored.
"""
import itertools
import random
from collections import deque

DP_LIMIT = 22


# ---------------------------------------------------------------- basics
def make_adj(n, edges, directed=False):
    adj = [set() for _ in range(n)]
    for u, v in edges:
        if u == v:
            continue
        adj[u].add(v)
        if not directed:
            adj[v].add(u)
    return adj


def masks(adj):
    return [sum(1 << v for v in adj[u]) for u in range(len(adj))]


def verify_cycle(n, edges, cycle, directed=False):
    if cycle is None or len(cycle) != n or n < 3:
        return False
    if sorted(cycle) != list(range(n)):
        return False
    adj = make_adj(n, edges, directed)
    return all(cycle[(i + 1) % n] in adj[cycle[i]] for i in range(n))


def verify_path(n, edges, path, directed=False):
    if path is None or len(path) != n or n == 0:
        return False
    if sorted(path) != list(range(n)):
        return False
    adj = make_adj(n, edges, directed)
    return all(path[i + 1] in adj[path[i]] for i in range(n - 1))


def components(n, adj, removed=frozenset()):
    seen = [False] * n
    comps = []
    for s in range(n):
        if s in removed or seen[s]:
            continue
        comp, dq = [], deque([s])
        seen[s] = True
        while dq:
            u = dq.popleft()
            comp.append(u)
            for v in adj[u]:
                if v not in removed and not seen[v]:
                    seen[v] = True
                    dq.append(v)
        comps.append(comp)
    return comps


def bipartite_parts(n, adj):
    """(part0, part1) of the underlying graph, or None if not bipartite.
    Each component is coloured to maximise part0 (for the imbalance
    certificate the best colouring is the honest one)."""
    color = [-1] * n
    parts = [[], []]
    for s in range(n):
        if color[s] != -1:
            continue
        comp = [[], []]
        color[s] = 0
        dq = deque([s])
        comp[0].append(s)
        while dq:
            u = dq.popleft()
            for v in adj[u]:
                if color[v] == -1:
                    color[v] = color[u] ^ 1
                    comp[color[v]].append(v)
                    dq.append(v)
                elif color[v] == color[u]:
                    return None
        if len(comp[0]) < len(comp[1]):
            comp = [comp[1], comp[0]]
        parts[0] += comp[0]
        parts[1] += comp[1]
    return parts


def sccs(n, adj):
    """Kosaraju strongly connected components (directed adjacency)."""
    radj = [[] for _ in range(n)]
    for u in range(n):
        for v in adj[u]:
            radj[v].append(u)
    seen, order = [False] * n, []

    def dfs(u):
        seen[u] = True
        for v in adj[u]:
            if not seen[v]:
                dfs(v)
        order.append(u)

    for s in range(n):
        if not seen[s]:
            dfs(s)
    comps, seen2 = [], [False] * n
    for s in reversed(order):
        if seen2[s]:
            continue
        comp, dq = [], deque([s])
        seen2[s] = True
        while dq:
            u = dq.popleft()
            comp.append(u)
            for v in radj[u]:
                if not seen2[v]:
                    seen2[v] = True
                    dq.append(v)
        comps.append(comp)
    return comps


# ------------------------------------------------- impossibility certificates
def impossibility_certificate(n, edges, directed=False, kind="cycle",
                              toughness_k=3):
    """A polynomially checkable reason no Hamiltonian cycle/path exists,
    or None. Checked in order: size, degree, connectivity, bipartite
    imbalance, toughness set. Sound for directed graphs too (a directed
    Hamiltonian cycle is an underlying undirected one)."""
    if kind == "cycle" and n < 3:
        return {"type": "too_small", "n": n}
    if n == 0:
        return {"type": "too_small", "n": 0}
    adj = make_adj(n, edges, directed)
    und = make_adj(n, edges, False)
    if directed:
        indeg = [0] * n
        for u in range(n):
            for v in adj[u]:
                indeg[v] += 1
        need = 1
        for v in range(n):
            if len(adj[v]) < need or indeg[v] < need:
                if kind == "cycle":
                    return {"type": "directed_degree", "vertex": v,
                            "out": len(adj[v]), "in": indeg[v]}
    else:
        need = 2 if kind == "cycle" else 1
        low = [v for v in range(n) if len(adj[v]) < need]
        # a path may have two endpoints of degree 1 (or one vertex n=1)
        if kind == "path":
            low = [v for v in range(n) if len(adj[v]) == 0 and n > 1]
        if low:
            return {"type": "degree", "vertex": low[0],
                    "degree": len(adj[low[0]])}
    comps = components(n, und)
    if len(comps) > 1:
        return {"type": "disconnected",
                "component": sorted(comps[0]), "components": len(comps)}
    if directed and kind == "cycle":
        sc = sccs(n, adj)
        if len(sc) > 1:
            return {"type": "not_strongly_connected",
                    "component": sorted(sc[0]), "components": len(sc)}
    parts = bipartite_parts(n, und)
    if parts is not None:
        diff = abs(len(parts[0]) - len(parts[1]))
        limit = 0 if kind == "cycle" else 1
        if diff > limit:
            return {"type": "bipartite_imbalance",
                    "part_sizes": [len(parts[0]), len(parts[1])]}
    # toughness: removing S leaves more components than a cycle/path allows
    limit_extra = 0 if kind == "cycle" else 1
    max_k = toughness_k if n <= 80 else 1
    for k in range(1, max_k + 1):
        for S in itertools.combinations(range(n), k):
            comps = components(n, und, frozenset(S))
            if len(comps) > k + limit_extra:
                return {"type": "toughness", "removed": list(S),
                        "components": len(comps)}
    return None


def verify_impossibility_certificate(n, edges, cert, directed=False,
                                       kind="cycle"):
    if not cert:
        return False
    adj = make_adj(n, edges, directed)
    und = make_adj(n, edges, False)
    t = cert.get("type")
    if t == "too_small":
        return (kind == "cycle" and n < 3) or n == 0
    if t == "degree":
        v = cert["vertex"]
        return len(adj[v]) == cert["degree"] and (
            len(adj[v]) < 2 if kind == "cycle" else len(adj[v]) == 0)
    if t == "directed_degree":
        v = cert["vertex"]
        indeg = sum(1 for u in range(n) if v in adj[u])
        return len(adj[v]) == cert["out"] and indeg == cert["in"] and (
            len(adj[v]) == 0 or indeg == 0)
    if t == "disconnected":
        comps = components(n, und)
        return len(comps) > 1 and len(comps) == cert["components"]
    if t == "not_strongly_connected":
        sc = sccs(n, adj)
        return len(sc) > 1 and len(sc) == cert["components"]
    if t == "bipartite_imbalance":
        parts = bipartite_parts(n, und)
        if parts is None:
            return False
        diff = abs(len(parts[0]) - len(parts[1]))
        return diff > (0 if kind == "cycle" else 1)
    if t == "toughness":
        S = cert["removed"]
        comps = components(n, und, frozenset(S))
        return len(comps) == cert["components"] and len(comps) > len(S) + (
            0 if kind == "cycle" else 1)
    return False


# ------------------------------------------------ sufficient conditions
def dirac_holds(n, adj):
    return n >= 3 and all(len(adj[v]) >= n / 2 for v in range(n))


def ore_holds(n, adj):
    if n < 3:
        return False
    return all(len(adj[u]) + len(adj[v]) >= n
               for u in range(n) for v in range(u + 1, n)
               if v not in adj[u])


def bondy_chvatal_closure_complete(n, adj):
    """Closure: repeatedly add edges uv (nonadjacent, deg u+deg v>=n).
    Complete closure => Hamiltonian (Bondy-Chvatal)."""
    a = [set(adj[v]) for v in range(n)]
    changed = True
    while changed:
        changed = False
        for u in range(n):
            for v in range(u + 1, n):
                if v not in a[u] and len(a[u]) + len(a[v]) >= n:
                    a[u].add(v)
                    a[v].add(u)
                    changed = True
    return all(len(a[v]) == n - 1 for v in range(n))


def is_tournament(n, adj):
    return all((v in adj[u]) != (u in adj[v])
               for u in range(n) for v in range(u + 1, n))


def complete_bipartite_parts(n, adj):
    parts = bipartite_parts(n, adj)
    if parts is None or not parts[1]:
        return None
    a, b = parts
    if all(len(adj[v]) == len(b) for v in a) and \
       all(len(adj[v]) == len(a) for v in b):
        return parts
    return None


def tournament_path(n, adj):
    """Redei: insertion construction, always succeeds in a tournament."""
    path = []
    for v in range(n):
        # Redei's slot: insert where both neighbours fit; O(n) search
        # per vertex, and a slot always exists in a tournament.
        placed = False
        for pos in range(len(path) + 1):
            ok_left = pos == 0 or v in adj[path[pos - 1]]
            ok_right = pos == len(path) or path[pos] in adj[v]
            if ok_left and ok_right:
                path.insert(pos, v)
                placed = True
                break
        if not placed:  # cannot happen in a tournament
            return None
    return path


def complete_bipartite_cycle(parts):
    a, b = parts
    if len(a) != len(b) or len(a) < 2:
        return None
    out = []
    for x, y in zip(a, b):
        out += [x, y]
    return out


def complete_bipartite_path(parts):
    a, b = sorted(parts, key=len, reverse=True)
    if len(a) - len(b) > 1 or not a:
        return None
    out = []
    for i, x in enumerate(a):
        out.append(x)
        if i < len(b):
            out.append(b[i])
    return out


# ------------------------------------------------ exact subset DP
def _dp_paths(n, adj, start, precedence_mask=None):
    """dp[mask] = bitmask of endpoints of paths from start visiting mask;
    parent[(mask,last)] = previous vertex."""
    full = (1 << n) - 1
    dp = {1 << start: 1 << start}
    parent = {}
    for mask in range(1 << n):
        ends = dp.get(mask)
        if not ends:
            continue
        e = ends
        while e:
            lsb = e & -e
            last = lsb.bit_length() - 1
            e ^= lsb
            for nxt in adj[last]:
                if (mask >> nxt) & 1:
                    continue
                if precedence_mask is not None and \
                        precedence_mask[nxt] & ~mask:
                    continue
                nmask = mask | (1 << nxt)
                if not (dp.get(nmask, 0) >> nxt) & 1:
                    dp[nmask] = dp.get(nmask, 0) | (1 << nxt)
                    parent[(nmask, nxt)] = last
    return dp, parent, full


def _reconstruct(parent, mask, last):
    path = [last]
    while (mask, last) in parent:
        last = parent[(mask, last)]
        mask ^= 1 << path[-1]
        path.append(last)
    return path[::-1]


def dp_cycle(n, adj):
    if n < 3 or n > DP_LIMIT:
        return None
    dp, parent, full = _dp_paths(n, adj, 0)
    ends = dp.get(full, 0)
    for last in range(n):
        if (ends >> last) & 1 and 0 in adj[last]:
            return _reconstruct(parent, full, last)
    return None


def dp_path(n, adj, start=None, end=None, precedence=None):
    if n == 0 or n > DP_LIMIT:
        return None
    pmask = None
    if precedence:
        pmask = [0] * n
        for a, b in precedence:  # a before b
            pmask[b] |= 1 << a
    starts = [start] if start is not None else range(n)
    for s in starts:
        if pmask is not None and pmask[s]:
            continue
        dp, parent, full = _dp_paths(n, adj, s, pmask)
        ends = dp.get(full, 0)
        cand = [end] if end is not None else range(n)
        for last in cand:
            if last is not None and (ends >> last) & 1:
                return _reconstruct(parent, full, last)
    return None


def count_paths(n, adj, start=None, end=None, directed=False):
    if n == 0:
        return 0
    if n == 1:
        return 1
    starts = [start] if start is not None else range(n)
    total = 0
    full = (1 << n) - 1
    for s in starts:
        dp = [[0] * n for _ in range(1 << n)]
        dp[1 << s][s] = 1
        for mask in range(1 << n):
            row = dp[mask]
            m = mask
            while m:
                lsb = m & -m
                last = lsb.bit_length() - 1
                m ^= lsb
                c = row[last]
                if not c:
                    continue
                for nxt in adj[last]:
                    if not (mask >> nxt) & 1:
                        dp[mask | (1 << nxt)][nxt] += c
        ends = [end] if end is not None else range(n)
        total += sum(dp[full][e] for e in ends if e is not None)
    return total


def count_cycles(n, adj, directed=False):
    """Distinct cycles: rotations fixed by start=0; undirected reversals
    identified (divide by 2), directed directions distinct."""
    if n < 3:
        return 0
    dp = [[0] * n for _ in range(1 << n)]
    dp[1][0] = 1
    for mask in range(1 << n):
        if not mask & 1:
            continue
        row = dp[mask]
        m = mask
        while m:
            lsb = m & -m
            last = lsb.bit_length() - 1
            m ^= lsb
            c = row[last]
            if not c:
                continue
            for nxt in adj[last]:
                if nxt != 0 and not (mask >> nxt) & 1:
                    dp[mask | (1 << nxt)][nxt] += c
    full = (1 << n) - 1
    total = sum(dp[full][last] for last in range(1, n) if 0 in adj[last])
    return total if directed else total // 2


def _can_complete(n, adj, mask, last, kind, end=None):
    """Memoised feasibility: extend path (mask,last) to all vertices,
    closing to 0 for a cycle / ending at end for a path."""
    from functools import lru_cache
    adjt = tuple(frozenset(a) for a in adj)
    full = (1 << n) - 1

    @lru_cache(maxsize=None)
    def go(mask, last):
        if mask == full:
            if kind == "cycle":
                return 0 in adjt[last]
            return end is None or last == end
        return any(not (mask >> v) & 1 and go(mask | (1 << v), v)
                   for v in adjt[last])

    return go(mask, last)


def lex_smallest_cycle(n, adj):
    if n < 3:
        return None
    path, mask = [0], 1
    while len(path) < n:
        placed = False
        for v in sorted(adj[path[-1]]):
            if not (mask >> v) & 1 and \
                    _can_complete(n, adj, mask | (1 << v), v, "cycle"):
                path.append(v)
                mask |= 1 << v
                placed = True
                break
        if not placed:
            return None
    return path if 0 in adj[path[-1]] else None


def lex_smallest_path(n, adj, start=None, end=None):
    starts = [start] if start is not None else range(n)
    for s in starts:
        if not _can_complete(n, adj, 1 << s, s, "path", end):
            continue
        path, mask = [s], 1 << s
        while len(path) < n:
            for v in sorted(adj[path[-1]]):
                if not (mask >> v) & 1 and _can_complete(
                        n, adj, mask | (1 << v), v, "path", end):
                    path.append(v)
                    mask |= 1 << v
                    break
            else:
                return None
        return path
    return None


def longest_path(n, adj):
    """Maximum-vertex path (exact subset DP). Returns the path."""
    best = []
    for s in range(n):
        dp, parent, _ = _dp_paths(n, adj, s)
        for mask, ends in dp.items():
            if bin(mask).count("1") <= len(best):
                continue
            last = (ends & -ends).bit_length() - 1
            best = _reconstruct(parent, mask, last)
    return best


def longest_cycle(n, adj):
    """Maximum-vertex cycle (exact subset DP), or [] if none."""
    best = []
    for s in range(n):
        dp, parent, _ = _dp_paths(n, adj, s)
        for mask, ends in dp.items():
            k = bin(mask).count("1")
            if k < 3 or k <= len(best):
                continue
            for last in range(n):
                if (ends >> last) & 1 and s in adj[last]:
                    best = _reconstruct(parent, mask, last)
                    break
    return best


# ------------------------------------------------ weighted doors
def _weight_fn(weights):
    if isinstance(weights, dict):
        return lambda u, v: weights.get((u, v))
    return lambda u, v: weights[u][v]


def weighted_cycle(n, adj, weights, maximize=False):
    """Held-Karp minimum/maximum weight Hamiltonian cycle.
    Returns (cost, cycle) or (None, None)."""
    w = _weight_fn(weights)
    INF = float("-inf") if maximize else float("inf")
    better = (lambda a, b: a > b) if maximize else (lambda a, b: a < b)
    dp = {(1, 0): 0}
    parent = {}
    for mask in range(1 << n):
        for last in range(n):
            cur = dp.get((mask, last))
            if cur is None:
                continue
            for nxt in adj[last]:
                if nxt == 0 or (mask >> nxt) & 1:
                    continue
                c = w(last, nxt)
                if c is None:
                    continue
                key = (mask | (1 << nxt), nxt)
                if key not in dp or better(cur + c, dp[key]):
                    dp[key] = cur + c
                    parent[key] = last
    full = (1 << n) - 1
    best, best_last = INF, None
    for last in range(1, n):
        cur = dp.get((full, last))
        c = w(last, 0)
        if cur is not None and c is not None and 0 in adj[last] and \
                better(cur + c, best):
            best, best_last = cur + c, last
    if best_last is None:
        return None, None
    return best, _reconstruct(parent, full, best_last)


def weighted_path(n, adj, weights, maximize=False, start=None, end=None):
    w = _weight_fn(weights)
    better = (lambda a, b: a > b) if maximize else (lambda a, b: a < b)
    starts = [start] if start is not None else range(n)
    best, best_path = None, None
    for s in starts:
        dp = {(1 << s, s): 0}
        parent = {}
        for mask in range(1 << n):
            for last in range(n):
                cur = dp.get((mask, last))
                if cur is None:
                    continue
                for nxt in adj[last]:
                    if (mask >> nxt) & 1:
                        continue
                    c = w(last, nxt)
                    if c is None:
                        continue
                    key = (mask | (1 << nxt), nxt)
                    if key not in dp or better(cur + c, dp[key]):
                        dp[key] = cur + c
                        parent[key] = last
        full = (1 << n) - 1
        ends = [end] if end is not None else range(n)
        for e in ends:
            cur = dp.get((full, e)) if e is not None else None
            if cur is not None and (best is None or better(cur, best)):
                best, best_path = cur, _reconstruct(parent, full, e)
    return best, best_path


def bottleneck_cycle(n, edges, weights, directed=False):
    """Minimise the largest edge on a Hamiltonian cycle: threshold
    search over sorted weights + exact DP decision at each threshold."""
    w = _weight_fn(weights)
    vals = sorted({w(u, v) for u, v in edges if w(u, v) is not None})
    lo, hi, best = 0, len(vals) - 1, (None, None)
    while lo <= hi:
        mid = (lo + hi) // 2
        sub = [(u, v) for u, v in edges
               if w(u, v) is not None and w(u, v) <= vals[mid]]
        cyc = dp_cycle(n, make_adj(n, sub, directed))
        if cyc is not None:
            best = (vals[mid], cyc)
            hi = mid - 1
        else:
            lo = mid + 1
    return best


# ------------------------------------------------ constraints & enumeration
def constrained_cycle(n, edges, directed=False, forced=(), forbidden=(),
                        node_cap=200000):
    """Hamiltonian cycle containing every forced edge and no forbidden
    edge, by pruned DFS. Returns (status, cycle): status in
    solved / impossible / censored."""
    forb = set()
    for u, v in forbidden:
        forb.add((u, v))
        if not directed:
            forb.add((v, u))
    kept = [(u, v) for u, v in edges if (u, v) not in forb]
    adj = make_adj(n, kept, directed)
    forced_adj = [set() for _ in range(n)]
    for u, v in forced:
        if v not in adj[u]:
            return "impossible", None
        forced_adj[u].add(v)
        if not directed:
            forced_adj[v].add(u)
    lim = 1 if directed else 2
    if any(len(forced_adj[v]) > lim for v in range(n)):
        return "impossible", None
    nodes = [0]
    path, used = [0], {0}

    def dfs():
        nodes[0] += 1
        if nodes[0] > node_cap:
            return "censored"
        if len(path) == n:
            if 0 not in adj[path[-1]]:
                return None
            cyc_edges = {(path[i], path[(i + 1) % n]) for i in range(n)}
            if not directed:
                cyc_edges |= {(b, a) for a, b in list(cyc_edges)}
            if all((u, v) in cyc_edges for u, v in forced):
                return list(path)
            return None
        last = path[-1]
        # forced move: an unused forced neighbour of last must come next
        # (undirected: unless it is 0 closing the cycle at the end)
        forced_next = [v for v in forced_adj[last] if v not in used]
        cands = forced_next if forced_next else \
            [v for v in adj[last] if v not in used]
        for v in sorted(cands, key=lambda x: len(adj[x])):
            path.append(v)
            used.add(v)
            r = dfs()
            if r is not None:
                return r
            path.pop()
            used.discard(v)
        return None

    r = dfs()
    if r == "censored":
        return "censored", None
    return ("solved", r) if r else ("impossible", None)


def enumerate_cycles(n, adj, k, directed=False):
    """Up to k distinct cycles (start fixed at 0; undirected reversals
    identified). Returns (cycles, censored): censored means a (k+1)-th
    cycle exists beyond the cap."""
    out = []
    path, used = [0], {0}

    def dfs():
        if len(out) > k:
            return
        if len(path) == n:
            if 0 in adj[path[-1]] and (directed or path[1] < path[-1]):
                out.append(list(path))
            return
        for v in sorted(adj[path[-1]]):
            if v not in used:
                path.append(v)
                used.add(v)
                dfs()
                path.pop()
                used.discard(v)

    dfs()
    return out[:k], len(out) > k


# ------------------------------------------------ large-instance doors
def backtracking_cycle(n, adj, directed=False, node_cap=1000000):
    """Pruned DFS for sparse instances beyond DP size. Pruning:
    unvisited vertices must keep >=2 neighbours in unvisited+{current,
    start} (undirected), and unvisited+current must stay connected.
    Returns (status, cycle, nodes)."""
    und = adj if not directed else make_adj(
        n, [(u, v) for u in range(n) for v in adj[u]], False)
    start = min(range(n), key=lambda v: len(adj[v]))
    path, used = [start], {start}
    nodes = [0]

    def pruned():
        if n > 80:  # cheap local check only; full prune is O(n+m)/node
            for v in und[path[-1]]:
                if v not in used and sum(
                        1 for u in und[v]
                        if u not in used or u in (path[-1], start)) < 2:
                    return True
            return False
        rest = [v for v in range(n) if v not in used]
        if not rest:
            return False
        allowed = set(rest) | {path[-1], start}
        for v in rest:
            if len(und[v] & allowed) < 2:
                return True
        seen, dq = {path[-1]}, deque([path[-1]])
        while dq:
            u = dq.popleft()
            for v in und[u]:
                if v not in seen and (v not in used or v == start):
                    seen.add(v)
                    dq.append(v)
        return any(v not in seen for v in rest)

    def dfs():
        nodes[0] += 1
        if nodes[0] > node_cap:
            return "censored"
        if len(path) == n:
            return list(path) if start in adj[path[-1]] else None
        if pruned():
            return None
        cands = [v for v in adj[path[-1]] if v not in used]
        for v in sorted(cands, key=lambda x: len(adj[x])):
            path.append(v)
            used.add(v)
            r = dfs()
            if r is not None:
                return r
            path.pop()
            used.discard(v)
        return None

    r = dfs()
    if r == "censored":
        return "censored", None, nodes[0]
    return ("solved" if r else "impossible"), r, nodes[0]


def rotation_extension(n, adj, seed=0, restarts=60, steps_per_restart=None):
    """Posa rotation-extension construction for large instances.
    Warnsdorff greedy path, then rotations move the endpoint until the
    path extends or closes. Success is a verified cycle; failure is
    censored, never impossible. Undirected door."""
    rng = random.Random(seed)
    if steps_per_restart is None:
        steps_per_restart = 300 * n
    for _ in range(restarts):
        start = rng.randrange(n)
        path, used = [start], {start}
        tried_endpoints = set()
        for _step in range(steps_per_restart):
            if len(path) == n and path[0] in adj[path[-1]]:
                return path
            outside = [v for v in adj[path[-1]] if v not in used]
            if outside:
                # Warnsdorff: fewest onward moves first, ties random
                rng.shuffle(outside)
                v = min(outside, key=lambda x: sum(
                    1 for u in adj[x] if u not in used))
                path.append(v)
                used.add(v)
                tried_endpoints = set()
                continue
            # rotations: endpoint adjacent to path[i] -> new endpoint
            # path[i+1]; skip endpoints already tried at this length
            rots = [i for i in range(len(path) - 1)
                    if path[i] in adj[path[-1]]
                    and path[i + 1] not in tried_endpoints]
            if not rots:
                # try the other end once, else restart
                if path[0] not in tried_endpoints:
                    tried_endpoints.add(path[0])
                    path.reverse()
                    continue
                break
            i = rng.choice(rots)
            tried_endpoints.add(path[-1])
            path = path[:i + 1] + path[:i:-1]
    return None


# ------------------------------------------------ classification & router
def classify(n, edges, directed=False):
    adj = make_adj(n, edges, directed)
    und = make_adj(n, edges, False)
    m = sum(len(a) for a in und) // 2
    parts = bipartite_parts(n, und)
    info = {
        "n": n, "m": m, "directed": directed,
        "density": (2 * m / (n * (n - 1))) if n > 1 else 0.0,
        "min_degree": min((len(und[v]) for v in range(n)), default=0),
        "connected": len(components(n, und)) <= 1,
        "bipartite_parts": [len(parts[0]), len(parts[1])] if parts else None,
        "dirac": (not directed) and dirac_holds(n, adj),
        "ore": (not directed) and ore_holds(n, adj),
        "tournament": directed and is_tournament(n, adj),
        "complete_bipartite": (not directed) and
            complete_bipartite_parts(n, adj) is not None,
    }
    if directed:
        info["strongly_connected"] = len(sccs(n, adj)) <= 1
    return info


def solve(n, edges, directed=False, kind="cycle", seed=0,
          node_cap=1000000):
    """The router: certificate -> construction -> DP -> backtracking ->
    rotation-extension. Returns a dict with status/method/answer."""
    adj = make_adj(n, edges, directed)
    info = classify(n, edges, directed)
    cert = impossibility_certificate(n, edges, directed, kind)
    if cert is not None:
        return {"status": "impossible-certified", "method": "certificate",
                "certificate": cert, "classify": info}
    if kind == "path" and info["tournament"]:
        return {"status": "solved", "method": "redei-insertion",
                "path": tournament_path(n, adj), "classify": info}
    if not directed:
        parts = complete_bipartite_parts(n, adj)
        if parts is not None:
            ans = complete_bipartite_cycle(parts) if kind == "cycle" \
                else complete_bipartite_path(parts)
            if ans is not None:
                return {"status": "solved",
                        "method": "complete-bipartite-construction",
                        kind: ans, "classify": info}
    if n <= DP_LIMIT:
        ans = dp_cycle(n, adj) if kind == "cycle" else dp_path(n, adj)
        if ans is not None:
            return {"status": "solved", "method": "subset-dp",
                    kind: ans, "classify": info}
        return {"status": "impossible", "method": "subset-dp",
                "classify": info}
    avg_deg = 2 * info["m"] / max(n, 1)
    if kind == "cycle" and not directed:
        # construction first at scale: success is verified, failure
        # falls through to exact search where that can still reach
        cyc = rotation_extension(n, adj, seed=seed)
        if cyc is not None and verify_cycle(n, edges, cyc):
            return {"status": "solved", "method": "rotation-extension",
                    "cycle": cyc, "classify": info}
    if kind == "cycle" and avg_deg <= 8 and n <= 80:
        status, cyc, nodes = backtracking_cycle(n, adj, directed, node_cap)
        if status != "censored":
            return {"status": status, "method": "backtracking",
                    "cycle": cyc, "nodes": nodes, "classify": info}
    return {"status": "censored", "method": "caps-reached",
            "classify": info}


def grid_graph(rows, cols, obstacles=frozenset()):
    """Grid with obstacles -> (n, edges, index) over free cells."""
    cells = [(r, c) for r in range(rows) for c in range(cols)
             if (r, c) not in obstacles]
    index = {cell: i for i, cell in enumerate(cells)}
    edges = []
    for r, c in cells:
        for dr, dc in ((0, 1), (1, 0)):
            nb = (r + dr, c + dc)
            if nb in index:
                edges.append((index[(r, c)], index[nb]))
    return len(cells), edges, index
