#!/usr/bin/env python3
"""Verification for the matching family tool.

Every exact cell is checked against an independent brute-force
reference (vertex-recursion enumeration of all matchings, subset DP
written here, permutation search for assignment). Declaration frozen
before this run: DECLARATION-EN.md.
Results written to results.json and results.csv (deterministic;
timings printed only, never written, so reruns are byte-identical).
"""
import csv
import itertools
import json
import math
import random
import time
from functools import lru_cache

import matching_tool as mt

RESULTS = []


def record(cell, name, instances, mismatches, note=""):
    RESULTS.append({"cell": cell, "name": name, "instances": instances,
                    "mismatches": mismatches, "note": note})
    status = "OK " if mismatches == 0 else "FAIL"
    print(f"[{status}] cell {cell:>2} {name:<44} {instances:>5} instances"
          f"  mismatches={mismatches}  {note}")


# ------------------------------------------------------- brute references
def _adj(n, edges):
    adj = [[] for _ in range(n)]
    for a, b in edges:
        if a != b:
            adj[a].append(b)
            adj[b].append(a)
    return adj


def brute_max_size(n, edges):
    """Subset-DP reference: f(mask) = max matching inside mask."""
    adj = _adj(n, edges)

    @lru_cache(maxsize=None)
    def f(mask):
        if mask == 0:
            return 0
        v = (mask & -mask).bit_length() - 1
        rest = mask & ~(1 << v)
        best = f(rest)
        for to in adj[v]:
            if rest >> to & 1:
                best = max(best, 1 + f(rest & ~(1 << to)))
        return best

    return f((1 << n) - 1)


def brute_bipartite_max(nl, nr, edges):
    adj = [[] for _ in range(nl)]
    for a, b in edges:
        adj[a].append(b)

    @lru_cache(maxsize=None)
    def f(i, mask):
        if i == nl:
            return 0
        best = f(i + 1, mask)
        for j in adj[i]:
            if not mask >> j & 1:
                best = max(best, 1 + f(i + 1, mask | (1 << j)))
        return best

    return f(0, 0)


def brute_polynomial(n, edges):
    """Coefficients by subset DP over masks (reference formulation)."""
    adj = _adj(n, edges)

    @lru_cache(maxsize=None)
    def f(mask):
        if mask == 0:
            return (1,)
        v = (mask & -mask).bit_length() - 1
        rest = mask & ~(1 << v)
        coeffs = list(f(rest))
        for to in adj[v]:
            if rest >> to & 1:
                sub = f(rest & ~(1 << to))
                if len(coeffs) < len(sub) + 1:
                    coeffs += [0] * (len(sub) + 1 - len(coeffs))
                for k, c in enumerate(sub):
                    coeffs[k + 1] += c
        return tuple(coeffs)

    return list(f((1 << n) - 1))


def rand_graph(rng, n, p):
    return [(i, j) for i in range(n) for j in range(i + 1, n)
            if rng.random() < p]


def rand_bipartite(rng, nl, nr, p):
    return [(i, j) for i in range(nl) for j in range(nr)
            if rng.random() < p]


# ------------------------------------------------------------------- cells
def cell1_bipartite():
    bad = 0
    for rep in range(220):
        rng = random.Random(81000000 + 1 * 100000 + rep)
        nl, nr = rng.randint(4, 9), rng.randint(4, 9)
        p = rng.choice([0.15, 0.3, 0.5, 0.8])
        edges = rand_bipartite(rng, nl, nr, p)
        res = mt.bipartite_max(nl, nr, edges)
        brute = brute_bipartite_max(nl, nr, edges)
        ok = (res["size"] == brute
              and mt.check_cover(nl, nr, edges, res["cover_left"],
                                 res["cover_right"], res["size"])
              and len(set(a for a, _ in res["matching"])) == res["size"]
              and len(set(b for _, b in res["matching"])) == res["size"]
              and all(e in set(edges) for e in res["matching"]))
        bad += not ok
    record(1, "bipartite max + Koenig cover", 220, bad)


def cell2_hall():
    bad = 0
    for rep in range(220):
        rng = random.Random(81000000 + 2 * 100000 + rep)
        nl, nr = rng.randint(4, 9), rng.randint(3, 9)
        p = rng.choice([0.1, 0.25, 0.5])
        edges = rand_bipartite(rng, nl, nr, p)
        res = mt.hall_witness(nl, nr, edges)
        brute = brute_bipartite_max(nl, nr, edges)
        neighbours = sorted({b for a, b in edges if a in set(res["S"])})
        ok = (res["deficiency"] == nl - brute
              and neighbours == res["N_S"]
              and len(res["S"]) - len(res["N_S"]) == res["deficiency"])
        bad += not ok
    record(2, "Hall deficiency witness", 220, bad)


def cell3_hungarian():
    bad = 0
    infeasible = 0
    for rep in range(240):
        rng = random.Random(81000000 + 3 * 100000 + rep)
        n, m = rng.randint(3, 7), rng.randint(3, 7)
        maximize = rep % 2 == 0
        weights = [[None if rng.random() < 0.15 else rng.randint(-5, 20)
                    for _ in range(m)] for _ in range(n)]
        # brute over injections of the smaller side
        best = None
        if n <= m:
            for cols in itertools.permutations(range(m), n):
                if all(weights[i][cols[i]] is not None for i in range(n)):
                    total = sum(weights[i][cols[i]] for i in range(n))
                    if best is None or (total > best) == maximize:
                        best = total
        else:
            for rows in itertools.permutations(range(n), m):
                if all(weights[rows[j]][j] is not None for j in range(m)):
                    total = sum(weights[rows[j]][j] for j in range(m))
                    if best is None or (total > best) == maximize:
                        best = total
        res = mt.hungarian(weights, maximize=maximize)
        if best is None:
            infeasible += 1
            ok = res is None
        else:
            ok = (res is not None and res["total"] == best
                  and len(res["assignment"]) == min(n, m)
                  and mt.check_duals(weights, res["assignment"],
                                     res["u"], res["v"], maximize))
        bad += not ok
    # deterministic infeasible instances: a fully forbidden row/column
    for rep in range(20):
        rng = random.Random(81000000 + 3 * 100000 + 90000 + rep)
        n = rng.randint(3, 6)
        weights = [[rng.randint(0, 9) for _ in range(n)] for _ in range(n)]
        if rep % 2 == 0:
            weights[rng.randrange(n)] = [None] * n
        else:
            col = rng.randrange(n)
            for row in weights:
                row[col] = None
        infeasible += 1
        bad += mt.hungarian(weights) is not None
    record(3, "Hungarian assignment + duals", 260, bad,
           f"infeasible={infeasible}")


def cell4_blossom():
    bad = 0
    for rep in range(300):
        rng = random.Random(81000000 + 4 * 100000 + rep)
        n = rng.randint(4, 11)
        p = rng.choice([0.15, 0.3, 0.5, 0.8])
        edges = rand_graph(rng, n, p)
        res = mt.blossom_max(n, edges)
        ok = (res["size"] == brute_max_size(n, edges)
              and mt.check_matching(n, edges, res["matching"]))
        bad += not ok
    record(4, "general max cardinality (blossom)", 300, bad)


def cell5_tutte():
    bad = 0
    for rep in range(220):
        rng = random.Random(81000000 + 5 * 100000 + rep)
        n = rng.randint(4, 10)
        p = rng.choice([0.15, 0.3, 0.5])
        edges = rand_graph(rng, n, p)
        res = mt.tutte_witness(n, edges)
        brute = brute_max_size(n, edges)
        # brute deficiency over every subset U
        best_def = -10 ** 9
        for mask in range(1 << n):
            removed = {v for v in range(n) if mask >> v & 1}
            adj = {v: [] for v in range(n) if v not in removed}
            for a, b in edges:
                if a in adj and b in adj:
                    adj[a].append(b)
                    adj[b].append(a)
            seen, odd = set(), 0
            for s in adj:
                if s in seen:
                    continue
                comp, stack = 0, [s]
                seen.add(s)
                while stack:
                    x = stack.pop()
                    comp += 1
                    for y in adj[x]:
                        if y not in seen:
                            seen.add(y)
                            stack.append(y)
                odd += comp % 2
            best_def = max(best_def, odd - len(removed))
        ok = (res["deficiency"] == n - 2 * brute == best_def
              and mt.check_tutte(n, edges, res["A"], brute))
        bad += not ok
    record(5, "Tutte-Berge witness", 220, bad)


def cell6_stable():
    bad = 0
    for rep in range(220):
        rng = random.Random(81000000 + 6 * 100000 + rep)
        n = rng.randint(4, 7)
        prefs_p = [rng.sample(range(n), n) for _ in range(n)]
        prefs_r = [rng.sample(range(n), n) for _ in range(n)]
        res = mt.stable_matching(prefs_p, prefs_r)
        ours = dict(res["matching"])
        ok = mt.check_stable(prefs_p, prefs_r, res["matching"])
        # proposer-optimality against every stable matching
        rank_p = [[0] * n for _ in range(n)]
        rank_r = [[0] * n for _ in range(n)]
        for p_ in range(n):
            for pos, r in enumerate(prefs_p[p_]):
                rank_p[p_][r] = pos
        for r in range(n):
            for pos, p_ in enumerate(prefs_r[r]):
                rank_r[r][p_] = pos
        for perm in itertools.permutations(range(n)):
            partner_r = [0] * n
            for p_ in range(n):
                partner_r[perm[p_]] = p_
            stable = all(
                not (rank_p[p_][r] < rank_p[p_][perm[p_]]
                     and rank_r[r][p_] < rank_r[r][partner_r[r]])
                for p_ in range(n) for r in range(n))
            if stable:
                for p_ in range(n):
                    if rank_p[p_][ours[p_]] > rank_p[p_][perm[p_]]:
                        ok = False
        bad += not ok
    record(6, "stable matching, proposer-optimal", 220, bad)


def cell7_count_perfect():
    bad = 0
    for rep in range(220):
        rng = random.Random(81000000 + 7 * 100000 + rep)
        n = rng.choice([4, 6, 8, 10])
        p = rng.choice([0.25, 0.45, 0.7])
        edges = rand_graph(rng, n, p)
        coeffs = brute_polynomial(n, edges)
        brute = coeffs[n // 2] if len(coeffs) > n // 2 else 0
        bad += mt.count_perfect_general(n, edges) != brute
    for rep in range(220):
        rng = random.Random(81000000 + 7 * 100000 + 50000 + rep)
        n = rng.randint(3, 8)
        p = rng.choice([0.25, 0.45, 0.7])
        edges = rand_bipartite(rng, n, n, p)
        adj = [[] for _ in range(n)]
        for a, b in edges:
            adj[a].append(b)

        @lru_cache(maxsize=None)
        def count(i, mask):
            if i == n:
                return 1
            return sum(count(i + 1, mask | (1 << j)) for j in adj[i]
                       if not mask >> j & 1)

        bad += mt.count_perfect_bipartite(n, n, edges) != count(0, 0)
    record(7, "counting perfect matchings", 440, bad)


def cell8_count_all_enum():
    bad = 0
    for rep in range(220):
        rng = random.Random(81000000 + 8 * 100000 + rep)
        n = rng.randint(4, 10)
        p = rng.choice([0.2, 0.4, 0.65])
        edges = rand_graph(rng, n, p)
        coeffs = brute_polynomial(n, edges)
        k = len(coeffs) - 1
        while k > 0 and coeffs[k] == 0:
            k -= 1
        enum = mt.enumerate_matchings(n, edges, limit=100000, maximum=True)
        ok = (mt.count_all_matchings(n, edges) == sum(coeffs)
              and len(enum["matchings"]) == coeffs[k]
              and not enum["truncated"]
              and all(mt.check_matching(n, edges, m)
                      for m in enum["matchings"]))
        bad += not ok
    # limit awareness
    full = mt.enumerate_matchings(8, [(i, j) for i in range(8)
                                      for j in range(i + 1, 8)], limit=10)
    bad += not (full["truncated"] and len(full["matchings"]) == 10)
    record(8, "count all + enumeration", 221, bad)


def cell9_allowed_essential():
    bad = 0
    for rep in range(220):
        rng = random.Random(81000000 + 9 * 100000 + rep)
        n = rng.randint(4, 10)
        p = rng.choice([0.2, 0.4, 0.65])
        edges = rand_graph(rng, n, p)
        k = brute_max_size(n, edges)
        allowed_b, essential_b = set(), set()
        for a, b in edges:
            keep = [v for v in range(n) if v not in (a, b)]
            idx = {v: i for i, v in enumerate(keep)}
            rest = [(idx[x], idx[y]) for x, y in edges
                    if x not in (a, b) and y not in (a, b)]
            if 1 + brute_max_size(len(keep), rest) == k:
                allowed_b.add((a, b))
                without = [e for e in edges if e != (a, b)]
                if brute_max_size(n, without) < k:
                    essential_b.add((a, b))
        res = mt.allowed_essential(n, edges)
        ok = (set(res["allowed"]) == allowed_b
              and set(res["essential"]) == essential_b
              and res["size"] == k)
        bad += not ok
    record(9, "allowed and essential edges", 220, bad)


def cell10_forced_forbidden():
    bad = 0
    for rep in range(220):
        rng = random.Random(81000000 + 10 * 100000 + rep)
        n = rng.randint(5, 10)
        p = rng.choice([0.3, 0.5, 0.75])
        edges = rand_graph(rng, n, p)
        if not edges:
            continue
        # forced: a random matching inside the graph
        shuffled = edges[:]
        rng.shuffle(shuffled)
        forced, used = [], set()
        for a, b in shuffled:
            if a not in used and b not in used and rng.random() < 0.6:
                forced.append((a, b))
                used.add(a)
                used.add(b)
        forbidden = [e for e in edges
                     if e not in forced and rng.random() < 0.25]
        res = mt.extend_matching(n, edges, forced, forbidden)
        used_f = {v for e in forced for v in e}
        keep = [v for v in range(n) if v not in used_f]
        idx = {v: i for i, v in enumerate(keep)}
        rest = [(idx[a], idx[b]) for a, b in edges
                if a not in used_f and b not in used_f
                and (a, b) not in forbidden]
        brute = len(forced) + brute_max_size(len(keep), rest)
        ok = (res is not None and res["size"] == brute
              and all(e in res["matching"] for e in forced)
              and not any(e in res["matching"] for e in forbidden)
              and mt.check_matching(n, edges, res["matching"]))
        bad += not ok
    # invalid forced set must be refused
    bad += mt.extend_matching(4, [(0, 1), (1, 2)],
                              forced=[(0, 1), (1, 2)]) is not None
    record(10, "forced/forbidden extension", 221, bad)


def cell11_edge_coloring():
    bad = 0
    for rep in range(220):
        rng = random.Random(81000000 + 11 * 100000 + rep)
        nl, nr = rng.randint(3, 8), rng.randint(3, 8)
        edges = []
        for _ in range(rng.randint(1, 30)):
            edges.append((rng.randrange(nl), rng.randrange(nr)))
        res = mt.bipartite_edge_coloring(nl, nr, edges)
        deg = [0] * (nl + nr)
        for a, b in edges:
            deg[a] += 1
            deg[nl + b] += 1
        ok = res["delta"] == max(deg) and len(res["colors"]) == len(edges)
        seen = {}
        for (a, b), c in zip(edges, res["colors"]):
            if c is None or not (0 <= c < res["delta"]):
                ok = False
            for v in (("L", a), ("R", b)):
                if (v, c) in seen:
                    ok = False
                seen[(v, c)] = True
        bad += not ok
    record(11, "bipartite edge-colouring (Koenig)", 220, bad)


def cell12_weighted_general():
    bad = 0
    for rep in range(220):
        rng = random.Random(81000000 + 12 * 100000 + rep)
        n = rng.randint(4, 10)
        p = rng.choice([0.3, 0.55, 0.85])
        wedges = [(a, b, rng.randint(-6, 15))
                  for a, b in rand_graph(rng, n, p)]
        wmap = {(a, b): w for a, b, w in wedges}
        adj = [[] for _ in range(n)]
        for a, b, w in wedges:
            adj[a].append((b, w))
            adj[b].append((a, w))

        @lru_cache(maxsize=None)
        def best(mask):
            if mask == 0:
                return 0
            v = (mask & -mask).bit_length() - 1
            rest = mask & ~(1 << v)
            out = best(rest)
            for to, w in adj[v]:
                if rest >> to & 1:
                    out = max(out, w + best(rest & ~(1 << to)))
            return out

        brute = best((1 << n) - 1)
        res = mt.weighted_general_dp(n, wedges)
        ok = (res["total"] == brute
              and sum(wmap[e] for e in res["matching"]) == brute
              and mt.check_matching(n, [(a, b) for a, b, _ in wedges],
                                    res["matching"]))
        bad += not ok
    record(12, "weighted general matching (subset DP)", 220, bad)


def cell13_greedy():
    bad = 0
    min_ratio = 1.0
    counted = 0
    for rep in range(400):
        rng = random.Random(81000000 + 13 * 100000 + rep)
        n = rng.randint(6, 14)
        p = rng.choice([0.15, 0.3, 0.55])
        edges = rand_graph(rng, n, p)
        order = list(range(len(edges)))
        rng.shuffle(order)
        greedy = mt.greedy_matching(n, edges, order)["size"]
        opt = mt.blossom_max(n, edges)["size"]
        if opt == 0:
            continue
        counted += 1
        min_ratio = min(min_ratio, greedy / opt)
        bad += greedy * 2 < opt
    record(13, "greedy maximal ratio >= 1/2", counted, bad,
           f"min_ratio={min_ratio:.4f}")
    return min_ratio


def cell14_online():
    # adversarial blocks: 20 blocks, arrival A sees {x, y}, then B sees
    # {x}; greedy (x listed first) loses a block, Ranking protects x
    # with probability 1/2. Plus a random model, reported separately.
    stats = {}
    for model in ("adversarial", "random"):
        rank_total = greedy_total = opt_total = 0
        for rep in range(400):
            rng = random.Random(81000000 + 14 * 100000 + rep
                                + (0 if model == "adversarial" else 50000))
            n = 40
            if model == "adversarial":
                labels = list(range(n))
                rng.shuffle(labels)
                arrivals = []
                for block in range(20):
                    x, y = labels[2 * block], labels[2 * block + 1]
                    arrivals.append([x, y])
                    arrivals.append([x])
            else:
                arrivals = [[u for u in range(n) if rng.random() < 0.08]
                            for _ in range(n)]
            priorities = [rng.random() for _ in range(n)]
            rank_total += mt.online_bipartite(n, arrivals,
                                              priorities)["size"]
            greedy_total += mt.online_bipartite(n, arrivals)["size"]
            edges = [(u, r) for r, ns in enumerate(arrivals) for u in ns]
            match_l, _ = mt.hopcroft_karp(n, n, edges)
            opt_total += sum(1 for x in match_l if x != -1)
        stats[model] = {"ranking_ratio": rank_total / opt_total,
                        "greedy_ratio": greedy_total / opt_total,
                        "opt_mean": opt_total / 400}
    bad = 0
    adv = stats["adversarial"]
    bad += not (adv["ranking_ratio"] >= 0.60
                and adv["ranking_ratio"] > adv["greedy_ratio"])
    record(14, "online Ranking vs greedy", 800, bad,
           f"adv rank={adv['ranking_ratio']:.4f} "
           f"greedy={adv['greedy_ratio']:.4f}; "
           f"rand rank={stats['random']['ranking_ratio']:.4f} "
           f"greedy={stats['random']['greedy_ratio']:.4f}")
    return stats


def _tiling_dp(rows, cols):
    """Independent profile-DP domino counter (reference for cell 15)."""
    if cols > rows:
        rows, cols = cols, rows
    width = cols

    @lru_cache(maxsize=None)
    def rec(pos, mask):
        if pos == rows * width:
            return 1 if mask == 0 else 0
        if mask & 1:
            return rec(pos + 1, mask >> 1)
        total = 0
        # vertical domino
        if pos + width < rows * width:
            total += rec(pos + 1, (mask >> 1) | (1 << (width - 1)))
        # horizontal domino
        if pos % width != width - 1 and not (mask & 2):
            total += rec(pos + 1, (mask >> 1) | 1)
        return total

    return rec(0, 0)


def cell15_grid():
    bad = 0
    known = {(2, 2): 2, (2, 3): 3, (2, 4): 5, (4, 4): 36, (6, 6): 6728,
              (8, 8): 12988816, (3, 4): 11, (4, 6): 281,
              (10, 10): 258584046368}
    for (m, n), value in known.items():
        bad += mt.grid_domino_count(m, n) != value
    for rep in range(220):
        rng = random.Random(81000000 + 15 * 100000 + rep)
        m, n = rng.randint(1, 8), rng.randint(1, 8)
        bad += mt.grid_domino_count(m, n) != _tiling_dp(m, n)
    record(15, "grid domino counting (Kasteleyn)", 229, bad)


def cell16_polynomial():
    bad = 0
    for rep in range(220):
        rng = random.Random(81000000 + 16 * 100000 + rep)
        n = rng.randint(4, 10)
        p = rng.choice([0.2, 0.45, 0.7])
        edges = rand_graph(rng, n, p)
        coeffs = brute_polynomial(n, edges)
        got = mt.matching_polynomial(n, edges)
        got += [0] * (len(coeffs) - len(got))
        bad += got != coeffs
    record(16, "matching polynomial coefficients", 220, bad)


def cell17_structure():
    bad = 0
    positives = {"factor_critical": 0, "matching_covered": 0}
    for rep in range(240):
        rng = random.Random(81000000 + 17 * 100000 + rep)
        if rep % 4 == 0:
            n = rng.choice([5, 7, 9])
            edges = [(i, (i + 1) % n) for i in range(n)]  # odd cycle
        elif rep % 4 == 1:
            n = rng.choice([4, 6, 8])
            edges = [(i, (i + 1) % n) for i in range(n)]  # even cycle
        else:
            n = rng.randint(4, 9)
            edges = rand_graph(rng, n, rng.choice([0.3, 0.55, 0.85]))
        if n % 2 == 1:
            def max_without(v):
                keep = [x for x in range(n) if x != v]
                idx = {x: i for i, x in enumerate(keep)}
                rest = [(idx[a], idx[b]) for a, b in edges
                        if a != v and b != v]
                return brute_max_size(len(keep), rest)
            fc_brute = all(max_without(v) == (n - 1) // 2
                           for v in range(n))
            got = mt.factor_critical(n, edges)
            positives["factor_critical"] += got
            bad += got != fc_brute
        else:
            coeffs = brute_polynomial(n, edges)
            has_perfect = len(coeffs) > n // 2 and coeffs[n // 2] > 0

            def edge_allowed(a, b):
                keep = [x for x in range(n) if x not in (a, b)]
                idx = {x: i for i, x in enumerate(keep)}
                rest = [(idx[x], idx[y]) for x, y in edges
                        if x not in (a, b) and y not in (a, b)]
                return brute_max_size(len(keep), rest) == n // 2 - 1

            mc_brute = has_perfect and all(edge_allowed(a, b)
                                           for a, b in edges)
            got = mt.matching_covered(n, edges)
            positives["matching_covered"] += got
            bad += got != mc_brute
    record(17, "factor-critical / matching-covered", 240, bad,
           f"positives={positives}")
    return positives


def cell18_door():
    n = 60
    freq = {}
    bad = 0
    for ci, c in enumerate([-1, 0, 1, 2]):
        p = (math.log(n) + c) / n
        hits = 0
        for rep in range(400):
            rng = random.Random(82000000 + ci * 100000 + rep)
            edges = rand_graph(rng, n, p)
            hits += mt.blossom_max(n, edges)["size"] == n // 2
        freq[str(c)] = hits / 400
        predicted = math.exp(-math.exp(-c))
        bad += abs(freq[str(c)] - predicted) > 0.15
    record(18, "perfect-matching threshold door", 1600, bad,
           " ".join(f"c={c}:{f:.3f}" for c, f in freq.items()))
    return freq


def large_doors():
    rng = random.Random(83000000)
    edges = [(rng.randrange(2000), rng.randrange(2000))
             for _ in range(20000)]
    edges = sorted(set(edges))
    hk_edges = len(edges)
    t = time.time()
    res = mt.bipartite_max(2000, 2000, edges)
    hk_time = time.time() - t
    rng = random.Random(83000001)
    edges = rand_graph(rng, 600, 0.02)
    t = time.time()
    blossom = mt.blossom_max(600, edges)
    blossom_time = time.time() - t
    rng = random.Random(83000002)
    weights = [[rng.randint(0, 100) for _ in range(120)] for _ in range(120)]
    t = time.time()
    assign = mt.hungarian(weights)
    hung_time = time.time() - t
    bad = (hk_time >= 1.0) + (blossom_time >= 2.0) + (hung_time >= 2.0)
    print(f"large doors: Hopcroft-Karp 2000+2000/{hk_edges}e "
          f"size={res['size']} {hk_time:.3f}s (line 1s); "
          f"blossom n=600 size={blossom['size']} {blossom_time:.3f}s "
          f"(line 2s); Hungarian n=120 total={assign['total']} "
          f"{hung_time:.3f}s (line 2s)")
    record(0, "large doors inside time lines", 3, bad)
    return {"hk_size": res["size"], "blossom_size": blossom["size"],
            "hungarian_total": assign["total"]}


def control():
    bad = 0
    # corrupted data itself: remove the load-bearing edge
    edges = [(0, 0), (1, 0), (1, 1)]
    before = mt.bipartite_max(2, 2, edges)
    after = mt.bipartite_max(2, 2, edges[:-1])
    bad += not (before["size"] == 2 and after["size"] == 1)
    # dropped cover vertex must be rejected
    cover_l, cover_r = before["cover_left"], before["cover_right"]
    if cover_l:
        bad += mt.check_cover(2, 2, edges, cover_l[1:], cover_r, 2)
    else:
        bad += mt.check_cover(2, 2, edges, cover_l, cover_r[1:], 2)
    # planted perfect matching must be found
    rng = random.Random(84000000)
    n = 40
    order = list(range(n))
    rng.shuffle(order)
    edges = [(min(order[i], order[i + 1]), max(order[i], order[i + 1]))
             for i in range(0, n, 2)]
    edges += rand_graph(rng, n, 0.05)
    bad += mt.blossom_max(n, sorted(set(edges)))["size"] != n // 2
    record(0, "control (corruption seen, planted found)", 3, bad)


def main():
    cell1_bipartite()
    cell2_hall()
    cell3_hungarian()
    cell4_blossom()
    cell5_tutte()
    cell6_stable()
    cell7_count_perfect()
    cell8_count_all_enum()
    cell9_allowed_essential()
    cell10_forced_forbidden()
    cell11_edge_coloring()
    cell12_weighted_general()
    min_ratio = cell13_greedy()
    online = cell14_online()
    cell15_grid()
    cell16_polynomial()
    positives = cell17_structure()
    door = cell18_door()
    large = large_doors()
    control()
    total_bad = sum(r["mismatches"] for r in RESULTS)
    summary = {
        "cells": RESULTS,
        "delta": 0.0 if total_bad == 0 else None,
        "total_mismatches": total_bad,
        "censored_fraction": 0.0,
        "greedy_min_ratio": round(min_ratio, 4),
        "online": {k: {kk: round(vv, 4) for kk, vv in v.items()}
                   for k, v in online.items()},
        "structure_positives": positives,
        "door_frequency": door,
        "large_doors": large,
    }
    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    with open("results.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["cell", "name", "instances", "mismatches", "note"])
        for r in RESULTS:
            writer.writerow([r["cell"], r["name"], r["instances"],
                             r["mismatches"], r["note"]])
    print(f"total mismatches={total_bad}  delta="
          f"{'0.0000' if total_bad == 0 else 'NONZERO'}  "
          f"censored_fraction=0.0000")
    return 1 if total_bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
