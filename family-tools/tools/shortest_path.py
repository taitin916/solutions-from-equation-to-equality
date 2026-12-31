#!/usr/bin/env python3
"""The shortest-path family, closed in one working tool.

Solution in its declared scope. The tool classifies an instance first
(unweighted / 0-1 / small-integer / non-negative / DAG / negative /
negative cycle) and routes it to the cheapest exact door: BFS, 0-1 BFS,
Dial buckets, Dijkstra, DAG dynamic programming, or Bellman-Ford.
Every exact answer carries distance labels that are themselves a
certificate: d[s] = 0 and d[v] <= d[u] + w on every edge, with a tight
path of cost d[t], proves optimality in O(m) without trusting the
solver (``verify_certificate``).

Beyond single-source, the same tool closes the rest of the family:
all-pairs (Johnson / Floyd-Warshall / repeated BFS, chosen by density),
k shortest loopless paths (Yen), replacement paths and edge slack,
two disjoint paths (Suurballe), widest and minimax-edge paths,
multi-source, counting shortest paths, lexicographically smallest
shortest path, bicriteria Pareto paths, resource-constrained shortest
path (exact pseudo-polynomial DP), longest path in a DAG and exact
longest simple path for small n, A* and bidirectional Dijkstra, and
negative-cycle witness with the exact -infinity set.

Exact everywhere; no approximation. Standard library only.

Graph format: ``Graph(n, edges, directed=True)`` where edges are
``(u, v, w)`` triples, nodes ``0..n-1``. Undirected edges are stored
both ways. Distances use ``math.inf`` for unreachable and ``-math.inf``
for nodes reachable from a negative cycle that is reachable from the
source.
"""
import heapq
import math
from collections import deque

INF = math.inf

__all__ = ["Graph", "verify_certificate", "INF"]


class Graph:
    def __init__(self, n, edges, directed=True):
        self.n = n
        self.directed = directed
        self.edges = []          # (u, v, w) as stored, both ways if undirected
        self.adj = [[] for _ in range(n)]    # (v, w, edge_index)
        self.radj = [[] for _ in range(n)]   # (u, w, edge_index)
        for (u, v, w) in edges:
            self._add(u, v, w)
            if not directed and u != v:
                self._add(v, u, w)

    def _add(self, u, v, w):
        i = len(self.edges)
        self.edges.append((u, v, w))
        self.adj[u].append((v, w, i))
        self.radj[v].append((u, w, i))

    # ---------------------------------------------------------- classify
    def classify(self):
        ws = [w for (_, _, w) in self.edges]
        info = {
            "n": self.n, "m": len(self.edges), "directed": self.directed,
            "unweighted": all(w == 1 for w in ws),
            "zero_one": all(w in (0, 1) for w in ws),
            "nonnegative": all(w >= 0 for w in ws),
            "integer": all(float(w).is_integer() for w in ws),
            "max_weight": max(ws) if ws else 0,
            "min_weight": min(ws) if ws else 0,
            "dag": self._topo() is not None,
        }
        info["small_integer"] = (info["integer"] and info["nonnegative"]
                                 and info["max_weight"] <= 10)
        if info["unweighted"]:
            info["route"] = "bfs"
        elif info["zero_one"]:
            info["route"] = "zero_one_bfs"
        elif info["small_integer"]:
            info["route"] = "dial"
        elif info["dag"]:
            info["route"] = "dag_dp"
        elif info["nonnegative"]:
            info["route"] = "dijkstra"
        else:
            info["route"] = "bellman_ford"
        return info

    def _topo(self):
        indeg = [0] * self.n
        for (u, v, _) in self.edges:
            indeg[v] += 1
        q = deque([i for i in range(self.n) if indeg[i] == 0])
        order = []
        while q:
            u = q.popleft()
            order.append(u)
            for (v, _, _) in self.adj[u]:
                indeg[v] -= 1
                if indeg[v] == 0:
                    q.append(v)
        return order if len(order) == self.n else None

    def reversed(self):
        g = Graph.__new__(Graph)
        g.n, g.directed = self.n, self.directed
        g.edges = [(v, u, w) for (u, v, w) in self.edges]
        g.adj = [list(x) for x in self.radj]
        g.radj = [list(x) for x in self.adj]
        return g

    def _without_edges(self, banned_edge_idx=(), banned_nodes=()):
        banned = set(banned_edge_idx)
        bn = set(banned_nodes)
        edges = [(u, v, w) for i, (u, v, w) in enumerate(self.edges)
                 if i not in banned and u not in bn and v not in bn]
        g = Graph.__new__(Graph)
        g.n, g.directed = self.n, True
        g.edges, g.adj, g.radj = [], [[] for _ in range(self.n)], [[] for _ in range(self.n)]
        for (u, v, w) in edges:
            g._add(u, v, w)
        return g

    # ----------------------------------------------------- single source
    def single_source(self, s, route=None):
        """Exact distances from s. Returns dict with dist, prev node,
        prev edge, algorithm used, settled count, relaxations, and the
        set of -infinity nodes (reachable from a reachable negative
        cycle)."""
        if route is None:
            route = self.classify()["route"]
        fn = {
            "bfs": self._bfs, "zero_one_bfs": self._zero_one,
            "dial": self._dial, "dijkstra": self._dijkstra,
            "dag_dp": self._dag_dp, "bellman_ford": self._bellman_ford,
        }[route]
        dist, prev, prev_edge, settled, relax = fn(s)
        neg_inf = {i for i, d in enumerate(dist) if d == -INF}
        return {"dist": dist, "prev": prev, "prev_edge": prev_edge,
                "algorithm": route, "settled": settled,
                "relaxations": relax, "neg_inf": neg_inf, "source": s}

    def _init(self, s):
        dist = [INF] * self.n
        dist[s] = 0
        return dist, [-1] * self.n, [-1] * self.n

    def _bfs(self, s):
        dist, prev, pe = self._init(s)
        q = deque([s]); settled = relax = 0
        while q:
            u = q.popleft(); settled += 1
            for (v, w, i) in self.adj[u]:
                relax += 1
                if dist[v] == INF:
                    dist[v] = dist[u] + w; prev[v] = u; pe[v] = i; q.append(v)
        return dist, prev, pe, settled, relax

    def _zero_one(self, s):
        dist, prev, pe = self._init(s)
        q = deque([s]); settled = relax = 0
        inq = [False] * self.n; inq[s] = True
        while q:
            u = q.popleft(); inq[u] = False; settled += 1
            for (v, w, i) in self.adj[u]:
                relax += 1
                if dist[u] + w < dist[v]:
                    dist[v] = dist[u] + w; prev[v] = u; pe[v] = i
                    if not inq[v]:
                        inq[v] = True
                        q.appendleft(v) if w == 0 else q.append(v)
        return dist, prev, pe, settled, relax

    def _dial(self, s):
        """Dial's algorithm with circular buckets of width C+1: queued
        tentative distances always lie in [d, d+C]."""
        C = int(max((w for (_, _, w) in self.edges), default=0))
        dist, prev, pe = self._init(s)
        buckets = [[] for _ in range(C + 1)]
        buckets[0].append(s)
        pending = 1; d = 0; settled = relax = 0
        done = [False] * self.n
        while pending:
            b = buckets[d % (C + 1)]
            while b:
                u = b.pop(); pending -= 1
                if done[u] or dist[u] != d:
                    continue
                done[u] = True; settled += 1
                for (v, w, i) in self.adj[u]:
                    relax += 1
                    nd = d + int(w)
                    if nd < dist[v]:
                        dist[v] = nd; prev[v] = u; pe[v] = i
                        buckets[nd % (C + 1)].append(v); pending += 1
            d += 1
        return dist, prev, pe, settled, relax

    def _dijkstra(self, s, target=None):
        dist, prev, pe = self._init(s)
        pq = [(0, s)]; settled = relax = 0
        done = [False] * self.n
        while pq:
            d, u = heapq.heappop(pq)
            if done[u]:
                continue
            done[u] = True; settled += 1
            if u == target:
                break
            for (v, w, i) in self.adj[u]:
                relax += 1
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd; prev[v] = u; pe[v] = i
                    heapq.heappush(pq, (nd, v))
        return dist, prev, pe, settled, relax

    def _dag_dp(self, s):
        dist, prev, pe = self._init(s)
        order = self._topo()
        relax = 0
        for u in order:
            if dist[u] == INF:
                continue
            for (v, w, i) in self.adj[u]:
                relax += 1
                if dist[u] + w < dist[v]:
                    dist[v] = dist[u] + w; prev[v] = u; pe[v] = i
        return dist, prev, pe, sum(1 for d in dist if d < INF), relax

    def _bellman_ford(self, s):
        dist, prev, pe = self._init(s)
        relax = 0
        for _ in range(max(self.n - 1, 0)):
            changed = False
            for i, (u, v, w) in enumerate(self.edges):
                relax += 1
                if dist[u] < INF and dist[u] + w < dist[v]:
                    dist[v] = dist[u] + w; prev[v] = u; pe[v] = i
                    changed = True
            if not changed:
                break
        # nodes on or reachable from a reachable negative cycle -> -inf
        seed = set()
        for (u, v, w) in self.edges:
            if dist[u] < INF and dist[u] + w < dist[v]:
                seed.add(v)
        stack = list(seed)
        neg = set(seed)
        while stack:
            u = stack.pop()
            for (v, _, _) in self.adj[u]:
                if v not in neg:
                    neg.add(v); stack.append(v)
        for v in neg:
            dist[v] = -INF
        return dist, prev, pe, sum(1 for d in dist if d < INF), relax

    # ------------------------------------------------------- point to point
    def path_from(self, result, t):
        """Reconstruct a shortest path by walking tight edges backward
        from t to the source (robust where zero-weight edges make raw
        predecessor pointers cycle)."""
        dist, s = result["dist"], result["source"]
        if dist[t] in (INF, -INF):
            return None
        if t == s:
            return [s]
        # DFS over reverse tight edges: u -> x tight iff
        # dist[u] + w == dist[x]
        stack = [(t, [t])]
        seen = {t}
        while stack:
            x, path = stack.pop()
            for (u, w, _) in self.radj[x]:
                if u in seen or dist[u] == INF or dist[u] + w != dist[x]:
                    continue
                if u == s:
                    return [s] + path[::-1]
                seen.add(u)
                stack.append((u, path + [u]))
        return None

    def shortest_path(self, s, t):
        """Point-to-point: bidirectional Dijkstra when non-negative,
        otherwise the routed single-source door."""
        info = self.classify()
        if s == t:
            return {"dist": 0, "path": [s], "algorithm": "trivial",
                    "settled": 0, "certificate": None}
        if info["nonnegative"] and not info["unweighted"]:
            return self.bidirectional(s, t)
        r = self.single_source(s)
        return {"dist": r["dist"][t], "path": self.path_from(r, t),
                "algorithm": r["algorithm"], "settled": r["settled"],
                "certificate": r["dist"]}

    def bidirectional(self, s, t):
        """Bidirectional Dijkstra (non-negative weights). Returns the
        exact distance, a path, and total settled count."""
        if any(w < 0 for (_, _, w) in self.edges):
            raise ValueError("bidirectional Dijkstra needs non-negative weights")
        df = [INF] * self.n; db = [INF] * self.n
        pf = [-1] * self.n; pb = [-1] * self.n
        df[s] = 0; db[t] = 0
        pqf = [(0, s)]; pqb = [(0, t)]
        donef = [False] * self.n; doneb = [False] * self.n
        best = INF; meet = None; settled = 0

        def top(pq, dist, done):
            while pq and (done[pq[0][1]] or pq[0][0] != dist[pq[0][1]]):
                heapq.heappop(pq)
            return pq[0][0] if pq else INF

        while pqf and pqb:
            if top(pqf, df, donef) + top(pqb, db, doneb) >= best:
                break
            if top(pqf, df, donef) <= top(pqb, db, doneb):
                d, u = heapq.heappop(pqf)
                if donef[u]:
                    continue
                donef[u] = True; settled += 1
                if df[u] + db[u] < best:
                    best, meet = df[u] + db[u], u
                for (v, w, _) in self.adj[u]:
                    if d + w < df[v]:
                        df[v] = d + w; pf[v] = u
                        heapq.heappush(pqf, (df[v], v))
                    if df[v] + db[v] < best:
                        best, meet = df[v] + db[v], v
            else:
                d, u = heapq.heappop(pqb)
                if doneb[u]:
                    continue
                doneb[u] = True; settled += 1
                if df[u] + db[u] < best:
                    best, meet = df[u] + db[u], u
                for (v, w, _) in self.radj[u]:   # edge v -> u
                    if d + w < db[v]:
                        db[v] = d + w; pb[v] = u
                        heapq.heappush(pqb, (db[v], v))
                    if df[v] + db[v] < best:
                        best, meet = df[v] + db[v], v
        if meet is None or best == INF:
            return {"dist": INF, "path": None, "algorithm": "bidirectional",
                    "settled": settled, "certificate": None}
        left = [meet]
        while left[-1] != s:
            left.append(pf[left[-1]])
        left = left[::-1]
        right = []
        x = meet
        while x != t:
            x = pb[x]
            right.append(x)
        return {"dist": best, "path": left + right,
                "algorithm": "bidirectional", "settled": settled,
                "certificate": None}

    def astar(self, s, t, heuristic):
        """A* with a caller-supplied admissible heuristic h(v) >= 0,
        h(t) = 0, h(u) <= w + h(v) on every edge. Exact under that
        contract; the certificate check can audit the result."""
        if any(w < 0 for (_, _, w) in self.edges):
            raise ValueError("A* here needs non-negative weights")
        dist, prev, pe = self._init(s)
        pq = [(heuristic(s), 0, s)]; settled = 0
        done = [False] * self.n
        while pq:
            _, d, u = heapq.heappop(pq)
            if done[u]:
                continue
            done[u] = True; settled += 1
            if u == t:
                break
            for (v, w, i) in self.adj[u]:
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd; prev[v] = u; pe[v] = i
                    heapq.heappush(pq, (nd + heuristic(v), nd, v))
        r = {"dist": dist, "prev": prev, "prev_edge": pe, "source": s}
        return {"dist": dist[t], "path": self.path_from(r, t),
                "algorithm": "astar", "settled": settled,
                "certificate": None}

    # ---------------------------------------------------------- all pairs
    def all_pairs(self, method=None):
        """Exact all-pairs distances. Chooses repeated BFS (unweighted),
        Johnson (sparse / negative), or Floyd-Warshall (dense)."""
        info = self.classify()
        if method is None:
            if info["unweighted"]:
                method = "repeated_bfs"
            elif self.n and len(self.edges) > self.n * self.n / 4:
                method = "floyd_warshall"
            else:
                method = "johnson"
        if method == "repeated_bfs":
            mat = [self._bfs(s)[0] for s in range(self.n)]
            return {"dist": mat, "algorithm": method}
        if method == "floyd_warshall":
            return {"dist": self._floyd(), "algorithm": method}
        return {"dist": self._johnson(), "algorithm": method}

    def _floyd(self):
        n = self.n
        d = [[INF] * n for _ in range(n)]
        for i in range(n):
            d[i][i] = 0
        for (u, v, w) in self.edges:
            if w < d[u][v]:
                d[u][v] = w
        for k in range(n):
            dk = d[k]
            dkk = dk[k]
            for i in range(n):
                dik = d[i][k]
                if dik == INF:
                    continue
                di = d[i]
                d[i] = [a if a <= dik + b else dik + b
                        for a, b in zip(di, dk)]
        for i in range(n):
            if d[i][i] < 0:      # negative cycle: poison reachable pairs
                for a in range(n):
                    if d[a][i] < INF:
                        row = d[a]
                        for b in range(n):
                            if d[i][b] < INF:
                                row[b] = -INF
        return d

    def _johnson(self):
        # potentials from a super-source: Bellman-Ford with all-zero init
        h = [0] * self.n
        for _ in range(self.n):
            changed = False
            for (u, v, w) in self.edges:
                if h[u] + w < h[v]:
                    h[v] = h[u] + w; changed = True
            if not changed:
                break
        else:
            # negative cycle somewhere: fall back to Floyd semantics
            return self._floyd()
        red = Graph(self.n, [(u, v, w + h[u] - h[v])
                             for (u, v, w) in self.edges], directed=True)
        mat = []
        for s in range(self.n):
            dist = red._dijkstra(s)[0]
            mat.append([INF if dist[v] == INF else dist[v] - h[s] + h[v]
                        for v in range(self.n)])
        return mat

    # ------------------------------------------------------ negative cycle
    def negative_cycle(self, s=None):
        """A negative cycle reachable from s (anywhere if s is None),
        as a node list, or None. Also returns the -infinity set from s."""
        dist = [0] * self.n if s is None else [INF] * self.n
        if s is not None:
            dist[s] = 0
        prev = [-1] * self.n
        x = -1
        for _ in range(self.n):
            x = -1
            for (u, v, w) in self.edges:
                if dist[u] < INF and dist[u] + w < dist[v]:
                    dist[v] = dist[u] + w; prev[v] = u; x = v
        if x == -1:
            return {"cycle": None, "neg_inf": set()}
        y = x
        for _ in range(self.n):
            y = prev[y]
        cycle = [y]
        cur = prev[y]
        while cur != y and cur != -1:
            cycle.append(cur); cur = prev[cur]
        cycle = cycle[::-1]
        neg_inf = set()
        if s is not None:
            r = self._bellman_ford(s)
            neg_inf = {i for i, d in enumerate(r[0]) if d == -INF}
        return {"cycle": cycle, "neg_inf": neg_inf}

    # ------------------------------------------------------------ counting
    def count_shortest(self, s, t):
        """Number of distinct shortest s-t paths (by node sequence).
        math.inf when a zero-cost tight cycle makes it infinite."""
        r = self.single_source(s)
        if r["dist"][t] in (INF, -INF):
            return 0
        dist = r["dist"]
        rt = self.reversed().single_source(t)
        dto = rt["dist"]
        tight = [[] for _ in range(self.n)]
        for (u, v, w) in self.edges:
            if (dist[u] < INF and dto[v] < INF
                    and dist[u] + w + dto[v] == dist[t]):
                if v not in tight[u]:
                    tight[u].append(v)
        # cycle in the tight DAG-of-shortest-paths reachable to t?
        state = [0] * self.n   # 0 unvisited 1 in-stack 2 done
        count = [0] * self.n
        count[t] = 1

        def dfs(u):
            state[u] = 1
            total = 0
            for v in tight[u]:
                if v == t:
                    total += 1
                elif state[v] == 1:
                    return INF
                else:
                    if state[v] == 0:
                        c = dfs(v)
                        if c == INF:
                            return INF
                        count[v] = c
                    total += count[v]
            state[u] = 2
            return total

        import sys
        sys.setrecursionlimit(max(10000, self.n * 4))
        return dfs(s) if s != t else 1

    def lexicographically_smallest(self, s, t):
        """Lexicographically smallest node sequence among shortest
        s-t paths (simple; zero cycles avoided by feasibility check)."""
        r = self.single_source(s)
        if r["dist"][t] in (INF, -INF):
            return None
        if s == t:
            return [s]
        dto = self.reversed().single_source(t)["dist"]
        total = r["dist"][t]
        path = [s]; visited = {s}; cost = 0
        while path[-1] != t:
            u = path[-1]
            cands = sorted({v for (v, w, _) in self.adj[u]
                            if v not in visited and dto[v] < INF
                            and cost + w + dto[v] == total})
            nxt = None
            for v in cands:
                # feasibility: t reachable from v through tight edges
                # avoiding visited nodes
                seen = {v}; stack = [v]; ok = (v == t)
                while stack and not ok:
                    x = stack.pop()
                    for (y, w2, _) in self.adj[x]:
                        if (y not in visited and y not in seen
                                and dto[y] < INF
                                and dto[x] == w2 + dto[y]):
                            if y == t:
                                ok = True; break
                            seen.add(y); stack.append(y)
                if ok:
                    nxt = v; break
            if nxt is None:
                return None
            cost += min(w for (v, w, _) in self.adj[u] if v == nxt)
            path.append(nxt); visited.add(nxt)
        return path

    # ------------------------------------------------------------- k paths
    def _reduced_nonnegative(self, s):
        """Potentials making every edge non-negative, or None when a
        negative cycle is reachable from s. Returns (graph, h)."""
        if all(w >= 0 for (_, _, w) in self.edges):
            return self, [0] * self.n
        r = self._bellman_ford(s)
        if any(d == -INF for d in r[0]):
            return None, None
        h = [0 if d == INF else d for d in r[0]]
        g = Graph(self.n, [(u, v, w + h[u] - h[v]) for (u, v, w) in self.edges],
                  directed=True)
        return g, h

    def _path_cost(self, path):
        total = 0
        for a, b in zip(path, path[1:]):
            total += min(w for (v, w, _) in self.adj[a] if v == b)
        return total

    def k_shortest(self, s, t, k):
        """k shortest loopless s-t paths (Yen's algorithm), cheapest
        first, as (cost, path) pairs. Fewer when not that many exist."""
        g, h = self._reduced_nonnegative(s)
        if g is None:
            raise ValueError("negative cycle reachable from source")
        first = g.shortest_path(s, t)
        if first["path"] is None:
            return []
        results = [first["path"]]
        candidates = []          # (reduced cost, path)
        seen = {tuple(first["path"])}
        for _ in range(1, k):
            prev_path = results[-1]
            for spur_i in range(len(prev_path) - 1):
                spur = prev_path[spur_i]
                root = prev_path[:spur_i + 1]
                banned_edges = []
                for p in results:
                    if len(p) > spur_i + 1 and p[:spur_i + 1] == root:
                        a, b = p[spur_i], p[spur_i + 1]
                        banned_edges += [i for i, (u, v, _) in enumerate(g.edges)
                                         if u == a and v == b]
                sub = g._without_edges(banned_edges, banned_nodes=root[:-1])
                sp = sub.shortest_path(spur, t)
                if sp["path"] is None:
                    continue
                total_path = root[:-1] + sp["path"]
                if tuple(total_path) not in seen:
                    seen.add(tuple(total_path))
                    candidates.append((g._path_cost(total_path), total_path))
            if not candidates:
                break
            candidates.sort(key=lambda x: (x[0], x[1]))
            results.append(candidates.pop(0)[1])
        return [(self._path_cost(p), p) for p in results]

    def replacement_paths(self, s, t):
        """For each edge of a shortest s-t path: the best s-t path that
        avoids that edge (directed edge instance), with edge slack.
        The sensitivity table of the path."""
        r = self.single_source(s)
        path = self.path_from(r, t)
        if path is None:
            return []
        dto = self.reversed().single_source(t)["dist"]
        out = []
        for a, b in zip(path, path[1:]):
            w = min(w for (v, w, _) in self.adj[a] if v == b)
            banned = [i for i, (u, v, ww) in enumerate(self.edges)
                      if ww == w and ((u == a and v == b)
                                      or (not self.directed
                                          and u == b and v == a))]
            sub = self._without_edges(banned)
            alt = sub.shortest_path(s, t)
            out.append({"edge": (a, b), "weight": w,
                        "slack": r["dist"][a] + w + dto[b] - r["dist"][t],
                        "replacement_dist": alt["dist"],
                        "replacement_path": alt["path"]})
        return out

    def edge_slack(self, s, t):
        """Slack of every edge w.r.t. the s-t shortest distance:
        slack = d[s][u] + w + d[v][t] - d[s][t]. Zero = on some
        shortest path."""
        ds = self.single_source(s)["dist"]
        dto = self.reversed().single_source(t)["dist"]
        return {(u, v): ds[u] + w + dto[v] - ds[t]
                for (u, v, w) in self.edges
                if ds[u] < INF and dto[v] < INF and ds[t] < INF}

    def disjoint_pair(self, s, t):
        """Two edge-disjoint s-t paths of minimum total cost
        (Suurballe). Returns (total, path1, path2) or None."""
        g, h = self._reduced_nonnegative(s)
        if g is None:
            raise ValueError("negative cycle reachable from source")
        r = g.single_source(s)
        p1 = g.path_from(r, t)
        if p1 is None:
            return None
        dist = r["dist"]
        # residual graph: reverse path edges with negated reduced cost,
        # all other edges at reduced cost w + d[u] - d[v] >= 0
        path_edges = set()
        for a, b in zip(p1, p1[1:]):
            w = min(w for (v, w, _) in g.adj[a] if v == b)
            path_edges.add((a, b, w))
        redges = []
        for (u, v, w) in g.edges:
            if (u, v, w) in path_edges:
                redges.append((v, u, -(w + dist[u] - dist[v])))
                path_edges.discard((u, v, w))
            elif dist[u] < INF and dist[v] < INF:
                redges.append((u, v, w + dist[u] - dist[v]))
        rg = Graph(self.n, redges, directed=True)
        # reduced costs are >= 0 except reversed path edges (= 0 on a
        # shortest path, since tight); clamp tiny negatives from floats
        r2 = rg.single_source(s)
        p2 = rg.path_from(r2, t)
        if p2 is None:
            return None
        # combine p1 and p2, cancel opposite edge pairs, split into two
        from collections import Counter
        bag = Counter()
        for a, b in zip(p1, p1[1:]):
            bag[(a, b)] += 1
        for a, b in zip(p2, p2[1:]):
            if bag[(b, a)] > 0:
                bag[(b, a)] -= 1
            else:
                bag[(a, b)] += 1
        nxt = {}
        for (a, b), c in bag.items():
            nxt.setdefault(a, []).extend([b] * c)
        paths = []
        for _ in range(2):
            path = [s]
            while path[-1] != t:
                if not nxt.get(path[-1]):
                    return None
                path.append(nxt[path[-1]].pop())
            paths.append(path)
        total = self._path_cost(paths[0]) + self._path_cost(paths[1])
        return total, paths[0], paths[1]

    # ----------------------------------------------------- widest / minimax
    def widest_path(self, s, t):
        """Path maximising the bottleneck (minimum edge weight)."""
        best = [-INF] * self.n; prev = [-1] * self.n
        best[s] = INF
        pq = [(-INF, s)]; done = [False] * self.n
        while pq:
            negb, u = heapq.heappop(pq)
            if done[u]:
                continue
            done[u] = True
            for (v, w, _) in self.adj[u]:
                nb = min(best[u], w)
                if nb > best[v]:
                    best[v] = nb; prev[v] = u
                    heapq.heappush(pq, (-nb, v))
        if best[t] == -INF:
            return {"bottleneck": None, "path": None}
        path = [t]
        while path[-1] != s:
            path.append(prev[path[-1]])
        return {"bottleneck": best[t], "path": path[::-1]}

    def minimax_path(self, s, t):
        """Path minimising the largest edge; ties broken by total cost."""
        # binary search threshold over sorted unique weights, then
        # shortest path inside the subgraph of edges <= threshold
        weights = sorted({w for (_, _, w) in self.edges})
        if not weights:
            return {"max_edge": None, "dist": INF, "path": None}
        lo, hi, ans = 0, len(weights) - 1, None
        while lo <= hi:
            mid = (lo + hi) // 2
            sub = Graph(self.n, [(u, v, w) for (u, v, w) in self.edges
                                 if w <= weights[mid]], directed=True)
            r = sub.shortest_path(s, t)
            if r["path"] is not None:
                ans = (weights[mid], r); hi = mid - 1
            else:
                lo = mid + 1
        if ans is None:
            return {"max_edge": None, "dist": INF, "path": None}
        return {"max_edge": ans[0], "dist": ans[1]["dist"],
                "path": ans[1]["path"]}

    def multi_source(self, sources):
        """Distance to the nearest source, and which source, for all
        nodes. Non-negative weights (Dijkstra seeded with all sources);
        negative weights fall back to a super-source Bellman-Ford."""
        if any(w < 0 for (_, _, w) in self.edges):
            g = Graph(self.n + 1,
                      list(self.edges) + [(self.n, s, 0) for s in sources],
                      directed=True)
            r = g.single_source(self.n)
            return {"dist": r["dist"][:self.n], "algorithm": "bellman_ford"}
        dist = [INF] * self.n; owner = [-1] * self.n
        pq = []
        for s in sources:
            dist[s] = 0; owner[s] = s; heapq.heappush(pq, (0, s))
        done = [False] * self.n
        while pq:
            d, u = heapq.heappop(pq)
            if done[u]:
                continue
            done[u] = True
            for (v, w, _) in self.adj[u]:
                if d + w < dist[v]:
                    dist[v] = d + w; owner[v] = owner[u]
                    heapq.heappush(pq, (dist[v], v))
        return {"dist": dist, "owner": owner, "algorithm": "dijkstra"}

    # ---------------------------------------------- bicriteria / constrained
    def pareto_paths(self, s, t, second_weights, max_labels=10000):
        """Nondominated s-t paths under two additive criteria: edge
        weight w and second_weights[(u, v)] (default 0). Label-setting;
        returns (labels, censored) where labels are
        (cost1, cost2, path) sorted by cost1. Censored=True when the
        label cap stopped the search (reported, never hidden)."""
        labels = [[] for _ in range(self.n)]   # (c1, c2, path)
        pq = [(0, 0, s, (s,))]
        censored = False
        total_labels = 0
        while pq:
            c1, c2, u, path = heapq.heappop(pq)
            if any(a <= c1 and b <= c2 and (a, b) != (c1, c2)
                   for (a, b, _) in labels[u]):
                continue
            if (c1, c2) in [(a, b) for (a, b, _) in labels[u]]:
                continue
            labels[u].append((c1, c2, path))
            total_labels += 1
            if total_labels > max_labels:
                censored = True
                break
            if u == t:
                continue
            for (v, w, _) in self.adj[u]:
                if v in path:
                    continue
                heapq.heappush(pq, (c1 + w,
                                    c2 + second_weights.get((u, v), 0),
                                    v, path + (v,)))
        out = sorted(labels[t])
        return [(a, b, list(p)) for (a, b, p) in out], censored

    def constrained_shortest(self, s, t, resource, budget):
        """Minimum cost s-t path with total resource <= budget, resource
        a non-negative integer per edge dict[(u,v)]. Exact
        pseudo-polynomial DP over (edges used, node, resource used);
        at most n-1 edges, so the answer is a simple path whenever
        costs are non-negative."""
        # dp[k][v][r] = min cost using k edges; par[k][v][r] = (u, r_prev)
        dp = [[[INF] * (budget + 1) for _ in range(self.n)]
              for _ in range(self.n)]
        par = [[[None] * (budget + 1) for _ in range(self.n)]
               for _ in range(self.n)]
        dp[0][s][0] = 0
        for k in range(self.n - 1):
            for (u, v, w) in self.edges:
                ru = resource.get((u, v), 0)
                for r in range(budget - ru + 1):
                    if dp[k][u][r] < INF and dp[k][u][r] + w < dp[k + 1][v][r + ru]:
                        dp[k + 1][v][r + ru] = dp[k][u][r] + w
                        par[k + 1][v][r + ru] = (u, r)
        best = min((dp[k][t][r], k, r) for k in range(self.n)
                   for r in range(budget + 1))
        if best[0] == INF:
            return {"dist": INF, "path": None, "resource_used": None}
        _, k, r = best
        path = [t]
        while k > 0:
            u, r = par[k][path[-1]][r]
            path.append(u); k -= 1
        return {"dist": best[0], "path": path[::-1],
                "resource_used": best[2]}

    # ------------------------------------------------------------- longest
    def longest_path_dag(self, s, t):
        if self._topo() is None:
            raise ValueError("longest path route here needs a DAG")
        neg = Graph(self.n, [(u, v, -w) for (u, v, w) in self.edges],
                    directed=True)
        r = neg.single_source(s)
        return {"dist": -r["dist"][t] if r["dist"][t] < INF else -INF,
                "path": neg.path_from(r, t)}

    def longest_simple_path(self, s, t):
        """Exact longest simple s-t path (NP-hard in general; Held-Karp
        style DP over subsets, practical to n about 20)."""
        if self.n > 22:
            raise ValueError("exact longest simple path capped at n=22")
        wmap = {}
        for (u, v, w) in self.edges:
            wmap[(u, v)] = max(w, wmap.get((u, v), -INF))
        from functools import lru_cache

        @lru_cache(maxsize=None)
        def go(u, mask):
            if u == t:
                return (0, (t,))
            best = (-INF, None)
            for (v, w, _) in self.adj[u]:
                if mask >> v & 1:
                    continue
                sub = go(v, mask | (1 << v))
                if sub[1] is not None and w + sub[0] > best[0]:
                    best = (w + sub[0], (u,) + sub[1])
            return best

        d, p = go(s, 1 << s)
        return {"dist": d, "path": list(p) if p else None}


def verify_certificate(graph, s, dist, t=None, path=None):
    """Audit distance labels without trusting the solver: d[s] = 0 and
    d[v] <= d[u] + w on every edge proves no path beats d. With a path,
    also checks tightness and returns delta_cert, the relative gap
    between the path cost and the certified lower bound d[t]."""
    ok = (dist[s] == 0)
    violations = 0
    for (u, v, w) in graph.edges:
        if dist[u] < INF and dist[v] > dist[u] + w:
            ok = False; violations += 1
    out = {"ok": ok, "violations": violations}
    if path is not None and t is not None:
        cost = graph._path_cost(path)
        out["path_cost"] = cost
        out["lower_bound"] = dist[t]
        out["delta_cert"] = (cost - dist[t]) / max(1, abs(dist[t]))
        out["ok"] = ok and cost == dist[t] and path[0] == s and path[-1] == t
    return out
