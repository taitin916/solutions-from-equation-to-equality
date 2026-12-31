#!/usr/bin/env python3
"""One working tool for the travelling-salesman family.

Input: a square distance matrix (symmetric or asymmetric, metric or not).
Output: a tour, its length, a guaranteed lower bound, the certified
deficiency delta_cert = (length - lower_bound) / lower_bound >= true
deficiency (length - OPT) / OPT, the door used, an operation count, and
the closure-map coordinates of the instance.

Doors, opened in order of certificate, not habit:
  1. certificate door -- multi-start nearest neighbour + 2-opt + Or-opt
     + iterated double-bridge kicks (symmetric) or relocate/swap local
     search (asymmetric), certified by a Held-Karp 1-tree lower bound
     with subgradient node potentials (symmetric) or an assignment
     (Hungarian) lower bound (asymmetric). If delta_cert <= delta_max
     the instance is closed and no exact door opens.
  2. exact door -- Held-Karp dynamic programming when its predicted
     state count n * 2^(n-1) fits the operation budget.
  3. branch-and-bound door (symmetric) -- path extension with an MST
     spanning bound, node budget declared; proves optimality or returns
     the incumbent with the best lower bound seen, marked censored if
     delta_cert still exceeds delta_max.

Standard library only. Deterministic for a fixed seed.
"""
import math
import random

INF = float("inf")


def tour_length(dist, tour):
    return sum(dist[tour[i]][tour[(i + 1) % len(tour)]] for i in range(len(tour)))


def is_symmetric(dist, tol=1e-9):
    n = len(dist)
    scale = max(1.0, max(max(row) for row in dist))
    return all(abs(dist[i][j] - dist[j][i]) <= tol * scale
               for i in range(n) for j in range(i + 1, n))


def metric_violations(dist):
    """Fraction of triples (i,j,k) with d[i][j] > d[i][k] + d[k][j] + eps."""
    n = len(dist)
    bad = total = 0
    worst = 0.0
    for i in range(n):
        di = dist[i]
        for j in range(n):
            if i == j:
                continue
            dij = di[j]
            for k in range(n):
                if k == i or k == j:
                    continue
                total += 1
                excess = dij - di[k] - dist[k][j]
                if excess > 1e-9:
                    bad += 1
                    if dij > 0:
                        worst = max(worst, excess / dij)
    return (bad / total if total else 0.0), worst


# ---------------------------------------------------------------- heuristic
def nearest_neighbour(dist, start):
    n = len(dist)
    seen = [False] * n
    tour = [start]
    seen[start] = True
    for _ in range(n - 1):
        cur = tour[-1]
        nxt = min((dist[cur][j], j) for j in range(n) if not seen[j])[1]
        tour.append(nxt)
        seen[nxt] = True
    return tour


def two_opt(dist, tour):
    """First-improvement 2-opt, symmetric costs. Returns (tour, moves)."""
    n = len(tour)
    moves = 0
    improved = True
    while improved:
        improved = False
        for i in range(n - 1):
            a, b = tour[i], tour[i + 1]
            dab = dist[a][b]
            for j in range(i + 2, n):
                if i == 0 and j == n - 1:
                    continue
                c, d = tour[j], tour[(j + 1) % n]
                if dist[a][c] + dist[b][d] < dab + dist[c][d] - 1e-12:
                    tour[i + 1:j + 1] = reversed(tour[i + 1:j + 1])
                    moves += 1
                    improved = True
                    break
            if improved:
                break
    return tour, moves


def or_opt(dist, tour):
    """Relocate segments of length 1..3; O(1) delta per candidate.
    Valid for directed costs too (segment direction is preserved)."""
    n = len(tour)
    moves = 0
    improved = True
    while improved:
        improved = False
        base = tour_length(dist, tour)
        for seg in (1, 2, 3):
            if seg >= n:
                continue
            for i in range(n):
                segment = [tour[(i + t) % n] for t in range(seg)]
                rest = [tour[(i + seg + t) % n] for t in range(n - seg)]
                prev, nxt = rest[-1], rest[0]
                removal = (dist[prev][segment[0]] + dist[segment[-1]][nxt]
                           - dist[prev][nxt])
                for pos in range(1, len(rest)):
                    a, b = rest[pos - 1], rest[pos]
                    delta = (dist[a][segment[0]] + dist[segment[-1]][b]
                             - dist[a][b] - removal)
                    if delta < -1e-12:
                        tour = rest[:pos] + segment + rest[pos:]
                        moves += 1
                        improved = True
                        break
                if improved:
                    break
            if improved:
                break
    return tour, moves


def heuristic_symmetric(dist, rng, kicks):
    n = len(dist)
    starts = list(range(n)) if n <= 60 else rng.sample(range(n), 60)
    best, best_len = None, INF
    ops = 0
    for s in starts:
        t = nearest_neighbour(dist, s)
        t, m = two_opt(dist, t)
        ops += n * n + m
        length = tour_length(dist, t)
        if length < best_len:
            best, best_len = t, length
    best, m = or_opt(dist, best)
    best, m2 = two_opt(dist, best)
    ops += m + m2
    best_len = tour_length(dist, best)
    # iterated local search: double-bridge kick, keep if not worse by much
    current, current_len = list(best), best_len
    for _ in range(kicks):
        if n < 8:
            break
        cuts = sorted(rng.sample(range(1, n), 3))
        a, b, c = cuts
        cand = current[:a] + current[c:] + current[b:c] + current[a:b]
        cand, m = two_opt(dist, cand)
        ops += n * n + m
        length = tour_length(dist, cand)
        if length < best_len - 1e-12:
            best, best_len = cand, length
            current, current_len = cand, length
        elif length <= current_len * 1.005:
            current, current_len = cand, length
    return best, best_len, ops


def heuristic_asymmetric(dist, rng, kicks):
    n = len(dist)

    def local(tour):
        moves = 0
        improved = True
        while improved:
            tour, m = or_opt(dist, tour)
            moves += m
            improved = False
            base = tour_length(dist, tour)
            for i in range(n):
                for j in range(i + 1, n):
                    cand = list(tour)
                    cand[i], cand[j] = cand[j], cand[i]
                    if tour_length(dist, cand) < base - 1e-12:
                        tour = cand
                        moves += 1
                        improved = True
                        break
                if improved:
                    break
        return tour, moves

    starts = list(range(n)) if n <= 16 else rng.sample(range(n), 16)
    best, best_len, ops = None, INF, 0
    _, succ = assignment_solution(dist)
    t, m = local(patch_assignment(dist, succ))
    ops += n ** 3 + m
    best, best_len = t, tour_length(dist, t)
    for s0 in starts:
        t, m = local(nearest_neighbour(dist, s0))
        ops += n * n + m
        length = tour_length(dist, t)
        if length < best_len:
            best, best_len = t, length
    current, current_len = list(best), best_len
    for _ in range(kicks):
        if n < 6:
            break
        cand = list(current)
        for _ in range(max(2, n // 8)):
            i, j = rng.sample(range(n), 2)
            cand[i], cand[j] = cand[j], cand[i]
        cand, m = local(cand)
        ops += n * n + m
        length = tour_length(dist, cand)
        if length < best_len - 1e-12:
            best, best_len = cand, length
            current, current_len = cand, length
        elif length <= current_len * 1.005:
            current, current_len = cand, length
    return best, best_len, ops


# ------------------------------------------------------------------- bounds
def _prim(dist, nodes, pi):
    """MST over `nodes` with modified costs d[i][j] + pi[i] + pi[j]."""
    in_tree = {nodes[0]}
    best = {}
    parent = {}
    for v in nodes[1:]:
        best[v] = dist[nodes[0]][v] + pi[nodes[0]] + pi[v]
        parent[v] = nodes[0]
    edges = []
    total = 0.0
    while len(in_tree) < len(nodes):
        v = min((best[x], x) for x in nodes if x not in in_tree)[1]
        in_tree.add(v)
        edges.append((parent[v], v))
        total += best[v]
        for x in nodes:
            if x not in in_tree:
                w = dist[v][x] + pi[v] + pi[x]
                if w < best[x]:
                    best[x] = w
                    parent[x] = v
    return total, edges


def one_tree_bound(dist, upper, iterations=300):
    """Held-Karp 1-tree lower bound with subgradient node potentials."""
    n = len(dist)
    pi = [0.0] * n
    best_lb = -INF
    lam = 2.0
    stall = 0
    for _ in range(iterations):
        tree_cost, edges = _prim(dist, list(range(1, n)), pi)
        # two cheapest modified edges incident to node 0
        incident = sorted((dist[0][j] + pi[0] + pi[j], j) for j in range(1, n))
        chosen = incident[:2]
        total = tree_cost + sum(c for c, _ in chosen)
        lb = total - 2.0 * sum(pi)
        degree = [0] * n
        for a, b in edges:
            degree[a] += 1
            degree[b] += 1
        degree[0] += 2
        for _, j in chosen:
            degree[j] += 1
        if lb > best_lb + 1e-12:
            best_lb = lb
            stall = 0
        else:
            stall += 1
        grad = [degree[i] - 2 for i in range(n)]
        norm = sum(g * g for g in grad)
        if norm == 0:
            break  # the 1-tree is a tour: bound is exact
        if stall and stall % 30 == 0:
            lam *= 0.5
        step = lam * max(upper - lb, 0.0) / norm
        pi = [pi[i] + step * grad[i] for i in range(n)]
    return best_lb


def assignment_bound(dist):
    """Hungarian algorithm (O(n^3)); diagonal forbidden. Returns LB."""
    return assignment_solution(dist)[0]


def assignment_solution(dist):
    """Hungarian algorithm; returns (lower_bound, successor list)."""
    n = len(dist)
    a = [[dist[i][j] if i != j else 1e18 for j in range(n)] for i in range(n)]
    u = [0.0] * (n + 1)
    v = [0.0] * (n + 1)
    p = [0] * (n + 1)   # p[j] = row matched to column j (1-indexed)
    way = [0] * (n + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [INF] * (n + 1)
        used = [False] * (n + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta, j1 = INF, -1
            for j in range(1, n + 1):
                if used[j]:
                    continue
                cur = a[i0 - 1][j - 1] - u[i0] - v[j]
                if cur < minv[j]:
                    minv[j] = cur
                    way[j] = j0
                if minv[j] < delta:
                    delta, j1 = minv[j], j
            for j in range(n + 1):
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
    succ = [0] * n
    for j in range(1, n + 1):
        if p[j]:
            succ[p[j] - 1] = j - 1
    return -v[0], succ


def patch_assignment(dist, succ):
    """Merge assignment subtours at cheapest patch cost until one tour."""
    n = len(dist)
    succ = list(succ)
    while True:
        cycles = []
        seen = [False] * n
        for start in range(n):
            if seen[start]:
                continue
            cyc, node = [], start
            while not seen[node]:
                seen[node] = True
                cyc.append(node)
                node = succ[node]
            cycles.append(cyc)
        if len(cycles) == 1:
            tour, node = [], 0
            for _ in range(n):
                tour.append(node)
                node = succ[node]
            return tour
        best = None
        for ci in range(len(cycles)):
            for cj in range(len(cycles)):
                if ci == cj:
                    continue
                for a in cycles[ci]:
                    for b in cycles[cj]:
                        delta = (dist[a][succ[b]] + dist[b][succ[a]]
                                 - dist[a][succ[a]] - dist[b][succ[b]])
                        if best is None or delta < best[0]:
                            best = (delta, a, b)
        _, a, b = best
        succ[a], succ[b] = succ[b], succ[a]


# -------------------------------------------------------------------- exact
def held_karp(dist):
    """Exact DP. Returns (tour, length, states). Start fixed at node 0."""
    n = len(dist)
    m = n - 1
    size = 1 << m
    dp = [INF] * (size * m)
    parent = [-1] * (size * m)
    for j in range(m):
        dp[(1 << j) * m + j] = dist[0][j + 1]
    for mask in range(size):
        base = mask * m
        for last in range(m):
            cur = dp[base + last]
            if cur == INF or not (mask >> last) & 1:
                continue
            row = dist[last + 1]
            rest = (~mask) & (size - 1)
            nxt = 0
            while rest:
                if rest & 1:
                    idx = (mask | (1 << nxt)) * m + nxt
                    val = cur + row[nxt + 1]
                    if val < dp[idx]:
                        dp[idx] = val
                        parent[idx] = last
                rest >>= 1
                nxt += 1
    full = size - 1
    last = min(range(m), key=lambda j: dp[full * m + j] + dist[j + 1][0])
    length = dp[full * m + last] + dist[last + 1][0]
    tour = []
    mask = full
    while last != -1:
        tour.append(last + 1)
        prev = parent[mask * m + last]
        mask &= ~(1 << last)
        last = prev
    tour.append(0)
    tour.reverse()
    return tour, length, size * m


def branch_and_bound(dist, incumbent, incumbent_len, node_budget):
    """Symmetric path B&B, MST spanning bound. Returns
    (tour, length, proven, nodes, best_global_lb)."""
    n = len(dist)
    best = [list(incumbent), incumbent_len]
    nodes = [0]
    global_lb = [INF]
    order = [sorted(range(n), key=lambda j: dist[i][j]) for i in range(n)]

    def mst_cost(nodeset):
        if len(nodeset) <= 1:
            return 0.0
        nodeset = list(dict.fromkeys(nodeset))
        in_tree = {nodeset[0]}
        best_e = {v: dist[nodeset[0]][v] for v in nodeset[1:]}
        total = 0.0
        while len(in_tree) < len(nodeset):
            v = min((best_e[x], x) for x in nodeset if x not in in_tree)[1]
            in_tree.add(v)
            total += best_e[v]
            for x in nodeset:
                if x not in in_tree and dist[v][x] < best_e[x]:
                    best_e[x] = dist[v][x]
        return total

    def dfs(path, visited_mask, cost):
        if nodes[0] >= node_budget:
            return False
        nodes[0] += 1
        if len(path) == n:
            total = cost + dist[path[-1]][0]
            if total < best[1]:
                best[0], best[1] = list(path), total
            return True
        remaining = [j for j in range(1, n) if not (visited_mask >> j) & 1]
        bound = cost + mst_cost(remaining + [path[-1], 0])
        if bound >= best[1] - 1e-12:
            global_lb[0] = min(global_lb[0], bound)
            return True
        complete = True
        for nxt in order[path[-1]]:
            if nxt == 0 or (visited_mask >> nxt) & 1:
                continue
            if not dfs(path + [nxt], visited_mask | (1 << nxt),
                       cost + dist[path[-1]][nxt]):
                complete = False
                global_lb[0] = min(global_lb[0], bound)
                break
        return complete

    proven = dfs([0], 1, 0.0)
    lb = best[1] if proven else min(global_lb[0], best[1])
    return best[0], best[1], proven, nodes[0], lb


# ------------------------------------------------------------------- router
def solve(dist, delta_max=0.02, op_budget=5_000_000, bb_node_budget=5_000,
          seed=0):
    n = len(dist)
    if n == 0:
        raise ValueError("empty matrix")
    if any(len(row) != n for row in dist):
        raise ValueError("matrix must be square")
    if n == 1:
        return {"tour": [0], "length": 0.0, "lower_bound": 0.0,
                "delta_cert": 0.0, "door": "trivial", "exact": True,
                "censored": False, "ops": 0,
                "coordinates": {"n": 1, "symmetric": True,
                                "metric_violation_fraction": 0.0}}
    rng = random.Random(seed)
    symmetric = is_symmetric(dist)
    viol_frac, viol_worst = metric_violations(dist)
    kicks = max(0, min(100, 2000 // max(n, 1)))
    if symmetric:
        tour, length, ops = heuristic_symmetric(dist, rng, kicks)
        lb = one_tree_bound(dist, length)
        ops += 300 * n * n
    else:
        tour, length, ops = heuristic_asymmetric(dist, rng, kicks)
        lb = assignment_bound(dist)
        ops += n ** 3
    lb = min(lb, length)
    delta_cert = (length - lb) / lb if lb > 0 else 0.0
    door = "certificate"
    exact = delta_cert <= 1e-12
    heuristic_tour, heuristic_len, heuristic_lb = list(tour), length, lb

    if delta_cert > delta_max:
        predicted_states = n * (1 << (n - 1))
        if predicted_states <= op_budget:
            tour, length, states = held_karp(dist)
            ops += states
            lb = length
            delta_cert = 0.0
            door = "held-karp"
            exact = True
        elif symmetric:
            tour, length, proven, nodes, bb_lb = branch_and_bound(
                dist, tour, length, bb_node_budget)
            ops += nodes * n * n
            lb = max(lb, min(bb_lb, length))
            delta_cert = (length - lb) / lb if lb > 0 else 0.0
            door = "branch-and-bound" if proven else "branch-and-bound-censored"
            exact = proven
    if door == "certificate" and delta_cert > delta_max:
        door = "certificate-censored"
    return {
        "tour": tour,
        "length": length,
        "lower_bound": lb,
        "delta_cert": delta_cert,
        "door": door,
        "exact": exact,
        "censored": delta_cert > delta_max,
        "ops": ops,
        "heuristic_length": heuristic_len,
        "heuristic_lower_bound": heuristic_lb,
        "heuristic_delta_cert": ((heuristic_len - heuristic_lb) / heuristic_lb
                                 if heuristic_lb > 0 else 0.0),
        "coordinates": {
            "n": n,
            "symmetric": symmetric,
            "metric_violation_fraction": viol_frac,
            "metric_violation_worst": viol_worst,
            "predicted_held_karp_states": n * (1 << (n - 1)),
        },
    }


if __name__ == "__main__":
    import json
    import sys
    data = json.load(sys.stdin)
    print(json.dumps(solve(data["dist"],
                           delta_max=data.get("delta_max", 0.02),
                           seed=data.get("seed", 0)), indent=2))
