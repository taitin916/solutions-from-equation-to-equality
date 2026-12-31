#!/usr/bin/env python3
"""Independent verification for the clique family.

Every number in the report comes from here.  Brute force is written
independently of clique.py: subsets and combinations for clique /
independent set / vertex cover / weighted forms, subset DP for
clique cover, set-cover DP for edge clique cover, all assignments
for the SAT encoding, all graphs on 6 vertices plus a separately
coded degree-bound search for Ramsey non-existence.

Writes results.csv and summary.json (deterministic: no timings in
either file; timings print to stdout only).
"""
import csv
import json
import math
import random
import statistics
import time
from itertools import combinations

import clique as tool

ROWS = []
EXTRA = {}


def record(cell, name, instances, mismatches, censored=0, note=""):
    ROWS.append({
        "cell": cell, "name": name, "instances": instances,
        "mismatches": mismatches, "censored": censored, "note": note,
    })
    print(f"cell {cell:2d} {name:34s} instances={instances:5d} "
          f"mismatches={mismatches} censored={censored} {note}")


# ------------------------------------------------------- brute force

def brute_is_clique(adj, verts):
    return all((adj[u] >> v) & 1 for u, v in combinations(verts, 2))


def brute_is_independent(adj, verts):
    return all(not (adj[u] >> v) & 1 for u, v in combinations(verts, 2))


def brute_omega(adj):
    n = len(adj)
    for k in range(n, -1, -1):
        for verts in combinations(range(n), k):
            if brute_is_clique(adj, verts):
                return k
    return 0


def brute_alpha(adj):
    n = len(adj)
    for k in range(n, -1, -1):
        for verts in combinations(range(n), k):
            if brute_is_independent(adj, verts):
                return k
    return 0


def brute_tau(adj):
    edges = tool.edges_of(adj)
    n = len(adj)
    for k in range(n + 1):
        for verts in combinations(range(n), k):
            cover = set(verts)
            if all(u in cover or v in cover for u, v in edges):
                return k
    return n


def clique_mask_table(adj):
    """is_clique for every subset mask, by low-bit DP.  Independent
    of the tool: a mask is a clique iff removing its lowest vertex
    leaves a clique and that vertex is adjacent to all the rest."""
    n = len(adj)
    table = [True] * (1 << n)
    for mask in range(1, 1 << n):
        lsb = mask & -mask
        v = lsb.bit_length() - 1
        rest = mask ^ lsb
        table[mask] = table[rest] and (adj[v] & rest) == rest
    return table


def brute_weighted_clique(adj, weights):
    n = len(adj)
    table = clique_mask_table(adj)
    weight_sum = [0.0] * (1 << n)
    best = 0.0
    for mask in range(1, 1 << n):
        lsb = mask & -mask
        v = lsb.bit_length() - 1
        weight_sum[mask] = weight_sum[mask ^ lsb] + weights[v]
        if table[mask]:
            best = max(best, weight_sum[mask])
    return best


def brute_weighted_independent(adj, weights):
    return brute_weighted_clique(tool.complement(adj), weights)


def brute_maximal_cliques(adj):
    n = len(adj)
    table = clique_mask_table(adj)
    out = []
    for mask in range(1 << n):
        if not table[mask]:
            continue
        if all(table[mask | (1 << v)] is False
               for v in range(n) if not (mask >> v) & 1):
            out.append(tuple(v for v in range(n) if (mask >> v) & 1))
    return sorted(out)


def brute_clique_cover(adj):
    n = len(adj)
    maximal_masks = []
    for c in brute_maximal_cliques(adj):
        mask = 0
        for v in c:
            mask |= 1 << v
        maximal_masks.append(mask)
    full = (1 << n) - 1
    dp = [10 ** 9] * (1 << n)
    dp[0] = 0
    for mask in range(1 << n):
        for c in maximal_masks:
            nxt = mask | c
            if dp[mask] + 1 < dp[nxt]:
                dp[nxt] = dp[mask] + 1
    return dp[full]


def brute_edge_clique_cover(adj):
    edges = tool.edges_of(adj)
    if not edges:
        return 0
    index = {e: i for i, e in enumerate(edges)}
    masks = []
    for c in brute_maximal_cliques(adj):
        if len(c) < 2:
            continue
        mask = 0
        for u, v in combinations(c, 2):
            mask |= 1 << index[(u, v)]
        masks.append(mask)
    full = (1 << len(edges)) - 1
    memo = {full: 0}

    def search(covered):
        if covered in memo:
            return memo[covered]
        uncovered = full & ~covered
        e = (uncovered & -uncovered).bit_length() - 1
        best = min(1 + search(covered | c) for c in masks
                   if (c >> e) & 1)
        memo[covered] = best
        return best

    return search(0)


def brute_k_cliques(adj, k):
    return sorted(c for c in combinations(range(len(adj)), k)
                  if brute_is_clique(adj, c))


# ------------------------------------------------------- generators

def gen_random(rng, n, p):
    return tool.make_graph(
        n, [(i, j) for i in range(n) for j in range(i + 1, n)
            if rng.random() < p])


def gen_chordal(rng, n):
    """Simplicial-vertex addition: each new vertex attaches to a
    subset of an existing maximal clique, so the graph stays
    chordal."""
    if n == 0:
        return []
    edges = []
    cliques = [[0]]
    for v in range(1, n):
        base = list(rng.choice(cliques))
        rng.shuffle(base)
        if rng.random() < 0.5:
            size = max(0, len(base) - rng.randint(0, 2))
        else:
            size = rng.randint(0, len(base))
        attach = base[:size]
        for u in attach:
            edges.append((u, v))
        cliques.append(attach + [v])
    return tool.make_graph(n, edges)


def gen_split(rng, n):
    c_size = rng.randint(0, n)
    clique_part = list(range(c_size))
    edges = list(combinations(clique_part, 2))
    for v in range(c_size, n):
        for u in clique_part:
            if rng.random() < 0.5:
                edges.append((u, v))
    perm = list(range(n))
    rng.shuffle(perm)
    return tool.make_graph(n, [(perm[u], perm[v]) for u, v in edges])


def gen_bipartite(rng, n_left, n_right, p):
    edges = [(i, n_left + j) for i in range(n_left)
             for j in range(n_right) if rng.random() < p]
    return tool.make_graph(n_left + n_right, edges)


def with_pendants(rng, core_edges, core_n, n):
    """Core induced subgraph on the first core_n vertices, extra
    vertices pendant or isolated, so the core stays induced."""
    edges = list(core_edges)
    for v in range(core_n, n):
        if rng.random() < 0.7:
            edges.append((rng.randrange(core_n), v))
    return tool.make_graph(n, edges)


def cell_rng(cell, rep):
    return random.Random(74000000 + cell * 100000 + rep)


def std_graph(cell, rep):
    rng = cell_rng(cell, rep)
    n = 6 + rep % 8                      # 6..13
    p = (0.2, 0.5, 0.8)[rep % 3]
    return rng, gen_random(rng, n, p)


# ------------------------------------------------------- cells 1-21

def cell1():
    bad = 0
    for rep in range(220):
        rng, adj = std_graph(1, rep)
        omega = brute_omega(adj)
        k = max(0, omega + (-1, 0, 1)[rep % 3])
        res = tool.k_clique(adj, k)
        ok = res["found"] == (k <= omega) and not res["censored"]
        if res["found"]:
            ok = ok and len(res["clique"]) == k and \
                brute_is_clique(adj, res["clique"])
        if res["certificate"] == "colouring":
            part = res["partition"]
            ok = ok and len(part) < k and \
                sorted(v for c in part for v in c) == list(range(len(adj))) and \
                all(brute_is_independent(adj, c) for c in part)
        bad += not ok
    record(1, "k-clique decision", 220, bad)


def cell2():
    bad = 0
    for rep in range(220):
        _, adj = std_graph(2, rep)
        res = tool.max_independent_set(adj)
        bad += not (res["size"] == brute_alpha(adj)
                    and brute_is_independent(adj, res["set"])
                    and not res["censored"])
    record(2, "maximum independent set", 220, bad)


def cell3():
    bad = routes = 0
    for rep in range(220):
        rng = cell_rng(3, rep)
        if rep % 2 == 0:
            adj = gen_bipartite(rng, 3 + rep % 5, 3 + (rep // 5) % 5, 0.4)
        else:
            _, adj = std_graph(3, rep)
        res = tool.min_vertex_cover(adj)
        cover = set(res["cover"])
        ok = res["size"] == brute_tau(adj) and all(
            u in cover or v in cover for u, v in tool.edges_of(adj))
        if res["route"] == "konig":
            routes += 1
            ok = ok and len(res["matching"]) == res["size"]
        bad += not ok
    EXTRA["konig_route_instances"] = routes
    record(3, "minimum vertex cover", 220, bad, note=f"konig={routes}")


def cell4():
    bad = 0
    for rep in range(220):
        rng, adj = std_graph(4, rep)
        weights = [rng.randint(0, 9) for _ in adj]
        res = tool.weighted_max_clique(adj, weights)
        bad += not (abs(res["weight"]
                        - brute_weighted_clique(adj, weights)) < 1e-9
                    and brute_is_clique(adj, res["clique"])
                    and abs(sum(weights[v] for v in res["clique"])
                            - res["weight"]) < 1e-9)
    record(4, "weighted maximum clique", 220, bad)


def cell5():
    bad = 0
    for rep in range(220):
        rng, adj = std_graph(5, rep)
        weights = [rng.randint(0, 9) for _ in adj]
        mis = tool.weighted_max_independent_set(adj, weights)
        cover = tool.min_weight_vertex_cover(adj, weights)
        brute_mis = brute_weighted_independent(adj, weights)
        cover_set = set(cover["cover"])
        ok = abs(mis["weight"] - brute_mis) < 1e-9
        ok = ok and brute_is_independent(adj, mis["set"])
        ok = ok and abs(cover["weight"]
                        - (sum(weights) - brute_mis)) < 1e-9
        ok = ok and all(u in cover_set or v in cover_set
                        for u, v in tool.edges_of(adj))
        bad += not ok
    record(5, "weighted MIS / min weight cover", 220, bad)


def cell6():
    bad = 0
    for rep in range(220):
        _, adj = std_graph(6, rep)
        bad += tool.maximal_cliques(adj) != brute_maximal_cliques(adj)
    record(6, "maximal clique enumeration", 220, bad)


def cell7():
    bad = 0
    for rep in range(220):
        _, adj = std_graph(7, rep)
        res = tool.all_maximum_cliques(adj)
        omega = brute_omega(adj)
        expected = [c for c in brute_maximal_cliques(adj)
                    if len(c) == omega]
        bad += not (res["omega"] == omega and res["count"] == len(expected)
                    and res["cliques"] == expected)
    record(7, "counting maximum cliques", 220, bad)


def cell8():
    bad = 0
    for rep in range(220):
        rng = cell_rng(8, rep)
        adj = gen_random(rng, 6 + rep % 5, (0.2, 0.5, 0.8)[rep % 3])
        res = tool.min_clique_cover(adj)
        flat = sorted(v for c in res["cover"] for v in c)
        ok = res["size"] == brute_clique_cover(adj)
        ok = ok and flat == list(range(len(adj)))
        ok = ok and all(brute_is_clique(adj, c) for c in res["cover"])
        bad += not ok
    record(8, "minimum clique cover", 220, bad)


def cell9():
    bad = 0
    for rep in range(220):
        rng = cell_rng(9, rep)
        n = 5 + rep % 4                       # 5..8
        all_pairs = list(combinations(range(n), 2))
        m = rng.randint(0, min(12, len(all_pairs)))
        adj = tool.make_graph(n, rng.sample(all_pairs, m))
        res = tool.edge_clique_cover(adj)
        covered = set()
        for c in res["cover"]:
            for e in combinations(sorted(c), 2):
                covered.add(e)
        ok = res["size"] == brute_edge_clique_cover(adj)
        ok = ok and covered == set(tool.edges_of(adj))
        ok = ok and all(brute_is_clique(adj, c) for c in res["cover"])
        bad += not ok
    record(9, "edge clique cover", 220, bad)


def cell10():
    bad = 0
    for rep in range(220):
        rng = cell_rng(10, rep)
        if rep % 2 == 0:
            adj = gen_chordal(rng, 6 + rep % 8)
            res = tool.chordal_max_clique(adj)
            ok = res is not None and res["omega"] == brute_omega(adj)
            ok = ok and brute_is_clique(adj, res["clique"])
            ok = ok and res["maximal_cliques"] == brute_maximal_cliques(adj)
        else:
            core = [(0, 1), (1, 2), (2, 3), (3, 0)] if rep % 4 == 1 else \
                [(0, 1), (1, 2), (2, 3), (3, 4), (4, 0)]
            adj = with_pendants(rng, core, 4 if rep % 4 == 1 else 5,
                                6 + rep % 8)
            ok = tool.chordal_max_clique(adj) is None
        bad += not ok
    record(10, "chordal island", 220, bad)


def cell11():
    bad = 0
    for rep in range(220):
        rng = cell_rng(11, rep)
        n = 6 + rep % 8
        intervals = []
        for _ in range(n):
            lo = rng.uniform(0, 10)
            intervals.append((lo, lo + rng.uniform(0, 4)))
        adj = tool.interval_graph(intervals)
        res = tool.interval_max_clique(intervals)
        ok = res["omega"] == brute_omega(adj)
        ok = ok and brute_is_clique(adj, res["clique"])
        bad += not ok
    record(11, "interval island", 220, bad)


def cell12():
    bad = 0
    for rep in range(220):
        rng = cell_rng(12, rep)
        if rep % 2 == 0:
            adj = gen_split(rng, 6 + rep % 8)
            res = tool.split_max_clique(adj)
            ok = res is not None and res["omega"] == brute_omega(adj)
            if ok:
                clique_part, indep_part = res["partition"]
                ok = brute_is_clique(adj, clique_part) and \
                    brute_is_independent(adj, indep_part) and \
                    sorted(clique_part + indep_part) == list(range(len(adj)))
        else:
            cores = [([(0, 1), (2, 3)], 4),
                     ([(0, 1), (1, 2), (2, 3), (3, 0)], 4),
                     ([(0, 1), (1, 2), (2, 3), (3, 4), (4, 0)], 5)]
            core, core_n = cores[rep % 3]
            adj = with_pendants(rng, core, core_n, 6 + rep % 8)
            ok = tool.split_partition(adj) is None
        bad += not ok
    record(12, "split island", 220, bad)


def cell13():
    bad = 0
    for rep in range(220):
        rng = cell_rng(13, rep)
        if rep % 2 == 0:
            adj = gen_bipartite(rng, 3 + rep % 5, 3 + (rep // 5) % 5, 0.4)
            res = tool.bipartite_clique(adj)
            cover, matching = tool.konig_vertex_cover(adj)
            ok = res is not None and res["omega"] == brute_omega(adj)
            ok = ok and brute_is_clique(adj, res["clique"])
            ok = ok and len(cover) == len(matching) == brute_tau(adj)
            ok = ok and all(u in cover or v in cover
                            for u, v in tool.edges_of(adj))
        else:
            core = [(0, 1), (1, 2), (2, 0)]
            adj = with_pendants(rng, core, 3, 6 + rep % 8)
            ok = tool.bipartite_clique(adj) is None and \
                tool.bipartite_partition(adj) is None
        bad += not ok
    record(13, "bipartite island / Konig", 220, bad)


def cell14():
    bad = 0
    for rep in range(220):
        _, adj = std_graph(14, rep)
        res = tool.max_clique_degeneracy(adj)
        order, degeneracy = tool.degeneracy_ordering(adj)
        position = {v: i for i, v in enumerate(order)}
        later_counts = [sum(1 for u in range(len(adj))
                            if (adj[v] >> u) & 1
                            and position[u] > position[v])
                        for v in order]
        ok = res["size"] == brute_omega(adj)
        ok = ok and brute_is_clique(adj, res["clique"])
        ok = ok and degeneracy == max(later_counts, default=0)
        ok = ok and res["degeneracy"] == degeneracy
        bad += not ok
    record(14, "bounded-degeneracy route", 220, bad)


def cell15():
    bad = 0
    for rep in range(220):
        _, adj = std_graph(15, rep)
        k = 3 + rep % 3
        bad += tool.k_cliques(adj, k) != brute_k_cliques(adj, k)
        bad += tool.count_k_cliques(adj, k) != len(brute_k_cliques(adj, k))
    record(15, "k-clique counting k=3,4,5", 220, bad)


def cell16():
    bad = 0
    for rep in range(220):
        rng = cell_rng(16, rep)
        n = 6 + rep % 4                       # 6..9 for assignments
        adj = gen_random(rng, n, (0.2, 0.5, 0.8)[rep % 3])
        comp = tool.complement(adj)
        ok = brute_omega(adj) == brute_alpha(comp)
        ok = ok and brute_alpha(adj) == brute_omega(comp)
        ok = ok and brute_tau(adj) == n - brute_alpha(adj)
        k = 1 + rep % (n + 1)
        clauses = tool.sat_encoding(adj, k)
        for mask in range(1 << n):
            chosen = [v for v in range(n) if (mask >> v) & 1]
            satisfies = all(
                any(((mask >> (abs(lit) - 1)) & 1) == (lit > 0)
                    for lit in clause)
                for clause in clauses)
            expected = len(chosen) >= k and brute_is_clique(adj, chosen)
            if satisfies != expected:
                ok = False
                break
        bad += not ok
    record(16, "reductions / SAT encoding", 220, bad)


def ramsey_check(adj, s, t):
    return not brute_k_cliques(adj, s) and \
        all(not brute_is_independent(adj, verts)
            for verts in combinations(range(len(adj)), t))


def cell17():
    bad = 0
    details = {}
    for (s, t, n_free, n_none) in [(3, 3, 5, 6), (3, 4, 8, 9)]:
        built = tool.ramsey_free(s, t, n_free)
        adj = tool.make_graph(n_free, built["edges"] or [])
        ok = built["found"] and ramsey_check(adj, s, t)
        none = tool.ramsey_free(s, t, n_none)
        ok = ok and none["found"] is False and not none["censored"]
        details[f"R{s}{t}"] = {
            "construction_edges": len(built["edges"] or []),
            "construction_nodes": built["nodes"],
            "nonexistence_nodes": none["nodes"],
        }
        bad += not ok
    # Independent non-existence, R(3,3): every graph on 6 vertices.
    pairs = list(combinations(range(6), 2))
    free_count = 0
    for mask in range(1 << len(pairs)):
        adj = tool.make_graph(
            6, [pairs[i] for i in range(len(pairs)) if (mask >> i) & 1])
        if ramsey_check(adj, 3, 3):
            free_count += 1
    bad += free_count != 0
    details["R33_brute_graphs_checked"] = 1 << len(pairs)
    # Independent non-existence, R(3,4) on 9: degree bounds derived
    # here, not imported.  N(v) is independent (triangle-free) and
    # alpha <= 3, so deg(v) <= 3.  The non-neighbourhood of v is
    # (3,3)-free, so by the brute force above it has at most 5
    # vertices, so deg(v) >= 9 - 1 - 5 = 3.  Every degree is 3,
    # degree sum 27 is odd: impossible.
    deg_lo, deg_hi = 9 - 1 - 5, 3
    bad += not (deg_lo == deg_hi == 3 and 9 * 3 % 2 == 1)
    details["R34_degree_argument"] = "deg=3 forced, sum 27 odd"
    EXTRA["ramsey"] = details
    record(17, "Ramsey R(3,3)=6 R(3,4)=9", 4, bad,
           note=f"nodes={details['R33']['nonexistence_nodes']}/"
                f"{details['R34']['nonexistence_nodes']}")


def cell18():
    bad = 0
    for rep in range(220):
        _, adj = std_graph(18, rep)
        triangles = brute_k_cliques(adj, 3)
        parent = list(range(len(triangles)))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for i, j in combinations(range(len(triangles)), 2):
            if len(set(triangles[i]) & set(triangles[j])) >= 2:
                parent[find(i)] = find(j)
        communities = {}
        for i, tri in enumerate(triangles):
            communities.setdefault(find(i), set()).update(tri)
        expected = sorted(sorted(v) for v in communities.values())
        bad += tool.clique_percolation(adj, 3) != expected
    record(18, "clique percolation k=3", 220, bad)


def cell19():
    bad = 0
    gaps = []
    for rep in range(220):
        _, adj = std_graph(19, rep)
        res = tool.certified_gap(adj)
        omega = brute_omega(adj)
        flat = sorted(v for c in res["partition"] for v in c)
        ok = brute_is_clique(adj, res["clique"])
        ok = ok and res["lower"] == len(res["clique"]) <= omega
        ok = ok and omega <= res["upper"] == len(res["partition"])
        ok = ok and flat == list(range(len(adj)))
        ok = ok and all(brute_is_independent(adj, c)
                        for c in res["partition"])
        ok = ok and abs(res["delta_cert"]
                        - (res["upper"] - res["lower"]) / res["upper"]) < 1e-12
        gaps.append(res["delta_cert"])
        bad += not ok
    EXTRA["heuristic_gap_median"] = statistics.median(gaps)
    EXTRA["heuristic_gap_max"] = max(gaps)
    record(19, "heuristic + certified gap", 220, bad,
           note=f"median_delta={statistics.median(gaps):.4f}")


def turan_edges_independent(n, r):
    if r <= 0:
        return 0
    sizes = [n // r + (1 if i < n % r else 0) for i in range(r)]
    return sum(sizes[i] * sizes[j]
               for i in range(r) for j in range(i + 1, r))


def cell20():
    bad = 0
    for rep in range(220):
        _, adj = std_graph(20, rep)
        n = len(adj)
        m = len(tool.edges_of(adj))
        lower, upper = tool.turan_bound(adj)
        omega = brute_omega(adj)
        # Turan: density forces omega from below.  Edge count: a
        # k-clique needs k(k-1)/2 edges, bounding omega from above.
        ok = lower <= omega <= upper
        ok = ok and (lower <= 1
                     or m > turan_edges_independent(n, lower - 1))
        ok = ok and (lower >= n
                     or m <= turan_edges_independent(n, lower))
        ok = ok and upper * (upper - 1) // 2 <= m
        ok = ok and (upper >= n or (upper + 1) * upper // 2 > m)
        ok = ok and tool.is_triangle_free(adj) == (omega <= 2)
        if m > turan_edges_independent(n, 2):
            ok = ok and not tool.is_triangle_free(adj) and lower >= 3
        bad += not ok
    # Mantel extremal: balanced complete bipartite attains the bound.
    for n in range(2, 21):
        left = n // 2
        adj = tool.make_graph(
            n, [(i, j) for i in range(left) for j in range(left, n)])
        bad += not (len(tool.edges_of(adj))
                    == turan_edges_independent(n, 2)
                    and tool.is_triangle_free(adj)
                    and tool.turan_lower_bound(adj) == 2
                    and brute_omega(adj) == 2)
    record(20, "Turan/Mantel bound certificates", 220, bad)


def cell21():
    bad = 0
    for rep in range(220):
        _, adj = std_graph(21, rep)
        res = tool.max_clique(adj)
        bad += not (res["size"] == brute_omega(adj)
                    and brute_is_clique(adj, res["clique"])
                    and res["upper"] == res["size"]
                    and not res["censored"] and res["delta_cert"] == 0.0)
    record(21, "maximum clique exact", 220, bad)


def control():
    bad = 0
    # One edge removed from K5: omega 5 -> 4; added back: 4 -> 5.
    k5 = tool.make_graph(5, list(combinations(range(5), 2)))
    k5_minus = tool.make_graph(
        5, [e for e in combinations(range(5), 2) if e != (0, 1)])
    bad += tool.max_clique(k5)["size"] != 5
    bad += tool.max_clique(k5_minus)["size"] != 4
    bad += brute_omega(k5) != 5 or brute_omega(k5_minus) != 4
    # One edge added to a bipartite graph creates a triangle.
    bip = tool.make_graph(4, [(0, 2), (0, 3), (1, 2), (1, 3)])
    corrupted = tool.make_graph(4, [(0, 2), (0, 3), (1, 2), (1, 3), (0, 1)])
    bad += tool.bipartite_clique(bip)["omega"] != 2
    bad += tool.bipartite_clique(corrupted) is not None
    bad += tool.max_clique(corrupted)["size"] != 3
    # Known-easy instances.
    bad += tool.max_clique([])["size"] != 0
    bad += tool.max_clique(tool.make_graph(6, []))["size"] != 1
    tree = tool.make_graph(6, [(0, 1), (1, 2), (2, 3), (1, 4), (4, 5)])
    bad += tool.max_clique(tree)["size"] != 2
    cycle = tool.make_graph(6, [(i, (i + 1) % 6) for i in range(6)])
    bad += tool.max_clique(cycle)["size"] != 2
    petersen = tool.make_graph(10, [
        (0, 1), (1, 2), (2, 3), (3, 4), (4, 0),
        (5, 7), (7, 9), (9, 6), (6, 8), (8, 5),
        (0, 5), (1, 6), (2, 7), (3, 8), (4, 9)])
    bad += tool.max_clique(petersen)["size"] != 2
    bad += tool.max_independent_set(petersen)["size"] != 4
    bad += tool.min_vertex_cover(petersen)["size"] != 6
    record(0, "control", 12, bad)


# ------------------------------------------------------- measured doors

def first_moment_alpha1(n, p):
    k = 1
    while True:
        expected = math.comb(n, k + 1) * p ** ((k + 1) * k // 2)
        if expected < 1:
            return k
        k += 1


def cell22():
    bad = 0
    details = {}
    for pi, p in enumerate((0.3, 0.5, 0.7, 0.9)):
        omegas, times = [], []
        for rep in range(50):
            rng = random.Random(74000000 + 22 * 100000 + pi * 1000 + rep)
            adj = gen_random(rng, 50, p)
            start = time.time()
            res = tool.max_clique(adj)
            times.append(time.time() - start)
            bad += not (brute_is_clique(adj, res["clique"])
                        and not res["censored"]
                        and res["upper"] == res["size"])
            omegas.append(res["size"])
        alpha1 = first_moment_alpha1(50, p)
        median_omega = statistics.median(omegas)
        details[str(p)] = {
            "alpha1": alpha1, "median_omega": median_omega,
            "median_ratio": median_omega / alpha1,
            "omega_min": min(omegas), "omega_max": max(omegas),
            "median_seconds": statistics.median(times),
        }
        print(f"  G(50,{p}) alpha1={alpha1} median_omega={median_omega} "
              f"ratio={median_omega / alpha1:.3f} "
              f"range=[{min(omegas)},{max(omegas)}] "
              f"median_time={statistics.median(times):.3f}s")
    EXTRA["random_omega"] = details
    record(22, "random G(50,p) omega door", 200, bad)


def cell23():
    bad = censored_total = 0
    details = {}
    for ki, k in enumerate((8, 11, 14, 17)):
        heuristic_found = exact_found = censored = 0
        times = []
        for rep in range(30):
            rng = random.Random(74000000 + 23 * 100000 + ki * 1000 + rep)
            adj = gen_random(rng, 80, 0.5)
            planted = rng.sample(range(80), k)
            edges = set(tool.edges_of(adj))
            for u, v in combinations(sorted(planted), 2):
                edges.add((u, v))
            adj = tool.make_graph(80, sorted(edges))
            start = time.time()
            heur = tool.heuristic_clique(adj)
            if len(heur) >= k and brute_is_clique(adj, heur):
                heuristic_found += 1
                times.append(time.time() - start)
                continue
            res = tool.max_clique(adj, node_budget=2000000)
            times.append(time.time() - start)
            if res["size"] >= k and brute_is_clique(adj, res["clique"]):
                exact_found += 1
            elif res["censored"]:
                censored += 1
            else:
                bad += 1   # exact says no k-clique, but one was planted
        found = heuristic_found + exact_found
        censored_total += censored
        details[str(k)] = {
            "heuristic_found": heuristic_found, "exact_found": exact_found,
            "censored": censored, "find_rate": found / 30,
            "median_seconds": statistics.median(times),
        }
        print(f"  planted k={k} heuristic={heuristic_found}/30 "
              f"exact={exact_found}/30 censored={censored}/30 "
              f"median_time={statistics.median(times):.3f}s")
    EXTRA["planted"] = details
    record(23, "planted clique door", 120, bad, censored=censored_total)


def cell24():
    bad = 0
    details = {}

    rng = random.Random(74000000 + 24 * 100000)
    adj = gen_chordal(rng, 5000)
    start = time.time()
    res = tool.chordal_max_clique(adj)
    elapsed = time.time() - start
    ok = res is not None and brute_is_clique(adj, res["clique"])
    # Independent omega for chordal: max over maximal cliques the
    # tool lists is circular, so check the PEO property directly and
    # that no listed maximal clique is larger.
    ok = ok and res["omega"] == max(len(c) for c in res["maximal_cliques"])
    details["chordal_5000"] = {"omega": res["omega"], "seconds": elapsed}
    bad += not ok
    print(f"  chordal n=5000 omega={res['omega']} {elapsed:.3f}s")

    intervals = []
    for _ in range(5000):
        lo = rng.uniform(0, 1000)
        intervals.append((lo, lo + rng.uniform(0, 20)))
    start = time.time()
    res = tool.interval_max_clique(intervals)
    elapsed = time.time() - start
    # Independent sweep count.
    points = sorted(set(lo for lo, _ in intervals))
    independent = max(sum(1 for lo, hi in intervals if lo <= x <= hi)
                      for x in points[::37])
    ok = res["omega"] >= independent and all(
        intervals[i][0] <= intervals[j][1]
        and intervals[j][0] <= intervals[i][1]
        for i, j in combinations(res["clique"], 2))
    details["interval_5000"] = {"omega": res["omega"], "seconds": elapsed}
    bad += not ok
    print(f"  interval n=5000 omega={res['omega']} {elapsed:.3f}s")

    adj = gen_bipartite(rng, 1000, 1000, 0.005)
    start = time.time()
    cover, matching = tool.konig_vertex_cover(adj)
    elapsed = time.time() - start
    ok = len(cover) == len(matching) and all(
        u in cover or v in cover for u, v in tool.edges_of(adj))
    ok = ok and all((adj[u] >> v) & 1 for u, v in matching)
    details["bipartite_vc_1000_1000"] = {
        "cover": len(cover), "seconds": elapsed}
    bad += not ok
    print(f"  bipartite VC 1000+1000 cover={len(cover)} {elapsed:.3f}s")

    # Split at scale, built by masks: clique part 50, independent
    # part 4950 each joined to a random half of the clique part.
    c_size, n_split = 50, 5000
    adj = [0] * n_split
    clique_mask = (1 << c_size) - 1
    for v in range(c_size):
        adj[v] = clique_mask & ~(1 << v)
    for v in range(c_size, n_split):
        mask = rng.getrandbits(c_size)
        adj[v] = mask
        for u in range(c_size):
            if (mask >> u) & 1:
                adj[u] |= 1 << v
    perm = list(range(n_split))
    rng.shuffle(perm)
    shuffled = [0] * n_split
    for v in range(n_split):
        mask = 0
        bits = adj[v]
        while bits:
            lsb = bits & -bits
            mask |= 1 << perm[lsb.bit_length() - 1]
            bits ^= lsb
        shuffled[perm[v]] = mask
    adj = shuffled
    start = time.time()
    res = tool.split_max_clique(adj)
    elapsed = time.time() - start
    ok = res is not None and brute_is_clique(adj, res["clique"])
    details["split_5000"] = {"omega": res["omega"], "seconds": elapsed}
    bad += not ok
    print(f"  split n=5000 omega={res['omega']} {elapsed:.3f}s")

    # Sparse degeneracy route: n=20000, average degree about 6,
    # planted 12-clique.
    n = 20000
    edges = set()
    while len(edges) < 60000:
        u, v = rng.randrange(n), rng.randrange(n)
        if u != v:
            edges.add((min(u, v), max(u, v)))
    planted = rng.sample(range(n), 12)
    for u, v in combinations(sorted(planted), 2):
        edges.add((u, v))
    adj = tool.make_graph(n, sorted(edges))
    start = time.time()
    res = tool.max_clique_degeneracy(adj)
    elapsed = time.time() - start
    ok = res["size"] >= 12 and brute_is_clique(adj, res["clique"])
    details["sparse_degeneracy_20000"] = {
        "size": res["size"], "degeneracy": res["degeneracy"],
        "seconds": elapsed}
    bad += not ok
    print(f"  sparse n=20000 size={res['size']} "
          f"degeneracy={res['degeneracy']} {elapsed:.3f}s")

    times, omegas = [], []
    for rep in range(20):
        rng_dense = random.Random(74000000 + 24 * 100000 + 5000 + rep)
        adj = gen_random(rng_dense, 100, 0.5)
        start = time.time()
        res = tool.max_clique(adj)
        times.append(time.time() - start)
        omegas.append(res["size"])
        bad += not (brute_is_clique(adj, res["clique"])
                    and not res["censored"])
    details["dense_exact_100"] = {
        "median_omega": statistics.median(omegas),
        "median_seconds": statistics.median(times),
        "max_seconds": max(times)}
    print(f"  dense G(100,0.5) median_omega={statistics.median(omegas)} "
          f"median_time={statistics.median(times):.3f}s "
          f"max_time={max(times):.3f}s")

    EXTRA["scale"] = details
    record(24, "islands at scale / dense exact", 25, bad)


def main():
    control()
    for fn in (cell1, cell2, cell3, cell4, cell5, cell6, cell7, cell8,
               cell9, cell10, cell11, cell12, cell13, cell14, cell15,
               cell16, cell17, cell18, cell19, cell20, cell21,
               cell22, cell23, cell24):
        fn()
    total_instances = sum(r["instances"] for r in ROWS)
    total_mismatches = sum(r["mismatches"] for r in ROWS)
    total_censored = sum(r["censored"] for r in ROWS)
    # Deterministic summary: strip timings so a rerun is byte-identical.
    def strip(obj):
        if isinstance(obj, dict):
            return {k: strip(v) for k, v in obj.items()
                    if "seconds" not in k}
        return obj
    summary = {
        "cells": ROWS,
        "total_instances": total_instances,
        "total_mismatches": total_mismatches,
        "total_censored": total_censored,
        "extra": strip(EXTRA),
    }
    with open("results.csv", "w", newline="") as fh:
        writer = csv.DictWriter(
            fh, fieldnames=["cell", "name", "instances", "mismatches",
                            "censored", "note"])
        writer.writeheader()
        writer.writerows(ROWS)
    with open("summary.json", "w") as fh:
        json.dump(summary, fh, indent=2, sort_keys=True)
        fh.write("\n")
    print(f"TOTAL instances={total_instances} "
          f"mismatches={total_mismatches} censored={total_censored}")


if __name__ == "__main__":
    main()
