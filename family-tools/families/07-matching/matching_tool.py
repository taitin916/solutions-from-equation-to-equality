#!/usr/bin/env python3
"""Matching family — one working tool, every door exact, certificates included.

Doors:
  bipartite cardinality  Hopcroft-Karp + Koenig cover + Hall witness
  bipartite weighted     Hungarian assignment + dual potentials
  general cardinality    Edmonds blossom + Tutte-Berge witness
  stable                 Gale-Shapley (proposer-optimal)
  counting               perfect matchings (bipartite/general), all
                         matchings, matching polynomial, enumeration
  structure              allowed/essential edges, forced/forbidden
                         extension, bipartite edge-colouring,
                         factor-critical, matching-covered
  weighted general       exact subset DP (n <= 22)
  approximation/online   greedy maximal (1/2), Ranking online
  planar grid            Kasteleyn Pfaffian domino counting (exact)

Standard library only. Every exact door returns its certificate beside
the matching where the theory gives one, and the check_* functions
re-verify a certificate without trusting the solver.
"""
from collections import deque

__all__ = [
    "hopcroft_karp", "bipartite_max", "hall_witness", "hungarian",
    "blossom_max", "tutte_witness", "stable_matching",
    "count_perfect_bipartite", "count_perfect_general",
    "count_all_matchings", "matching_polynomial", "enumerate_matchings",
    "allowed_essential", "extend_matching", "bipartite_edge_coloring",
    "weighted_general_dp", "greedy_matching", "online_bipartite",
    "grid_domino_count", "factor_critical", "matching_covered",
    "check_matching", "check_cover", "check_duals", "check_tutte",
    "check_stable", "solve",
]


# ---------------------------------------------------------------- bipartite
def hopcroft_karp(n_left, n_right, edges):
    """Maximum bipartite matching. Returns (match_l, match_r) lists.
    Standard layered version with a NIL sentinel (vertex 0 in the
    1-indexed internal numbering)."""
    import sys
    if sys.getrecursionlimit() < 10000:
        sys.setrecursionlimit(10000)
    adj = [[] for _ in range(n_left + 1)]
    for a, b in edges:
        adj[a + 1].append(b + 1)
    pair_u = [0] * (n_left + 1)
    pair_v = [0] * (n_right + 1)
    dist = [0] * (n_left + 1)
    INF = float("inf")

    def bfs():
        q = deque()
        for u in range(1, n_left + 1):
            if pair_u[u] == 0:
                dist[u] = 0
                q.append(u)
            else:
                dist[u] = INF
        dist[0] = INF
        while q:
            u = q.popleft()
            if dist[u] < dist[0]:
                for v in adj[u]:
                    if dist[pair_v[v]] == INF:
                        dist[pair_v[v]] = dist[u] + 1
                        q.append(pair_v[v])
        return dist[0] != INF

    def dfs(u):
        if u == 0:
            return True
        for v in adj[u]:
            if dist[pair_v[v]] == dist[u] + 1 and dfs(pair_v[v]):
                pair_u[u] = v
                pair_v[v] = u
                return True
        dist[u] = INF
        return False

    while bfs():
        for u in range(1, n_left + 1):
            if pair_u[u] == 0:
                dfs(u)
    match_l = [pair_u[u + 1] - 1 for u in range(n_left)]
    match_r = [pair_v[v + 1] - 1 for v in range(n_right)]
    return match_l, match_r


def _alternating_reachable(n_left, n_right, edges, match_l, match_r):
    """Vertices reachable by alternating paths from free left vertices."""
    adj = [[] for _ in range(n_left)]
    for a, b in edges:
        adj[a].append(b)
    seen_l = [False] * n_left
    seen_r = [False] * n_right
    q = deque()
    for u in range(n_left):
        if match_l[u] == -1:
            seen_l[u] = True
            q.append(u)
    while q:
        u = q.popleft()
        for v in adj[u]:
            if match_l[u] == v or seen_r[v]:
                continue
            seen_r[v] = True
            w = match_r[v]
            if w != -1 and not seen_l[w]:
                seen_l[w] = True
                q.append(w)
    return seen_l, seen_r


def bipartite_max(n_left, n_right, edges):
    """Maximum matching + Koenig minimum vertex cover (the certificate:
    |cover| == |matching| proves both optimal)."""
    match_l, match_r = hopcroft_karp(n_left, n_right, edges)
    seen_l, seen_r = _alternating_reachable(
        n_left, n_right, edges, match_l, match_r)
    matching = [(u, match_l[u]) for u in range(n_left) if match_l[u] != -1]
    cover_left = [u for u in range(n_left) if not seen_l[u]]
    cover_right = [v for v in range(n_right) if seen_r[v]]
    return {"matching": matching, "size": len(matching),
            "cover_left": cover_left, "cover_right": cover_right,
            "match_l": match_l, "match_r": match_r}


def hall_witness(n_left, n_right, edges):
    """Set S of left vertices with |S| - |N(S)| = n_left - |maximum
    matching|: the exact shortfall, named. Empty when left saturates."""
    match_l, match_r = hopcroft_karp(n_left, n_right, edges)
    seen_l, seen_r = _alternating_reachable(
        n_left, n_right, edges, match_l, match_r)
    S = [u for u in range(n_left) if seen_l[u]]
    NS = [v for v in range(n_right) if seen_r[v]]
    size = sum(1 for u in range(n_left) if match_l[u] != -1)
    return {"S": S, "N_S": NS, "deficiency": len(S) - len(NS),
            "matching_size": size}


def hungarian(weights, maximize=True):
    """Assignment on a rectangular matrix; None entries are forbidden.

    Assigns every vertex of the smaller side. Returns assignment,
    total, and dual potentials (u, v) with u[i] + v[j] >= w[i][j] on
    every allowed entry (for maximize; reversed for minimize) and
    equality on assigned pairs — the optimality certificate.
    Returns None when forbidden entries make assignment impossible.
    """
    n = len(weights)
    m = len(weights[0]) if n else 0
    if n == 0 or m == 0:
        return {"assignment": [], "total": 0, "u": [0] * n, "v": [0] * m}
    size = max(n, m)
    total_abs = sum(abs(w) for row in weights for w in row if w is not None)
    big = total_abs + 10 ** 6
    # cost matrix, 1-indexed, square; dummy entries weight 0
    a = [[0] * (size + 1) for _ in range(size + 1)]
    for i in range(size):
        for j in range(size):
            if i < n and j < m:
                w = weights[i][j]
                if w is None:
                    w = -big if maximize else big
            else:
                w = 0
            a[i + 1][j + 1] = -w if maximize else w
    u = [0] * (size + 1)
    v = [0] * (size + 1)
    p = [0] * (size + 1)      # p[j] = row matched to column j
    way = [0] * (size + 1)
    for i in range(1, size + 1):
        p[0] = i
        j0 = 0
        minv = [float("inf")] * (size + 1)
        used = [False] * (size + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = float("inf")
            j1 = -1
            ai0 = a[i0]
            ui0 = u[i0]
            for j in range(1, size + 1):
                if used[j]:
                    continue
                cur = ai0[j] - ui0 - v[j]
                if cur < minv[j]:
                    minv[j] = cur
                    way[j] = j0
                if minv[j] < delta:
                    delta = minv[j]
                    j1 = j
            for j in range(size + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while j0:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
    assignment = []
    total = 0
    for j in range(1, size + 1):
        i = p[j]
        if 1 <= i <= n and j <= m:
            w = weights[i - 1][j - 1]
            if w is None:
                return None
            assignment.append((i - 1, j - 1))
            total += w
    if len(assignment) != min(n, m):
        return None
    if maximize:
        du = [-u[i + 1] for i in range(n)]
        dv = [-v[j + 1] for j in range(m)]
    else:
        du = [u[i + 1] for i in range(n)]
        dv = [v[j + 1] for j in range(m)]
    return {"assignment": sorted(assignment), "total": total,
            "u": du, "v": dv}


# ------------------------------------------------------------------- general
def blossom_max(n, edges):
    """Maximum cardinality matching in a general graph (Edmonds)."""
    g = [[] for _ in range(n)]
    for a, b in edges:
        if a != b:
            g[a].append(b)
            g[b].append(a)
    match = [-1] * n
    p = [-1] * n
    base = list(range(n))

    def lca(a, b):
        used = [False] * n
        while True:
            a = base[a]
            used[a] = True
            if match[a] == -1:
                break
            a = p[match[a]]
        while True:
            b = base[b]
            if used[b]:
                return b
            if match[b] == -1:
                break
            b = p[match[b]]
        return -1

    def mark_path(v, b, child, blossom):
        while base[v] != b:
            blossom[base[v]] = True
            blossom[base[match[v]]] = True
            p[v] = child
            child = match[v]
            v = p[match[v]]

    def augment_path(finish):
        cur = finish
        while cur != -1:
            prev = p[cur]
            nxt = match[prev] if prev != -1 else -1
            match[cur] = prev
            if prev != -1:
                match[prev] = cur
            cur = nxt

    def find_path(root):
        nonlocal p, base
        used = [False] * n
        p = [-1] * n
        base = list(range(n))
        q = deque([root])
        used[root] = True
        while q:
            v = q.popleft()
            for to in g[v]:
                if base[v] == base[to] or match[v] == to:
                    continue
                if to == root or (match[to] != -1 and p[match[to]] != -1):
                    cur = lca(v, to)
                    blossom = [False] * n
                    mark_path(v, cur, to, blossom)
                    mark_path(to, cur, v, blossom)
                    for i in range(n):
                        if blossom[base[i]]:
                            base[i] = cur
                            if not used[i]:
                                used[i] = True
                                q.append(i)
                elif p[to] == -1:
                    p[to] = v
                    if match[to] == -1:
                        augment_path(to)
                        return True
                    nxt = match[to]
                    used[nxt] = True
                    q.append(nxt)
        return False

    for v in range(n):
        if match[v] == -1:
            find_path(v)
    matching = [(i, match[i]) for i in range(n) if match[i] > i]
    return {"matching": matching, "size": len(matching), "match": match}


def _without_vertex(n, edges, drop):
    keep = [v for v in range(n) if v != drop]
    idx = {v: i for i, v in enumerate(keep)}
    return len(keep), [(idx[a], idx[b]) for a, b in edges
                        if a != drop and b != drop]


def tutte_witness(n, edges):
    """Tutte-Berge certificate: a set A with o(G - A) - |A| equal to
    n - 2|maximum matching|. A is the Gallai-Edmonds barrier:
    neighbours of D (vertices some maximum matching leaves exposed)
    outside D itself. D is found exactly: v in D iff deleting v does
    not shrink the maximum matching."""
    k = blossom_max(n, edges)["size"]
    D = []
    for v in range(n):
        n2, e2 = _without_vertex(n, edges, v)
        if blossom_max(n2, e2)["size"] == k:
            D.append(v)
    dset = set(D)
    A = sorted({b for a, b in edges if a in dset and b not in dset} |
               {a for a, b in edges if b in dset and a not in dset})
    removed = set(A)
    adj = {v: [] for v in range(n) if v not in removed}
    for a, b in edges:
        if a in adj and b in adj:
            adj[a].append(b)
            adj[b].append(a)
    seen = set()
    odd = 0
    for s in adj:
        if s in seen:
            continue
        comp = []
        stack = [s]
        seen.add(s)
        while stack:
            x = stack.pop()
            comp.append(x)
            for y in adj[x]:
                if y not in seen:
                    seen.add(y)
                    stack.append(y)
        if len(comp) % 2 == 1:
            odd += 1
    return {"D": D, "A": A, "odd_components": odd,
            "deficiency": odd - len(A), "matching_size": k}


# -------------------------------------------------------------------- stable
def stable_matching(prefs_proposers, prefs_receivers):
    """Gale-Shapley; returns the proposer-optimal stable matching."""
    n = len(prefs_proposers)
    rank = [[0] * n for _ in range(n)]
    for r, prefs in enumerate(prefs_receivers):
        for pos, p_ in enumerate(prefs):
            rank[r][p_] = pos
    next_choice = [0] * n
    partner_r = [-1] * n
    free = deque(range(n))
    while free:
        p_ = free.popleft()
        r = prefs_proposers[p_][next_choice[p_]]
        next_choice[p_] += 1
        if partner_r[r] == -1:
            partner_r[r] = p_
        elif rank[r][p_] < rank[r][partner_r[r]]:
            free.append(partner_r[r])
            partner_r[r] = p_
        else:
            free.append(p_)
    pairs = sorted((partner_r[r], r) for r in range(n))
    return {"matching": pairs}


# ------------------------------------------------------------------ counting
def count_perfect_bipartite(n_left, n_right, edges):
    if n_left != n_right:
        return 0
    n = n_left
    adj_mask = [0] * n
    for a, b in edges:
        adj_mask[a] |= 1 << b
    dp = [0] * (1 << n)
    dp[0] = 1
    for mask in range(1 << n):
        i = bin(mask).count("1")
        if i >= n or dp[mask] == 0:
            continue
        avail = adj_mask[i] & ~mask
        while avail:
            bit = avail & -avail
            dp[mask | bit] += dp[mask]
            avail ^= bit
    return dp[(1 << n) - 1]


def _adj_masks(n, edges):
    adj = [0] * n
    for a, b in edges:
        if a != b:
            adj[a] |= 1 << b
            adj[b] |= 1 << a
    return adj


def count_perfect_general(n, edges):
    if n % 2 == 1:
        return 0
    adj = _adj_masks(n, edges)
    from functools import lru_cache

    @lru_cache(maxsize=None)
    def f(mask):
        if mask == 0:
            return 1
        v = (mask & -mask).bit_length() - 1
        rest = mask & ~(1 << v)
        total = 0
        partners = adj[v] & rest
        while partners:
            bit = partners & -partners
            total += f(rest & ~bit)
            partners ^= bit
        return total

    return f((1 << n) - 1)


def matching_polynomial(n, edges):
    """Coefficients c[k] = number of matchings of size k (n <= 22)."""
    if n > 22:
        raise ValueError("subset DP door is declared for n <= 22")
    adj = _adj_masks(n, edges)
    from functools import lru_cache

    @lru_cache(maxsize=None)
    def f(mask):
        if mask == 0:
            return (1,)
        v = (mask & -mask).bit_length() - 1
        rest = mask & ~(1 << v)
        coeffs = list(f(rest))
        partners = adj[v] & rest
        while partners:
            bit = partners & -partners
            sub = f(rest & ~bit)
            if len(coeffs) < len(sub) + 1:
                coeffs += [0] * (len(sub) + 1 - len(coeffs))
            for k, c in enumerate(sub):
                coeffs[k + 1] += c
            partners ^= bit
        return tuple(coeffs)

    return list(f((1 << n) - 1))


def count_all_matchings(n, edges):
    return sum(matching_polynomial(n, edges))


def enumerate_matchings(n, edges, limit=1000, perfect=False, maximum=False):
    """Limit-aware enumeration; 'truncated' says the limit cut it."""
    target = None
    if perfect:
        target = n // 2
    elif maximum:
        target = blossom_max(n, edges)["size"]
    adj = [[] for _ in range(n)]
    for a, b in edges:
        if a != b:
            adj[a].append(b)
            adj[b].append(a)
    out = []
    used = [False] * n
    current = []

    def rec(v):
        if len(out) > limit:
            return
        if target is not None and len(current) == target:
            out.append(list(current))
            return
        while v < n and used[v]:
            v += 1
        if v == n:
            if target is None:
                out.append(list(current))
            return
        if target is not None:
            free_left = sum(1 for x in range(v, n) if not used[x])
            if len(current) + free_left // 2 < target:
                return
        # leave v unmatched
        used[v] = True
        rec(v + 1)
        used[v] = False
        # pair v with a free neighbour
        for to in adj[v]:
            if to > v and not used[to]:
                used[v] = used[to] = True
                current.append((v, to))
                rec(v + 1)
                current.pop()
                used[v] = used[to] = False

    rec(0)
    truncated = len(out) > limit
    return {"matchings": out[:limit], "truncated": truncated}


# ----------------------------------------------------------------- structure
def allowed_essential(n, edges):
    """Edges in some maximum matching (allowed) and in every maximum
    matching (essential), by exact re-solving."""
    edge_list = [(a, b) for a, b in edges if a != b]
    k = blossom_max(n, edge_list)["size"]
    allowed, essential = [], []
    for e in edge_list:
        a, b = e
        keep = [v for v in range(n) if v not in (a, b)]
        idx = {v: i for i, v in enumerate(keep)}
        rest = [(idx[x], idx[y]) for x, y in edge_list
                if x not in (a, b) and y not in (a, b)]
        if 1 + blossom_max(len(keep), rest)["size"] == k:
            allowed.append(e)
            without = [x for x in edge_list if x != e]
            if blossom_max(n, without)["size"] < k:
                essential.append(e)
    return {"allowed": allowed, "essential": essential, "size": k}


def extend_matching(n, edges, forced=(), forbidden=()):
    """Largest matching containing every forced edge and no forbidden
    edge; None when the forced edges are not a matching inside edges."""
    edge_set = {tuple(sorted(e)) for e in edges if e[0] != e[1]}
    forced = [tuple(sorted(e)) for e in forced]
    used = set()
    for a, b in forced:
        if (a, b) not in edge_set or a in used or b in used:
            return None
        used.add(a)
        used.add(b)
    banned = {tuple(sorted(e)) for e in forbidden}
    keep = [v for v in range(n) if v not in used]
    idx = {v: i for i, v in enumerate(keep)}
    rest = [(idx[a], idx[b]) for a, b in edge_set
            if a not in used and b not in used
            and (a, b) not in banned]
    sub = blossom_max(len(keep), rest)["matching"]
    matching = forced + [tuple(sorted((keep[a], keep[b]))) for a, b in sub]
    return {"matching": sorted(matching), "size": len(matching)}


def bipartite_edge_coloring(n_left, n_right, edges):
    """Koenig: Delta colours suffice. Returns a colour per input edge
    (parallel input edges coloured occurrence by occurrence)."""
    if not edges:
        return {"colors": [], "delta": 0}
    deg_l = [0] * n_left
    deg_r = [0] * n_right
    for a, b in edges:
        deg_l[a] += 1
        deg_r[b] += 1
    delta = max(max(deg_l), max(deg_r))
    N = max(n_left, n_right)
    # multiplicity matrix of the Delta-regular supergraph (dummy edges
    # added between deficient vertices; parallels allowed)
    mult = [[0] * N for _ in range(N)]
    real = [[[] for _ in range(N)] for _ in range(N)]
    for i, (a, b) in enumerate(edges):
        mult[a][b] += 1
        real[a][b].append(i)
    dl = [delta - (deg_l[i] if i < n_left else 0) for i in range(N)]
    dr = [delta - (deg_r[j] if j < n_right else 0) for j in range(N)]
    i = j = 0
    while i < N and j < N:
        if dl[i] == 0:
            i += 1
        elif dr[j] == 0:
            j += 1
        else:
            take = min(dl[i], dr[j])
            mult[i][j] += take
            dl[i] -= take
            dr[j] -= take
    colors = [None] * len(edges)
    for color in range(delta):
        present = [(a, b) for a in range(N) for b in range(N)
                   if mult[a][b] > 0]
        match_l, _ = hopcroft_karp(N, N, present)
        for a in range(N):
            b = match_l[a]
            assert b != -1, "regular bipartite graph lost its perfect matching"
            mult[a][b] -= 1
            if real[a][b]:
                colors[real[a][b].pop()] = color
    return {"colors": colors, "delta": delta}


def factor_critical(n, edges):
    """Every vertex can be the exposed one (n odd)."""
    if n % 2 == 0:
        return False
    for v in range(n):
        n2, e2 = _without_vertex(n, edges, v)
        if blossom_max(n2, e2)["size"] != (n - 1) // 2:
            return False
    return True


def matching_covered(n, edges):
    """A perfect matching exists and every edge lies in one."""
    if n % 2 == 1 or blossom_max(n, edges)["size"] != n // 2:
        return False
    res = allowed_essential(n, edges)
    return len(res["allowed"]) == len([e for e in edges if e[0] != e[1]])


# ------------------------------------------------------- weighted / approx
def weighted_general_dp(n, weighted_edges):
    """Maximum weight matching in a general graph, exact subset DP
    (declared scope n <= 22). Weights may be negative; empty matching
    is always available."""
    if n > 22:
        raise ValueError("subset DP door is declared for n <= 22")
    w = {}
    for a, b, weight in weighted_edges:
        if a != b:
            key = (min(a, b), max(a, b))
            w[key] = max(weight, w.get(key, weight))
    adj = [[] for _ in range(n)]
    for (a, b), weight in w.items():
        adj[a].append((b, weight))
        adj[b].append((a, weight))
    from functools import lru_cache

    @lru_cache(maxsize=None)
    def f(mask):
        if mask == 0:
            return 0
        v = (mask & -mask).bit_length() - 1
        rest = mask & ~(1 << v)
        best = f(rest)
        for to, weight in adj[v]:
            if rest >> to & 1:
                cand = weight + f(rest & ~(1 << to))
                if cand > best:
                    best = cand
        return best

    total = f((1 << n) - 1)
    matching = []
    mask = (1 << n) - 1
    while mask:
        v = (mask & -mask).bit_length() - 1
        rest = mask & ~(1 << v)
        if f(mask) == f(rest):
            mask = rest
            continue
        for to, weight in adj[v]:
            if rest >> to & 1 and f(mask) == weight + f(rest & ~(1 << to)):
                matching.append((min(v, to), max(v, to)))
                mask = rest & ~(1 << to)
                break
    return {"matching": sorted(matching), "total": total}


def greedy_matching(n, edges, order=None):
    """Maximal matching by scanning edges in the given order; the
    classic 1/2 approximation to maximum cardinality."""
    used = [False] * n
    matching = []
    for idx in (order if order is not None else range(len(edges))):
        a, b = edges[idx]
        if a != b and not used[a] and not used[b]:
            used[a] = used[b] = True
            matching.append((a, b))
    return {"matching": matching, "size": len(matching)}


def online_bipartite(n_left, arrivals, priorities=None):
    """Online bipartite matching. arrivals: list of neighbour lists,
    one per arriving right vertex, in arrival order. With priorities
    (one number per left vertex) this is Ranking: match each arrival
    to its available neighbour of smallest priority. Without, greedy
    first-available."""
    taken = [False] * n_left
    matching = []
    for r, neighbours in enumerate(arrivals):
        free = [u for u in neighbours if not taken[u]]
        if not free:
            continue
        if priorities is not None:
            u = min(free, key=lambda x: priorities[x])
        else:
            u = free[0]
        taken[u] = True
        matching.append((u, r))
    return {"matching": matching, "size": len(matching)}


# --------------------------------------------------------------------- grid
def _bareiss_det(matrix):
    n = len(matrix)
    if n == 0:
        return 1
    M = [row[:] for row in matrix]
    sign = 1
    prev = 1
    for k in range(n - 1):
        if M[k][k] == 0:
            swap = next((i for i in range(k + 1, n) if M[i][k] != 0), None)
            if swap is None:
                return 0
            M[k], M[swap] = M[swap], M[k]
            sign = -sign
        for i in range(k + 1, n):
            for j in range(k + 1, n):
                M[i][j] = (M[i][j] * M[k][k] - M[i][k] * M[k][j]) // prev
        prev = M[k][k]
        for i in range(k + 1, n):
            M[i][k] = 0
    return sign * M[n - 1][n - 1]


def grid_domino_count(rows, cols):
    """Exact number of domino tilings of a rows x cols grid by
    Kasteleyn's Pfaffian: count = |det(K)| for the signed bipartite
    adjacency K (horizontal +1, vertical (-1)^column)."""
    if (rows * cols) % 2 == 1:
        return 0
    black = {}
    white = {}
    for r in range(rows):
        for c in range(cols):
            if (r + c) % 2 == 0:
                black[(r, c)] = len(black)
            else:
                white[(r, c)] = len(white)
    K = [[0] * len(white) for _ in range(len(black))]
    for (r, c), i in black.items():
        for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            nb = (r + dr, c + dc)
            if nb in white:
                if dr == 0:
                    sign = 1
                else:
                    sign = 1 if c % 2 == 0 else -1
                K[i][white[nb]] = sign
    return abs(_bareiss_det(K))


# --------------------------------------------------------------- certificates
def check_matching(n, edges, matching):
    edge_set = {tuple(sorted(e)) for e in edges if e[0] != e[1]}
    used = set()
    for a, b in matching:
        if tuple(sorted((a, b))) not in edge_set:
            return False
        if a in used or b in used or not (0 <= a < n and 0 <= b < n):
            return False
        used.add(a)
        used.add(b)
    return True


def check_cover(n_left, n_right, edges, cover_left, cover_right,
                matching_size):
    cl, cr = set(cover_left), set(cover_right)
    if len(cl) + len(cr) != matching_size:
        return False
    return all(a in cl or b in cr for a, b in edges)


def check_duals(weights, assignment, u, v, maximize=True):
    assigned = set(assignment)
    for i, row in enumerate(weights):
        for j, w in enumerate(row):
            if w is None:
                continue
            if maximize and u[i] + v[j] < w:
                return False
            if not maximize and u[i] + v[j] > w:
                return False
            if (i, j) in assigned and u[i] + v[j] != w:
                return False
    return True


def check_tutte(n, edges, A, matching_size):
    removed = set(A)
    adj = {v: [] for v in range(n) if v not in removed}
    for a, b in edges:
        if a in adj and b in adj:
            adj[a].append(b)
            adj[b].append(a)
    seen = set()
    odd = 0
    for s in adj:
        if s in seen:
            continue
        comp = 0
        stack = [s]
        seen.add(s)
        while stack:
            x = stack.pop()
            comp += 1
            for y in adj[x]:
                if y not in seen:
                    seen.add(y)
                    stack.append(y)
        odd += comp % 2
    return odd - len(A) == n - 2 * matching_size


def check_stable(prefs_proposers, prefs_receivers, matching):
    n = len(prefs_proposers)
    partner_p = {}
    partner_r = {}
    for p_, r in matching:
        partner_p[p_] = r
        partner_r[r] = p_
    if len(partner_p) != n or len(partner_r) != n:
        return False
    rank_p = [{r: i for i, r in enumerate(prefs)}
              for prefs in prefs_proposers]
    rank_r = [{p_: i for i, p_ in enumerate(prefs)}
              for prefs in prefs_receivers]
    for p_ in range(n):
        for r in range(n):
            if rank_p[p_][r] < rank_p[p_][partner_p[p_]] and \
                    rank_r[r][p_] < rank_r[r][partner_r[r]]:
                return False
    return True


# --------------------------------------------------------------------- route
def solve(kind, **kw):
    """One entry point; kind names the door."""
    doors = {
        "bipartite": lambda: bipartite_max(kw["n_left"], kw["n_right"],
                                           kw["edges"]),
        "hall": lambda: hall_witness(kw["n_left"], kw["n_right"],
                                     kw["edges"]),
        "assignment": lambda: hungarian(kw["weights"],
                                        kw.get("maximize", True)),
        "general": lambda: blossom_max(kw["n"], kw["edges"]),
        "tutte": lambda: tutte_witness(kw["n"], kw["edges"]),
        "stable": lambda: stable_matching(kw["prefs_proposers"],
                                          kw["prefs_receivers"]),
        "count_bipartite": lambda: count_perfect_bipartite(
            kw["n_left"], kw["n_right"], kw["edges"]),
        "count_general": lambda: count_perfect_general(kw["n"], kw["edges"]),
        "weighted_general": lambda: weighted_general_dp(
            kw["n"], kw["weighted_edges"]),
        "greedy": lambda: greedy_matching(kw["n"], kw["edges"],
                                          kw.get("order")),
        "grid": lambda: grid_domino_count(kw["rows"], kw["cols"]),
    }
    if kind not in doors:
        raise ValueError(f"unknown door: {kind}")
    return doors[kind]()


if __name__ == "__main__":
    demo = bipartite_max(3, 3, [(0, 0), (0, 1), (1, 1), (2, 2)])
    print("bipartite:", demo["matching"], "cover:",
          demo["cover_left"], demo["cover_right"])
    print("general triangle+tail:",
          blossom_max(5, [(0, 1), (1, 2), (2, 0), (2, 3), (3, 4)]))
    print("assignment:", hungarian([[9, 2, 7], [6, 4, 3], [5, 8, 1]]))
    print("grid 4x4 domino tilings:", grid_domino_count(4, 4))
