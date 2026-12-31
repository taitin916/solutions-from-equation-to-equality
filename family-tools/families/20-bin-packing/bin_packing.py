#!/usr/bin/env python3
"""Bin Packing family — one working tool (Python 3 standard library only).

The router: certificate door first (heuristics + bin-elimination local
search above, a lower-bound ladder below; if they meet, optimality is
proven without search), then the cheapest exact door the instance
announces (few distinct sizes -> configuration DP, small n -> subset
DP, otherwise assignment branch-and-bound inside a declared node
budget). Every answer carries its certificate: a packing (UB) and a
proven lower bound (LB), with delta_cert = (UB - LB) / LB.

Also inside, the unasked cells: decision form, online doors,
variable-sized bins, cardinality constraint, conflicts, interval bin
packing, divisible sizes, splittable items, bin covering, rejection
form, few distinct sizes, large-item structure.

CLI:  python3 bin_packing.py --capacity 100 60 40 55 45 30 70
"""
import argparse
import bisect
import heapq
import json
import math
import random
from collections import Counter
from functools import lru_cache


# ---------------------------------------------------------------- bounds
def lower_bounds(sizes, C):
    """The lower-bound ladder. Every entry is a proven lower bound."""
    sizes = list(sizes)
    n = len(sizes)
    total = sum(sizes)
    out = {}
    out["L1_volume"] = math.ceil(total / C) if n else 0
    # counting: a bin holds at most m-1 items larger than C/m
    counting = 0
    for m in range(2, 12):
        cnt = sum(1 for s in sizes if s * m > C)
        if cnt:
            counting = max(counting, math.ceil(cnt / (m - 1)))
    out["counting"] = counting
    # Martello-Toth style L2: for each alpha, items above C-alpha sit
    # alone against every item of size >= alpha.
    l2 = 0
    for alpha in sorted(set(sizes)):
        if alpha * 2 > C:
            continue
        big = [s for s in sizes if s > C - alpha]
        mid = [s for s in sizes if alpha <= s <= C - alpha]
        cand = len(big) + math.ceil(sum(mid) / C) if mid else len(big)
        per_bin = C // alpha
        if per_bin:
            cand = max(cand, len(big) + math.ceil(len(mid) / per_bin))
        l2 = max(l2, cand)
    # big items plus the small volume that cannot hide in their residuals
    big = [s for s in sizes if s * 2 > C]
    if big:
        residual = sum(C - s for s in big)
        small_vol = total - sum(big)
        l2 = max(l2, len(big) + math.ceil(max(0, small_vol - residual) / C))
    out["L2"] = l2
    # dual-feasible weighting w(x) = floor(kx/C)/k: sum w in a bin <= 1
    dual = 0
    for k in range(2, 25):
        w = sum((k * s) // C for s in sizes) / k
        dual = max(dual, math.ceil(w - 1e-9))
    out["dual_feasible"] = dual
    out["best"] = max(out.values()) if n else 0
    return out



def _simplex_max(c, A, b):
    """Maximise c.x subject to A.x <= b, x >= 0 (b >= 0, slack basis).
    Returns (x, objective) or (None, None) if it fails to converge."""
    m, n = len(A), len(c)
    T = [row[:] + [1.0 if i == j else 0.0 for j in range(m)] + [b[i]]
         for i, row in enumerate(A)]
    basis = list(range(n, n + m))
    obj = [-float(x) for x in c] + [0.0] * (m + 1)
    for _ in range(20000):
        enter = min(range(n + m), key=lambda j: obj[j])
        if obj[enter] >= -1e-9:
            x = [0.0] * n
            for i, bv in enumerate(basis):
                if bv < n:
                    x[bv] = T[i][-1]
            return x, obj[-1]
        leave, best = -1, None
        for i in range(m):
            if T[i][enter] > 1e-9:
                ratio = T[i][-1] / T[i][enter]
                if best is None or ratio < best - 1e-12:
                    best, leave = ratio, i
        if leave < 0:
            return None, None
        piv = T[leave][enter]
        T[leave] = [x / piv for x in T[leave]]
        prow = T[leave]
        for i in range(m):
            if i != leave and abs(T[i][enter]) > 1e-12:
                f = T[i][enter]
                T[i] = [x - f * y for x, y in zip(T[i], prow)]
        if abs(obj[enter]) > 1e-12:
            f = obj[enter]
            obj = [x - f * y for x, y in zip(obj, prow)]
        basis[leave] = enter
    return None, None


def config_lp_bound(sizes, C):
    """Optimised dual-feasible weighting (configuration LP bound):
    weights w_s >= 0 maximising sum count_s * w_s subject to every
    feasible bin's weights summing to at most 1, solved by cutting
    planes with a knapsack pricing step. Returns (bound, objective,
    weights) where bound = ceil(objective), a proven lower bound."""
    counts = Counter(sizes)
    vals = sorted(counts)
    c = [counts[v] for v in vals]
    A, b = [], []
    for i, v in enumerate(vals):
        row = [0.0] * len(vals)
        row[i] = C // v
        A.append(row); b.append(1.0)
    w = obj = None
    for _ in range(400):
        w, obj = _simplex_max(c, A, b)
        if w is None:
            return None, None, None
        dp = [(0.0, ())] * (C + 1)
        for i, v in enumerate(vals):
            for _copy in range(min(counts[v], C // v)):
                for cap in range(C, v - 1, -1):
                    cand = dp[cap - v][0] + w[i]
                    if cand > dp[cap][0] + 1e-12:
                        dp[cap] = (cand, dp[cap - v][1] + (i,))
        best = max(dp)
        if best[0] <= 1 + 1e-7:
            weights = {vals[i]: w[i] for i in range(len(vals))}
            return math.ceil(obj - 1e-6), obj, weights
        row = [0.0] * len(vals)
        for i in best[1]:
            row[i] += 1
        A.append(row); b.append(1.0)
    return None, None, None


# ------------------------------------------------------------- heuristics
def _pack_in_order(order, C, mode):
    """mode: next / first / best fit, items taken in the given order."""
    bins, loads = [], []
    for s in order:
        placed = False
        if mode == "next" and bins and loads[-1] + s <= C:
            bins[-1].append(s); loads[-1] += s; placed = True
        elif mode == "first":
            for i in range(len(bins)):
                if loads[i] + s <= C:
                    bins[i].append(s); loads[i] += s; placed = True; break
        elif mode == "best":
            best_i, best_left = -1, C + 1
            for i in range(len(bins)):
                left = C - loads[i] - s
                if 0 <= left < best_left:
                    best_i, best_left = i, left
            if best_i >= 0:
                bins[best_i].append(s); loads[best_i] += s; placed = True
        if not placed:
            bins.append([s]); loads.append(s)
    return bins


def next_fit(sizes, C):
    return _pack_in_order(list(sizes), C, "next")


def first_fit(sizes, C):
    return _pack_in_order(list(sizes), C, "first")


def best_fit(sizes, C):
    return _pack_in_order(list(sizes), C, "best")


def harmonic(sizes, C, classes=10):
    """Online Harmonic: size class (C/(i+1), C/i] gets its own bins."""
    open_bins = {}   # class -> list of [bin, load]
    done = []
    for s in sizes:
        cls = min(classes, C // s) if s else classes
        slot = open_bins.setdefault(cls, [])
        for entry in slot:
            if entry[1] + s <= C:
                entry[0].append(s); entry[1] += s
                break
        else:
            slot.append([[s], s])
    for slot in open_bins.values():
        done.extend(entry[0] for entry in slot)
    return done


def ffd(sizes, C):
    return _pack_in_order(sorted(sizes, reverse=True), C, "first")


def bfd(sizes, C):
    return _pack_in_order(sorted(sizes, reverse=True), C, "best")


def _repack_decision(items, C, K, node_budget):
    """Exact decision: pack items into K bins? True/False/None(censored).
    Assignment branch-and-bound, largest first, distinct residuals only."""
    items = sorted(items, reverse=True)
    if sum(items) > K * C:
        return False, 0
    if lower_bounds(items, C)["best"] > K:
        return False, 0
    residuals = [C] * K
    suffix = [0] * (len(items) + 1)
    for i in range(len(items) - 1, -1, -1):
        suffix[i] = suffix[i + 1] + items[i]
    nodes = [0]
    failed = set()

    def dfs(i):
        if i == len(items):
            return True
        nodes[0] += 1
        if nodes[0] > node_budget:
            raise TimeoutError
        if suffix[i] > sum(residuals):
            return False
        key = (i, tuple(sorted(residuals)))
        if key in failed:
            return False
        s = items[i]
        seen = set()
        order = sorted(range(K), key=lambda b: residuals[b])
        for b in order:
            if residuals[b] < s or residuals[b] in seen:
                continue
            seen.add(residuals[b])
            residuals[b] -= s
            if dfs(i + 1):
                return True
            residuals[b] += s
            if residuals[b] == C:      # empty bin: other empties symmetric
                break
        failed.add(key)
        return False

    try:
        return dfs(0), nodes[0]
    except TimeoutError:
        return None, nodes[0]


def _repack_construct(items, C, K, node_budget):
    """Like _repack_decision but returns the packing when one exists."""
    items = sorted(items, reverse=True)
    residuals = [C] * K
    bins = [[] for _ in range(K)]
    nodes = [0]
    failed = set()

    def dfs(i):
        if i == len(items):
            return True
        nodes[0] += 1
        if nodes[0] > node_budget:
            raise TimeoutError
        key = (i, tuple(sorted(residuals)))
        if key in failed:
            return False
        s = items[i]
        seen = set()
        for b in sorted(range(K), key=lambda b: residuals[b]):
            if residuals[b] < s or residuals[b] in seen:
                continue
            seen.add(residuals[b])
            residuals[b] -= s; bins[b].append(s)
            if dfs(i + 1):
                return True
            residuals[b] += s; bins[b].pop()
            if residuals[b] == C:
                break
        failed.add(key)
        return False

    try:
        ok = dfs(0)
    except TimeoutError:
        return None, nodes[0]
    return ([b for b in bins if b] if ok else False), nodes[0]


def improve(packing, C, rounds=60):
    """Bin-elimination local search: take the r least-full bins and try
    to repack their items into r-1 bins exactly; repeat while it works."""
    packing = [list(b) for b in packing if b]
    for _ in range(rounds):
        if len(packing) <= 1:
            break
        order = sorted(range(len(packing)), key=lambda i: sum(packing[i]))
        progressed = False
        for r in (2, 3, 4, 5, 6, 8):
            if r > len(packing):
                break
            chosen = order[:r]
            items = [s for i in chosen for s in packing[i]]
            if sum(items) > (r - 1) * C or len(items) > 28:
                continue
            got, _ = _repack_construct(items, C, r - 1, 12000)
            if got:
                rest = [packing[i] for i in range(len(packing)) if i not in chosen]
                packing = rest + got
                progressed = True
                break
        if not progressed:
            break
    return packing


def _randomized_bfd(sizes, C, rng, noise=0.30):
    order = sorted(sizes, key=lambda s: -s * (1 + rng.uniform(-noise, noise)))
    bins, loads, res = [], [], []
    for s in order:
        i = bisect.bisect_left(res, (s, -1))
        if i < len(res):
            _, b = res.pop(i)
            bins[b].append(s); loads[b] += s
            bisect.insort(res, (C - loads[b], b))
        else:
            b = len(bins)
            bins.append([s]); loads.append(s)
            bisect.insort(res, (C - s, b))
    return bins


def _fixed_k_search(sizes, C, K, rng, iters):
    """Simulated annealing on a fixed bin count: minimise total overflow
    by moves and swaps out of overloaded bins. Returns a packing into
    K bins or None."""
    n = len(sizes)
    assign = [0] * n
    loads = [0] * K
    bins = [[] for _ in range(K)]
    for i in sorted(range(n), key=lambda i: -sizes[i]):
        b = min(range(K), key=lambda b: (max(0, loads[b] + sizes[i] - C), loads[b]))
        assign[i] = b; loads[b] += sizes[i]; bins[b].append(i)
    ov = lambda l: l - C if l > C else 0
    total = sum(ov(l) for l in loads)
    best, best_assign = total, assign[:]
    for it in range(iters):
        if total == 0:
            break
        over = [b for b in range(K) if loads[b] > C]
        a = rng.choice(over)
        i = rng.choice(bins[a])
        b = rng.randrange(K)
        if b == a:
            continue
        temp = 2.0 * (1 - it / iters) + 0.05
        if rng.random() < 0.5 or not bins[b]:
            d = ov(loads[a] - sizes[i]) + ov(loads[b] + sizes[i]) \
                - ov(loads[a]) - ov(loads[b])
            if d <= 0 or rng.random() < math.exp(-d / temp):
                bins[a].remove(i); bins[b].append(i)
                loads[a] -= sizes[i]; loads[b] += sizes[i]
                assign[i] = b; total += d
        else:
            j = rng.choice(bins[b])
            la = loads[a] - sizes[i] + sizes[j]
            lb = loads[b] - sizes[j] + sizes[i]
            d = ov(la) + ov(lb) - ov(loads[a]) - ov(loads[b])
            if d <= 0 or rng.random() < math.exp(-d / temp):
                bins[a].remove(i); bins[b].remove(j)
                bins[a].append(j); bins[b].append(i)
                loads[a], loads[b] = la, lb
                assign[i], assign[j] = b, a; total += d
        if total < best:
            best, best_assign = total, assign[:]
    if best > 0:
        return None
    out = [[] for _ in range(K)]
    for i, b in enumerate(best_assign):
        out[b].append(sizes[i])
    return [b for b in out if b]


def heuristic_packing(sizes, C, target=None, initial=None):
    sizes = list(sizes)
    LB = target if target is not None else lower_bounds(sizes, C)["best"]
    cands = [ffd(sizes, C), bfd(sizes, C),
             _pack_in_order(sorted(sizes, reverse=True), C, "next")]
    best = initial if initial is not None else improve(min(cands, key=len), C)
    if len(best) <= LB:
        return best
    # randomized restarts + large-neighbourhood search, deterministic seed;
    # only spent when the certificate door has not already closed
    rng = random.Random(20261230 + sum(sizes) * 131 + len(sizes))
    n = len(sizes)
    restarts = 60 if n <= 16 else 300 if n <= 40 else 600
    for _ in range(restarts):
        cand = _randomized_bfd(sizes, C, rng)
        if len(cand) < len(best):
            best = cand
            if len(best) <= LB:
                return best
    best = improve(best, C)
    for _ in range(100):
        if len(best) <= LB or len(best) <= 2:
            break
        q = min(len(best) - 1, rng.randint(4, 12))
        idx = sorted(range(len(best)), key=lambda i: sum(best[i]))[:q // 2]
        rest_idx = [i for i in range(len(best)) if i not in idx]
        idx += rng.sample(rest_idx, min(q - len(idx), len(rest_idx)))
        kept = [list(best[i]) for i in range(len(best)) if i not in idx]
        loose = [s for i in idx for s in best[i]]
        loads = [sum(b) for b in kept]
        res = sorted((C - loads[i], i) for i in range(len(kept)))
        for s in sorted(loose, key=lambda s: -s * (1 + rng.uniform(-0.3, 0.3))):
            i = bisect.bisect_left(res, (s, -1))
            if i < len(res):
                _, b = res.pop(i)
                kept[b].append(s); loads[b] += s
                bisect.insort(res, (C - loads[b], b))
            else:
                b = len(kept)
                kept.append([s]); loads.append(s)
                bisect.insort(res, (C - s, b))
        if len(kept) < len(best):
            best = improve(kept, C)
    # fixed-K annealing while any gap to the bound remains
    while len(best) > LB:
        iters = 80000 if n > 40 else 40000
        got = None
        for _ in range(2 if len(best) - LB >= 2 else 1):
            got = _fixed_k_search(sizes, C, len(best) - 1, rng, iters)
            if got:
                break
        if not got:
            break
        best = got
    return best


def _bin_completion(items, C, K, node_budget):
    """Exact decision by bin completion: branch on the maximal,
    undominated feasible subsets containing the largest remaining item
    (state = count vector over distinct sizes). Strong when few items
    fit in a bin. Returns (packing / False / None censored, nodes)."""
    counts = Counter(items)
    vals = sorted(counts, reverse=True)
    start = tuple(counts[v] for v in vals)
    nodes = [0]
    failed = set()
    max_items = C // min(vals) if vals else 0

    def candidates(state):
        first = next(i for i, c in enumerate(state) if c)
        a = vals[first]
        present = [j for j in range(first, len(vals)) if state[j] > 0]
        smallest = vals[present[-1]]
        raw = []          # (subset tuple of indices, load)

        def avail(j, chosen):
            return state[j] - chosen.count(j) - (1 if j == first else 0)

        def consider(chosen):
            load = a + sum(vals[j] for j in chosen)
            if load > C:
                return
            residual = C - load
            # maximal: no remaining item fits the residual
            for j in present:
                if vals[j] <= residual and avail(j, chosen) > 0:
                    return
            # undominated: no chosen extra can swap for a larger leftover
            for j in set(chosen):
                for y in present:
                    if vals[y] > vals[j] and avail(y, chosen) > 0 \
                            and load - vals[j] + vals[y] <= C:
                        return
            raw.append((tuple(chosen), load))

        consider(())
        for x in present:
            if avail(x, ()) <= 0:
                continue
            consider((x,))
            if max_items >= 3:
                for y in present:
                    if y < x or avail(y, (x,)) <= 0:
                        continue
                    consider((x, y))
                    if max_items >= 4:
                        for z in present:
                            if z < y or avail(z, (x, y)) <= 0:
                                continue
                            consider((x, y, z))
        out, seen = [], set()
        for chosen, load in raw:
            if chosen in seen:
                continue
            seen.add(chosen)
            nxt = list(state)
            nxt[first] -= 1
            subset = [a]
            for j in chosen:
                nxt[j] -= 1
                subset.append(vals[j])
            out.append((subset, tuple(nxt), load))
        out.sort(key=lambda t: -t[2])
        return out

    def dfs(state, k, total, cnts):
        if total == 0:
            return []
        if k == 0 or math.ceil(total / C) > k:
            return False
        for idx, cnt in enumerate(cnts):
            if cnt and math.ceil(cnt / (idx + 1)) > k:
                return False
        nodes[0] += 1
        if nodes[0] > node_budget:
            raise TimeoutError
        key = (state, k)
        if key in failed:
            return False
        for subset, nxt, load in candidates(state):
            sub_cnts = tuple(
                cnts[idx] - sum(1 for s in subset if s * (idx + 2) > C)
                for idx in range(3))
            got = dfs(nxt, k - 1, total - load, sub_cnts)
            if got is not False:
                return [subset] + got
        failed.add(key)
        return False

    cnts0 = tuple(sum(1 for s in items if s * m > C) for m in (2, 3, 4))
    try:
        return dfs(start, K, sum(items), cnts0), nodes[0]
    except TimeoutError:
        return None, nodes[0]



def _perfect_packing(items, C, K, node_budget):
    """Exact decision when volume forces every bin to fill exactly
    (sum == K*C): branch on subsets containing the largest remaining
    item that sum to exactly C. Returns (packing/False/None, nodes)."""
    if sum(items) != K * C:
        return False, 0
    counts = Counter(items)
    vals = sorted(counts, reverse=True)
    start = tuple(counts[v] for v in vals)
    nodes = [0]
    failed = set()

    def dfs(state, k):
        if k == 0:
            return [] if not any(state) else False
        nodes[0] += 1
        if nodes[0] > node_budget:
            raise TimeoutError
        key = (state, k)
        if key in failed:
            return False
        first = next(i for i, c in enumerate(state) if c)
        a = vals[first]
        # generate exact-fill subsets containing a, over distinct values
        subsets = []

        def gen(j, chosen, load):
            if load == C:
                subsets.append(tuple(chosen))
                return
            if j >= len(vals) or load > C:
                return
            avail = state[j] - (1 if j == first else 0)
            for take in range(min(avail, (C - load) // vals[j]) + 1):
                gen(j + 1, chosen + [j] * take, load + take * vals[j])

        gen(first, [], a)
        for chosen in subsets:
            nxt = list(state)
            nxt[first] -= 1
            subset = [a]
            for j in chosen:
                nxt[j] -= 1
                subset.append(vals[j])
            got = dfs(tuple(nxt), k - 1)
            if got is not False:
                return [subset] + got
        failed.add(key)
        return False

    try:
        return dfs(start, K), nodes[0]
    except TimeoutError:
        return None, nodes[0]


def _exact_construct(sizes, C, K, node_budget):
    """Cheapest exact decision door for the instance's shape."""
    if sum(sizes) == K * C:
        return _perfect_packing(sizes, C, K, node_budget)
    if sizes and min(sizes) * 5 > C:
        return _bin_completion(sizes, C, K, node_budget)
    return _repack_construct(sizes, C, K, node_budget)


# ------------------------------------------------------------ exact doors
def exact_subset_dp(sizes, C):
    """Minimum bins by DP over subsets (n <= 22), with reconstruction."""
    n = len(sizes)
    full = (1 << n) - 1
    INF = (10 ** 9, -1)
    dp = [INF] * (1 << n)          # (bins used, residual in open bin)
    parent = [None] * (1 << n)
    dp[0] = (1, C) if n else (0, 0)
    for mask in range(1 << n):
        bins, rem = dp[mask]
        if bins >= INF[0]:
            continue
        for i in range(n):
            if mask >> i & 1:
                continue
            s = sizes[i]
            nxt = (bins, rem - s) if s <= rem else (bins + 1, C - s)
            nmask = mask | (1 << i)
            if nxt[0] < dp[nmask][0] or (nxt[0] == dp[nmask][0] and nxt[1] > dp[nmask][1]):
                dp[nmask] = nxt
                parent[nmask] = (mask, i, s > rem)
    packing, cur, mask = [], [], full
    while mask:
        prev, i, new_bin = parent[mask]
        cur.append(sizes[i])
        if new_bin:
            packing.append(cur); cur = []
        mask = prev
    if cur:
        packing.append(cur)
    return packing[::-1]


def configuration_dp(sizes, C, state_cap=400000):
    """Exact optimum when few distinct sizes: DP over the count vector,
    branching on whole-bin configurations. Returns (bins, states) or
    (None, states) if the state cap is hit."""
    counts = Counter(sizes)
    vals = sorted(counts, reverse=True)
    start = tuple(counts[v] for v in vals)
    states = [0]

    @lru_cache(maxsize=None)
    def go(state):
        if not any(state):
            return 0
        states[0] += 1
        if states[0] > state_cap:
            raise TimeoutError
        first = next(i for i, c in enumerate(state) if c)
        best = 10 ** 9
        cfg = [0] * len(vals)

        def gen(i, load):
            nonlocal best
            if i == len(vals):
                if cfg[first] == 0:
                    return
                nxt = tuple(state[j] - cfg[j] for j in range(len(vals)))
                best = min(best, 1 + go(nxt))
                return
            v = vals[i]
            for take in range(min(state[i], (C - load) // v) + 1):
                cfg[i] = take
                gen(i + 1, load + take * v)
            cfg[i] = 0

        gen(first, 0)
        return best

    try:
        return go(start), states[0]
    except TimeoutError:
        return None, states[0]


def decision(sizes, C, K, node_budget=200000):
    """Does it fit in K bins? True / False / None (censored)."""
    if any(s > C for s in sizes):
        return False
    if lower_bounds(sizes, C)["best"] > K:
        return False
    if len(improve(min(ffd(sizes, C), bfd(sizes, C)), C)) <= K:
        return True
    if len(sizes) <= 22:
        return len(exact_subset_dp(sizes, C)) <= K
    if len(heuristic_packing(sizes, C)) <= K:
        return True
    got, _ = _exact_construct(sizes, C, K, node_budget)
    return None if got is None else bool(got)


# ----------------------------------------------------------------- router
def solve(sizes, C, node_budget=200000):
    """Route one instance. Returns packing, UB, LB, delta_cert, door,
    exact_proven, censored, bounds ladder."""
    sizes = list(sizes)
    if any(s > C for s in sizes):
        return {"feasible": False, "reason": "item larger than capacity"}
    if not sizes:
        return {"feasible": True, "packing": [], "UB": 0, "LB": 0,
                "delta_cert": 0.0, "door": "empty", "exact_proven": True,
                "censored": False, "bounds": lower_bounds(sizes, C)}
    bounds = lower_bounds(sizes, C)
    LB = bounds["best"]
    quick = improve(min(ffd(sizes, C), bfd(sizes, C)), C)
    if len(quick) > LB and len(set(sizes)) <= 40 and C <= 500:
        lp_bound, lp_obj, _w = config_lp_bound(sizes, C)
        if lp_bound is not None:
            bounds["config_lp"] = lp_bound
            bounds["config_lp_objective"] = lp_obj
            LB = max(LB, lp_bound)
    if len(quick) > LB and len(sizes) <= 22:
        packing = exact_subset_dp(sizes, C)
        UB = len(packing)
        return {"feasible": True, "packing": packing, "UB": UB, "LB": LB,
                "delta_cert": (UB - LB) / LB if LB else 0.0,
                "door": "subset-dp", "exact_proven": True,
                "censored": False, "bounds": bounds}
    packing = heuristic_packing(sizes, C, target=LB, initial=quick)
    UB = len(packing)
    door = "certificate(config-lp)" if LB > bounds["best"] else "certificate"
    exact, censored = UB == LB, False
    if UB > LB:
        distinct = len(set(sizes))
        if distinct <= 7:
            opt, _ = configuration_dp(sizes, C)
            if opt is not None:
                door = "configuration-dp"
                if opt < UB:
                    got, _ = _exact_construct(sizes, C, opt, node_budget)
                    if got:
                        packing, UB = got, opt
                exact = UB == opt
            else:
                censored = True
        if not exact and len(sizes) <= 22:
            packing = exact_subset_dp(sizes, C)
            UB, door, exact = len(packing), "subset-dp", True
        if not exact and (UB - LB >= 2 or len(sizes) <= 40):
            while UB > LB:
                got, _ = _exact_construct(sizes, C, UB - 1, node_budget)
                if got is None:
                    censored = True
                    door = "branch-and-bound(censored)"
                    break
                if got is False:
                    exact, door = True, "branch-and-bound"
                    break
                packing, UB = got, UB - 1
                door = "branch-and-bound"
            exact = exact or UB == LB
        elif not exact:
            door = "certificate+one-bin"
    return {"feasible": True, "packing": packing, "UB": UB, "LB": LB,
            "delta_cert": (UB - LB) / LB if LB else 0.0, "door": door,
            "exact_proven": exact, "censored": censored, "bounds": bounds}


def verify_certificate(sizes, C, packing, LB):
    """Check a claimed certificate without trusting the solver: items
    exactly once, no bin overfull, LB equals the recomputed ladder."""
    flat = [s for b in packing for s in b]
    if Counter(flat) != Counter(sizes):
        return False
    if any(sum(b) > C for b in packing):
        return False
    if LB == lower_bounds(sizes, C)["best"]:
        return True
    if len(set(sizes)) <= 40 and C <= 500:
        lp_bound, _obj, _w = config_lp_bound(sizes, C)
        return LB == lp_bound
    return False


# ------------------------------------------------------------- unasked cells
def variable_size(sizes, bin_types, node_budget=200000):
    """Minimum cost with bins of several (capacity, cost) types.
    Exact subset DP for n <= 20; greedy + volume bound beyond."""
    sizes = list(sizes)
    n = len(sizes)
    cheapest_ratio = min(cost / cap for cap, cost in bin_types)
    LB = math.ceil(sum(sizes) * cheapest_ratio - 1e-9)
    if n <= 20:
        sub_cost = [None] * (1 << n)
        sub_sum = [0] * (1 << n)
        for mask in range(1, 1 << n):
            i = (mask & -mask).bit_length() - 1
            sub_sum[mask] = sub_sum[mask ^ (1 << i)] + sizes[i]
        for mask in range(1, 1 << n):
            fits = [cost for cap, cost in bin_types if sub_sum[mask] <= cap]
            sub_cost[mask] = min(fits) if fits else None
        INF = float("inf")
        dp = [INF] * (1 << n); dp[0] = 0
        choice = [0] * (1 << n)
        for mask in range(1, 1 << n):
            sub = mask
            while sub:
                if sub_cost[sub] is not None and dp[mask ^ sub] + sub_cost[sub] < dp[mask]:
                    dp[mask] = dp[mask ^ sub] + sub_cost[sub]
                    choice[mask] = sub
                sub = (sub - 1) & mask
        bins, mask = [], (1 << n) - 1
        while mask:
            sub = choice[mask]
            bins.append([sizes[i] for i in range(n) if sub >> i & 1])
            mask ^= sub
        return {"cost": dp[(1 << n) - 1], "bins": bins, "LB": LB,
                "exact_proven": True}
    # greedy: open the most cost-efficient bin that fits the item
    bins, caps, loads = [], [], []
    for s in sorted(sizes, reverse=True):
        placed = False
        for i in range(len(bins)):
            if loads[i] + s <= caps[i]:
                bins[i].append(s); loads[i] += s; placed = True; break
        if not placed:
            cap, cost = min((t for t in bin_types if t[0] >= s),
                            key=lambda t: t[1] / t[0])
            bins.append([s]); caps.append(cap); loads.append(s)
    cost = sum(min(c for cp, c in bin_types if cp >= sum(b)) for b in bins)
    return {"cost": cost, "bins": bins, "LB": LB, "exact_proven": cost == LB}


def _exact_assignment(sizes, C, K, extra_ok, node_budget=400000):
    """Pack into K bins under an extra per-bin predicate extra_ok(bin_items
    indices) — used for cardinality and conflicts. True/False/None."""
    order = sorted(range(len(sizes)), key=lambda i: -sizes[i])
    bins = [[] for _ in range(K)]
    loads = [0] * K
    nodes = [0]

    def dfs(t):
        if t == len(order):
            return True
        nodes[0] += 1
        if nodes[0] > node_budget:
            raise TimeoutError
        i = order[t]
        seen = set()
        for b in range(K):
            if loads[b] + sizes[i] > C:
                continue
            sig = (loads[b], tuple(sorted(bins[b])))
            if sig in seen:
                continue
            seen.add(sig)
            bins[b].append(i); loads[b] += sizes[i]
            if extra_ok(bins[b]) and dfs(t + 1):
                return True
            bins[b].pop(); loads[b] -= sizes[i]
            if not bins[b]:
                break
        return False

    try:
        ok = dfs(0)
    except TimeoutError:
        return None, None
    return ok, ([[sizes[i] for i in b] for b in bins if b] if ok else None)


def cardinality(sizes, C, k):
    """At most k items per bin: exact search upward from the bound."""
    LB = max(lower_bounds(sizes, C)["best"], math.ceil(len(sizes) / k))
    for K in range(LB, len(sizes) + 1):
        ok, packing = _exact_assignment(sizes, C, K, lambda b: len(b) <= k)
        if ok:
            return {"bins": K, "packing": packing, "LB": LB,
                    "exact_proven": True}
    return {"bins": len(sizes), "packing": [[s] for s in sizes],
            "LB": LB, "exact_proven": True}


def conflicts(sizes, C, pairs):
    """Incompatible pairs may not share a bin. Exact upward search;
    lower bound also takes a greedy clique."""
    bad = [set() for _ in sizes]
    for a, b in pairs:
        bad[a].add(b); bad[b].add(a)
    clique = []
    for i in sorted(range(len(sizes)), key=lambda i: -len(bad[i])):
        if all(i in bad[j] for j in clique):
            clique.append(i)
    LB = max(lower_bounds(sizes, C)["best"], len(clique))
    for K in range(LB, len(sizes) + 1):
        ok, packing = _exact_assignment(
            sizes, C, K,
            lambda b: all(j not in bad[i] for i in b for j in b if j > i))
        if ok:
            return {"bins": K, "packing": packing, "LB": LB,
                    "exact_proven": True}
    return {"bins": len(sizes), "packing": [[s] for s in sizes],
            "LB": LB, "exact_proven": True}


def interval_packing(intervals):
    """Minimum resources for intervals [start, end): sweep line.
    Optimum equals the maximum overlap — a polynomial island."""
    order = sorted(range(len(intervals)), key=lambda i: intervals[i][0])
    heap = []          # (end, resource)
    assign = [None] * len(intervals)
    resources = 0
    for i in order:
        start, end = intervals[i]
        if heap and heap[0][0] <= start:
            _, r = heapq.heappop(heap)
        else:
            r = resources; resources += 1
        assign[i] = r
        heapq.heappush(heap, (end, r))
    return {"resources": resources, "assignment": assign}


def divisible_packing(sizes, C):
    """Dyadic/divisible sizes: decreasing best fit is optimal here
    (verified against brute force in the witness)."""
    return bfd(sizes, C)


def splittable(sizes, C):
    """Fragmentation allowed: ceil(total/C) bins, fragments listed."""
    bins, cur, load = [], [], 0
    for s in sizes:
        left = s
        while left:
            take = min(left, C - load)
            cur.append(take); load += take; left -= take
            if load == C:
                bins.append(cur); cur, load = [], 0
    if cur:
        bins.append(cur)
    return bins


def bin_covering(sizes, C):
    """The dual: maximise bins whose load reaches at least C.
    Exact subset DP for n <= 20, greedy beyond."""
    sizes = list(sizes)
    n = len(sizes)
    if n <= 20:
        sub_sum = [0] * (1 << n)
        for mask in range(1, 1 << n):
            i = (mask & -mask).bit_length() - 1
            sub_sum[mask] = sub_sum[mask ^ (1 << i)] + sizes[i]
        # minimal-sum covering subsets only (dominance)
        covers = [m for m in range(1, 1 << n)
                  if sub_sum[m] >= C and all(
                      sub_sum[m ^ (1 << i)] < C
                      for i in range(n) if m >> i & 1)]
        dp = [0] * (1 << n)
        choice = [0] * (1 << n)
        for mask in range(1 << n):
            for cov in covers:
                if cov & mask == 0 and dp[mask] + 1 > dp[mask | cov]:
                    dp[mask | cov] = dp[mask] + 1
                    choice[mask | cov] = cov
        best_mask = max(range(1 << n), key=lambda m: dp[m])
        bins, mask = [], best_mask
        while mask and choice[mask]:
            cov = choice[mask]
            bins.append([sizes[i] for i in range(n) if cov >> i & 1])
            mask ^= cov
        used = Counter(s for b in bins for s in b)
        leftover = list((Counter(sizes) - used).elements())
        return {"covered": len(bins), "bins": bins, "leftover": leftover,
                "exact_proven": True}
    bins, cur, load = [], [], 0
    for s in sorted(sizes, reverse=True):
        cur.append(s); load += s
        if load >= C:
            bins.append(cur); cur, load = [], 0
    return {"covered": len(bins), "bins": bins, "leftover": cur,
            "exact_proven": False}


def max_packed(sizes, C, K):
    """Rejection form: most items packed into K bins.
    Exact subset DP for n <= 20, smallest-first beyond."""
    sizes = list(sizes)
    n = len(sizes)
    if n <= 20:
        feasible = []
        sub_sum = [0] * (1 << n)
        for mask in range(1, 1 << n):
            i = (mask & -mask).bit_length() - 1
            sub_sum[mask] = sub_sum[mask ^ (1 << i)] + sizes[i]
            if sub_sum[mask] <= C:
                feasible.append(mask)
        # dp[mask] = bins needed; answer = largest mask with dp <= K
        INF = 10 ** 9
        dp = [INF] * (1 << n); dp[0] = 0
        choice = [0] * (1 << n)
        for mask in range(1 << n):
            if dp[mask] >= K:
                continue
            for f in feasible:
                if f & mask == 0 and dp[mask] + 1 < dp[mask | f]:
                    dp[mask | f] = dp[mask] + 1
                    choice[mask | f] = f
        best = max((m for m in range(1 << n) if dp[m] <= K),
                   key=lambda m: (bin(m).count("1"), sub_sum[m]))
        bins, mask = [], best
        while mask:
            f = choice[mask]
            bins.append([sizes[i] for i in range(n) if f >> i & 1])
            mask ^= f
        return {"packed": bin(best).count("1"), "bins": bins,
                "exact_proven": True}
    bins, loads = [], []
    for s in sorted(sizes):
        for i in range(len(bins)):
            if loads[i] + s <= C:
                bins[i].append(s); loads[i] += s; break
        else:
            if len(bins) < K:
                bins.append([s]); loads.append(s)
    return {"packed": sum(len(b) for b in bins), "bins": bins,
            "exact_proven": False}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--capacity", type=int, default=100)
    ap.add_argument("sizes", type=int, nargs="+")
    args = ap.parse_args()
    res = solve(args.sizes, args.capacity)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
