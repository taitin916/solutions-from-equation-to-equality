#!/usr/bin/env python3
"""Independent verification of the graph colouring family tool.

Brute force here is written separately from graph_coloring.py:
fixed-order assignment enumeration, subset enumeration for cliques
and independent sets, and the subset-DP definition of chi/omega on
induced subgraphs. Every number in REPORT-AR.md comes from running
this file. Deterministic outputs: results.csv, summary.json
(timings are printed, not stored, so a rerun is byte-identical).
"""
import csv
import itertools
import json
import math
import random
import statistics
import time
from pathlib import Path

import graph_coloring as gc

HERE = Path(__file__).resolve().parent
ROWS = []
SUMMARY = {}


def record(cell, instances, mismatches, censored=0, note=""):
    ROWS.append({"cell": cell, "instances": instances,
                 "mismatches": mismatches, "censored": censored,
                 "note": note})
    print(f"cell {cell}: {instances} instances, {mismatches} mismatches, "
          f"{censored} censored {note}")


# ------------------------------------------------------- brute references

def brute_adj(n, edges):
    adj = [set() for _ in range(n)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    return adj


def brute_k_colourable(n, edges, k, lists=None):
    adj = brute_adj(n, edges)
    order = sorted(range(n), key=lambda v: -len(adj[v]))
    colour = [-1] * n
    domains = lists or [list(range(k)) for _ in range(n)]

    def go(i):
        if i == n:
            return list(colour)
        v = order[i]
        used = {colour[u] for u in adj[v] if colour[u] != -1}
        for c in domains[v]:
            if c not in used:
                colour[v] = c
                found = go(i + 1)
                if found is not None:
                    return found
                colour[v] = -1
        return None

    return go(0)


def brute_chi(n, edges):
    if n == 0:
        return 0
    for k in range(1, n + 1):
        if brute_k_colourable(n, edges, k) is not None:
            return k
    return n


def brute_chi_fc(n, edges):
    """Brute chi by k-decisions with domain forward checking,
    fixed colour order, most-constrained vertex (reference only)."""
    adj = brute_adj(n, edges)
    for k in range(1, n + 1):
        domains = [set(range(k)) for _ in range(n)]
        colour = [-1] * n

        def go(done):
            if done == n:
                return True
            v = min((x for x in range(n) if colour[x] == -1),
                    key=lambda x: len(domains[x]))
            for c in sorted(domains[v]):
                colour[v] = c
                removed, ok = [], True
                for u in adj[v]:
                    if colour[u] == -1 and c in domains[u]:
                        domains[u].discard(c)
                        removed.append(u)
                        if not domains[u]:
                            ok = False
                if ok and go(done + 1):
                    return True
                for u in removed:
                    domains[u].add(c)
                colour[v] = -1
            return False

        if go(0):
            return k
    return n


def brute_omega(n, edges):
    adj = brute_adj(n, edges)
    for r in range(n, 0, -1):
        for verts in itertools.combinations(range(n), r):
            if all(b in adj[a] for a, b in itertools.combinations(verts, 2)):
                return r
    return 0


def brute_count(n, edges, k):
    adj = brute_adj(n, edges)
    colour = [-1] * n
    total = [0]

    def go(v):
        if v == n:
            total[0] += 1
            return
        used = {colour[u] for u in adj[v] if colour[u] != -1}
        for c in range(k):
            if c not in used:
                colour[v] = c
                go(v + 1)
                colour[v] = -1

    go(0)
    return total[0]


def valid(n, edges, colouring):
    return (colouring is not None and len(colouring) == n and
            all(colouring[u] != colouring[v] for u, v in edges))


def rand_instance(cell, rep, n_lo=6, n_hi=14):
    rng = random.Random(73000000 + cell * 100000 + rep)
    n = rng.randint(n_lo, n_hi)
    p = rng.choice([0.15, 0.3, 0.5, 0.7])
    return gc.random_graph(n, p, rng), rng


# ------------------------------------------------------------------- cells

def cell01_bipartite():
    bad = 0
    for rep in range(220):
        (n, edges), rng = rand_instance(1, rep)
        if rep % 2 == 0:  # planted bipartite half
            side = [rng.random() < 0.5 for _ in range(n)]
            edges = [(u, v) for u, v in edges if side[u] != side[v]]
        ok, result = gc.is_bipartite(n, edges)
        truth = brute_chi(n, edges) <= 2 if edges else True
        if ok != truth:
            bad += 1
        elif ok and not valid(n, edges, result):
            bad += 1
        elif not ok:
            cyc = result
            edge_set = {frozenset(e) for e in edges}
            ring = all(frozenset((cyc[i], cyc[(i + 1) % len(cyc)])) in edge_set
                       for i in range(len(cyc)))
            if len(cyc) % 2 == 0 or not ring:
                bad += 1
    record(1, 220, bad, note="bipartite + odd-cycle certificate")


def brute_chordal(n, edges):
    adj = brute_adj(n, edges)
    for r in range(4, n + 1):
        for verts in itertools.combinations(range(n), r):
            deg = {v: sum(1 for u in verts if u in adj[v]) for v in verts}
            if all(d == 2 for d in deg.values()):
                # induced 2-regular: a disjoint union of cycles; chordal
                # fails iff one component has length >= 4 (all do, r>=4,
                # unless it is two triangles etc. -- check components)
                seen, bad = set(), False
                for s in verts:
                    if s in seen:
                        continue
                    comp, stack = [], [s]
                    seen.add(s)
                    while stack:
                        x = stack.pop()
                        comp.append(x)
                        for u in verts:
                            if u in adj[x] and u not in seen:
                                seen.add(u)
                                stack.append(u)
                    if len(comp) >= 4:
                        bad = True
                if bad:
                    return False
    return True


def cell02_chordal():
    bad = 0
    for rep in range(220):
        rng = random.Random(73000000 + 2 * 100000 + rep)
        if rep % 2 == 0:
            n = rng.randint(8, 40)
            n, edges = gc.random_chordal(n, rng.choice([0.3, 0.6, 0.9]), rng)
            ok, colouring, _ = gc.chordal(n, edges)
            adj = brute_adj(n, edges)
            omega_peo = max(1 + sum(1 for u in adj[v] if u > v)
                            for v in range(n))
            if not ok or not valid(n, edges, colouring) or \
                    max(colouring) + 1 != omega_peo:
                bad += 1
        else:
            n = rng.randint(6, 10)
            n, edges = gc.random_graph(n, rng.choice([0.3, 0.5]), rng)
            ok, colouring, _ = gc.chordal(n, edges)
            if ok != brute_chordal(n, edges):
                bad += 1
            elif ok and (not valid(n, edges, colouring) or
                         max(colouring) + 1 != brute_chi(n, edges)):
                bad += 1
    record(2, 220, bad, note="chordal MCS recognition + optimal colouring")


def cell03_bounds():
    bad = 0
    for rep in range(220):
        (n, edges), _ = rand_instance(3, rep)
        chi = brute_chi(n, edges)
        order, d = gc.degeneracy_order(n, edges)
        colourings = [gc.greedy_colouring(n, edges, order[::-1]),
                      gc.dsatur_heuristic(n, edges),
                      gc.greedy_colouring(n, edges, list(range(n)))]
        if not valid(n, edges, colourings[0]) or \
                max(colourings[0]) + 1 > d + 1:
            bad += 1
        for c in colourings:
            if not valid(n, edges, c) or max(c) + 1 < chi:
                bad += 1
    record(3, 220, bad, note="degeneracy / greedy / DSATUR upper bounds")


def cell04_clique():
    bad = 0
    for rep in range(220):
        (n, edges), _ = rand_instance(4, rep)
        clique = gc.max_clique(n, edges)
        adj = brute_adj(n, edges)
        is_clique = all(b in adj[a]
                        for a, b in itertools.combinations(clique, 2))
        if not is_clique or len(clique) != brute_omega(n, edges):
            bad += 1
    record(4, 220, bad, note="maximum clique exact")


def cell05_chi():
    bad = cens = 0
    for rep in range(220):
        (n, edges), _ = rand_instance(5, rep, 8, 13)
        result = gc.chromatic_number(n, edges)
        cens += result["censored"]
        if result["chi"] != brute_chi(n, edges) or \
                not valid(n, edges, result["colouring"]) or \
                result["lower"] != brute_omega(n, edges):
            bad += 1
    record(5, 220, bad, cens, "chromatic number exact DSATUR B&B")


def cell06_k_precolour():
    bad = 0
    for rep in range(220):
        (n, edges), rng = rand_instance(6, rep, 6, 12)
        k = rng.randint(2, 5)
        pre = {}
        if rep % 2 == 0:
            for v in rng.sample(range(n), rng.randint(1, 3)):
                pre[v] = rng.randrange(k)
        colouring, _, cens = gc.k_colourable(n, edges, k, pre)
        lists = [[pre[v]] if v in pre else list(range(k)) for v in range(n)]
        truth = brute_k_colourable(n, edges, k, lists)
        if cens or (colouring is None) != (truth is None):
            bad += 1
        elif colouring is not None and (
                not valid(n, edges, colouring) or
                any(colouring[v] != c for v, c in pre.items()) or
                max(colouring) >= k):
            bad += 1
    record(6, 220, bad, note="k-colourability + precolouring extension")


def cell07_list():
    bad = 0
    for rep in range(220):
        (n, edges), rng = rand_instance(7, rep, 6, 12)
        if rep % 2 == 0:  # 2-list polynomial island
            lists = [sorted(rng.sample(range(4), rng.randint(1, 2)))
                     for _ in range(n)]
            colouring = gc.two_list_colourable(n, edges, lists)
        else:
            lists = [sorted(rng.sample(range(5), rng.randint(2, 3)))
                     for _ in range(n)]
            colouring, _, cens = gc.list_colourable(n, edges, lists)
            if cens:
                bad += 1
                continue
        truth = brute_k_colourable(n, edges, 5, lists)
        if (colouring is None) != (truth is None):
            bad += 1
        elif colouring is not None and (
                not valid(n, edges, colouring) or
                any(colouring[v] not in lists[v] for v in range(n))):
            bad += 1
    record(7, 220, bad, note="list colouring exact + 2-list island")


def cell08_counting():
    bad = 0
    for rep in range(220):
        rng = random.Random(73000000 + 8 * 100000 + rep)
        n = rng.randint(5, 10)
        n, edges = gc.random_graph(n, rng.choice([0.2, 0.4, 0.6]), rng)
        for k in (2, 3, 4):
            if gc.count_colourings(n, edges, k) != brute_count(n, edges, k):
                bad += 1
        if rep < 60:
            coeffs = gc.chromatic_polynomial(n, edges)
            for k in range(0, 7):
                value = sum(a * k ** i for i, a in enumerate(coeffs))
                if value != brute_count(n, edges, k):
                    bad += 1
    # known closed forms
    n, e = gc.complete_graph(6)
    if gc.chromatic_polynomial(n, e) != [0, -120, 274, -225, 85, -15, 1]:
        bad += 1
    n, e = gc.cycle_graph(7)
    for k in range(2, 6):
        if gc.count_colourings(n, e, k) != (k - 1) ** 7 - (k - 1):
            bad += 1
    record(8, 220, bad, note="counting + chromatic polynomial")


def cell09_fractional():
    bad = 0
    known = [(gc.cycle_graph(5), 2.5), (gc.petersen_graph(), 2.5),
             (gc.complete_graph(5), 5.0), (gc.cycle_graph(6), 2.0),
             (gc.empty_graph(4), 1.0)]
    for (n, edges), expected in known:
        if abs(gc.fractional_chromatic(n, edges)["value"] - expected) > 1e-6:
            bad += 1
    for rep in range(220):
        (n, edges), _ = rand_instance(9, rep, 6, 12)
        result = gc.fractional_chromatic(n, edges)
        value, dual, primal = result["value"], result["dual"], result["primal"]
        adj = brute_adj(n, edges)
        # dual certificate: every independent set sums to <= 1
        adj_mask = [0] * n
        for a, b in edges:
            adj_mask[a] |= 1 << b
            adj_mask[b] |= 1 << a
        indep = [True] * (1 << n)
        dual_sum = [0.0] * (1 << n)
        for mask in range(1, 1 << n):
            lsb = mask & -mask
            x = lsb.bit_length() - 1
            rest = mask ^ lsb
            indep[mask] = indep[rest] and not (adj_mask[x] & rest)
            dual_sum[mask] = dual_sum[rest] + dual[x]
            if indep[mask] and dual_sum[mask] > 1 + 1e-6:
                bad += 1
        if abs(sum(dual) - value) > 1e-6 or min(dual) < -1e-9:
            bad += 1
        # primal certificate: weights cover every vertex, sum = value
        cover = [sum(w for s, w in primal.items() if v in s)
                 for v in range(n)]
        if min(cover) < 1 - 1e-6 or abs(sum(primal.values()) - value) > 1e-6:
            bad += 1
        if not (brute_omega(n, edges) - 1e-6 <= value
                <= brute_chi(n, edges) + 1e-6):
            bad += 1
    record(9, 220, bad, note="fractional chi, both LP certificates")


def brute_edge_chi(n, edges):
    m = len(edges)
    if m == 0:
        return 0
    adj = brute_adj(n, edges)
    delta = max(len(adj[v]) for v in range(n))
    for k in (delta, delta + 1):
        colour = [-1] * m

        def go(i):
            if i == m:
                return True
            used = {colour[j] for j in range(m)
                    if colour[j] != -1 and set(edges[j]) & set(edges[i])}
            for c in range(k):
                if c not in used:
                    colour[i] = c
                    if go(i + 1):
                        return True
                    colour[i] = -1
            return False

        if go(0):
            return k
    return delta + 1  # Vizing: unreachable


def cell10_edge():
    bad = cens = 0
    classes = {1: 0, 2: 0}
    for rep in range(220):
        rng = random.Random(73000000 + 10 * 100000 + rep)
        n = rng.randint(5, 9)
        n, edges = gc.random_graph(n, rng.choice([0.3, 0.5, 0.7]), rng)
        edges = edges[:11]
        result = gc.edge_colouring(n, edges)
        cens += result["censored"]
        classes[result["class"]] += 1
        colouring = result["colouring"]
        ok = all(colouring[i] != colouring[j]
                 for i in range(len(edges)) for j in range(i + 1, len(edges))
                 if set(edges[i]) & set(edges[j]))
        if not ok or result["chi_prime"] != brute_edge_chi(n, edges) or \
                result["chi_prime"] not in (result["delta"],
                                            result["delta"] + 1):
            bad += 1
    SUMMARY["edge_classes"] = classes
    record(10, 220, bad, cens, f"edge colouring exact, Vizing classes {classes}")


def cell11_bipartite_edge():
    bad = 0
    for rep in range(220):
        rng = random.Random(73000000 + 11 * 100000 + rep)
        nl, nr = rng.randint(3, 30), rng.randint(3, 30)
        n = nl + nr
        p = rng.choice([0.1, 0.25, 0.5])
        edges = [(i, nl + j) for i in range(nl) for j in range(nr)
                 if rng.random() < p]
        result = gc.bipartite_edge_colouring(n, edges, range(nl))
        adj = brute_adj(n, edges)
        delta = max((len(adj[v]) for v in range(n)), default=0)
        ok = len(result) == len(edges) and all(
            result[i] != result[j]
            for i in range(len(edges)) for j in range(i + 1, len(edges))
            if set(edges[i]) & set(edges[j]))
        if not ok or (edges and max(result.values()) + 1 > delta):
            bad += 1
    record(11, 220, bad, note="Koenig bipartite edge colouring, Delta colours")


def cell12_total():
    bad = 0
    for rep in range(200):
        rng = random.Random(73000000 + 12 * 100000 + rep)
        n = rng.randint(4, 7)
        n, edges = gc.random_graph(n, rng.choice([0.3, 0.5, 0.8]), rng)
        result = gc.total_colouring(n, edges)
        # brute over elements with independently built constraints
        m = len(edges)
        cons = list(edges)
        for i, (u, v) in enumerate(edges):
            cons += [(u, n + i), (v, n + i)]
            cons += [(n + i, n + j) for j in range(i + 1, m)
                     if set(edges[i]) & set(edges[j])]
        if result["chi"] != brute_chi(n + m, cons) or \
                not valid(n + m, cons, result["colouring"]):
            bad += 1
    record(12, 200, bad, note="total colouring exact")


def brute_equitable(n, edges, k):
    adj = brute_adj(n, edges)
    cap = -(-n // k)
    floor = n // k
    colour = [-1] * n
    sizes = [0] * k
    order = sorted(range(n), key=lambda x: -len(adj[x]))

    def go(i):
        if i == n:
            return list(colour) if all(s >= floor for s in sizes) else None
        v = order[i]
        used = {colour[u] for u in adj[v] if colour[u] != -1}
        for c in range(k):
            if c not in used and sizes[c] < cap:
                colour[v] = c
                sizes[c] += 1
                found = go(i + 1)
                if found is not None:
                    return found
                sizes[c] -= 1
                colour[v] = -1
        return None

    return go(0)


def cell13_equitable():
    bad = 0
    for rep in range(200):
        (n, edges), rng = rand_instance(13, rep, 6, 11)
        k = rng.randint(2, 4)
        colouring, _, cens = gc.equitable_colouring(n, edges, k)
        truth = brute_equitable(n, edges, k)
        if cens or (colouring is None) != (truth is None):
            bad += 1
        elif colouring is not None and (
                not valid(n, edges, colouring) or
                any(colouring[v] != c for v, c in pre.items()) or
                max(colouring) >= k):
            bad += 1
    record(6, 220, bad, note="k-colourability + precolouring extension")


def cell07_list():
    bad = 0
    for rep in range(220):
        (n, edges), rng = rand_instance(7, rep, 6, 12)
        if rep % 2 == 0:  # 2-list polynomial island
            lists = [sorted(rng.sample(range(4), rng.randint(1, 2)))
                     for _ in range(n)]
            colouring = gc.two_list_colourable(n, edges, lists)
        else:
            lists = [sorted(rng.sample(range(5), rng.randint(2, 3)))
                     for _ in range(n)]
            colouring, _, cens = gc.list_colourable(n, edges, lists)
            if cens:
                bad += 1
                continue
        truth = brute_k_colourable(n, edges, 5, lists)
        if (colouring is None) != (truth is None):
            bad += 1
        elif colouring is not None and (
                not valid(n, edges, colouring) or
                any(colouring[v] not in lists[v] for v in range(n))):
            bad += 1
    record(7, 220, bad, note="list colouring exact + 2-list island")


def cell08_counting():
    bad = 0
    for rep in range(220):
        rng = random.Random(73000000 + 8 * 100000 + rep)
        n = rng.randint(5, 10)
        n, edges = gc.random_graph(n, rng.choice([0.2, 0.4, 0.6]), rng)
        for k in (2, 3, 4):
            if gc.count_colourings(n, edges, k) != brute_count(n, edges, k):
                bad += 1
        if rep < 60:
            coeffs = gc.chromatic_polynomial(n, edges)
            for k in range(0, 7):
                value = sum(a * k ** i for i, a in enumerate(coeffs))
                if value != brute_count(n, edges, k):
                    bad += 1
    # known closed forms
    n, e = gc.complete_graph(6)
    if gc.chromatic_polynomial(n, e) != [0, -120, 274, -225, 85, -15, 1]:
        bad += 1
    n, e = gc.cycle_graph(7)
    for k in range(2, 6):
        if gc.count_colourings(n, e, k) != (k - 1) ** 7 - (k - 1):
            bad += 1
    record(8, 220, bad, note="counting + chromatic polynomial")


def cell09_fractional():
    bad = 0
    known = [(gc.cycle_graph(5), 2.5), (gc.petersen_graph(), 2.5),
             (gc.complete_graph(5), 5.0), (gc.cycle_graph(6), 2.0),
             (gc.empty_graph(4), 1.0)]
    for (n, edges), expected in known:
        if abs(gc.fractional_chromatic(n, edges)["value"] - expected) > 1e-6:
            bad += 1
    for rep in range(220):
        (n, edges), _ = rand_instance(9, rep, 6, 12)
        result = gc.fractional_chromatic(n, edges)
        value, dual, primal = result["value"], result["dual"], result["primal"]
        adj = brute_adj(n, edges)
        # dual certificate: every independent set sums to <= 1
        adj_mask = [0] * n
        for a, b in edges:
            adj_mask[a] |= 1 << b
            adj_mask[b] |= 1 << a
        indep = [True] * (1 << n)
        dual_sum = [0.0] * (1 << n)
        for mask in range(1, 1 << n):
            lsb = mask & -mask
            x = lsb.bit_length() - 1
            rest = mask ^ lsb
            indep[mask] = indep[rest] and not (adj_mask[x] & rest)
            dual_sum[mask] = dual_sum[rest] + dual[x]
            if indep[mask] and dual_sum[mask] > 1 + 1e-6:
                bad += 1
        if abs(sum(dual) - value) > 1e-6 or min(dual) < -1e-9:
            bad += 1
        # primal certificate: weights cover every vertex, sum = value
        cover = [sum(w for s, w in primal.items() if v in s)
                 for v in range(n)]
        if min(cover) < 1 - 1e-6 or abs(sum(primal.values()) - value) > 1e-6:
            bad += 1
        if not (brute_omega(n, edges) - 1e-6 <= value
                <= brute_chi(n, edges) + 1e-6):
            bad += 1
    record(9, 220, bad, note="fractional chi, both LP certificates")


def brute_edge_chi(n, edges):
    m = len(edges)
    if m == 0:
        return 0
    adj = brute_adj(n, edges)
    delta = max(len(adj[v]) for v in range(n))
    for k in (delta, delta + 1):
        colour = [-1] * m

        def go(i):
            if i == m:
                return True
            used = {colour[j] for j in range(m)
                    if colour[j] != -1 and set(edges[j]) & set(edges[i])}
            for c in range(k):
                if c not in used:
                    colour[i] = c
                    if go(i + 1):
                        return True
                    colour[i] = -1
            return False

        if go(0):
            return k
    return delta + 1  # Vizing: unreachable


def cell10_edge():
    bad = cens = 0
    classes = {1: 0, 2: 0}
    for rep in range(220):
        rng = random.Random(73000000 + 10 * 100000 + rep)
        n = rng.randint(5, 9)
        n, edges = gc.random_graph(n, rng.choice([0.3, 0.5, 0.7]), rng)
        edges = edges[:11]
        result = gc.edge_colouring(n, edges)
        cens += result["censored"]
        classes[result["class"]] += 1
        colouring = result["colouring"]
        ok = all(colouring[i] != colouring[j]
                 for i in range(len(edges)) for j in range(i + 1, len(edges))
                 if set(edges[i]) & set(edges[j]))
        if not ok or result["chi_prime"] != brute_edge_chi(n, edges) or \
                result["chi_prime"] not in (result["delta"],
                                            result["delta"] + 1):
            bad += 1
    SUMMARY["edge_classes"] = classes
    record(10, 220, bad, cens, f"edge colouring exact, Vizing classes {classes}")


def cell11_bipartite_edge():
    bad = 0
    for rep in range(220):
        rng = random.Random(73000000 + 11 * 100000 + rep)
        nl, nr = rng.randint(3, 30), rng.randint(3, 30)
        n = nl + nr
        p = rng.choice([0.1, 0.25, 0.5])
        edges = [(i, nl + j) for i in range(nl) for j in range(nr)
                 if rng.random() < p]
        result = gc.bipartite_edge_colouring(n, edges, range(nl))
        adj = brute_adj(n, edges)
        delta = max((len(adj[v]) for v in range(n)), default=0)
        ok = len(result) == len(edges) and all(
            result[i] != result[j]
            for i in range(len(edges)) for j in range(i + 1, len(edges))
            if set(edges[i]) & set(edges[j]))
        if not ok or (edges and max(result.values()) + 1 > delta):
            bad += 1
    record(11, 220, bad, note="Koenig bipartite edge colouring, Delta colours")


def cell12_total():
    bad = 0
    for rep in range(200):
        rng = random.Random(73000000 + 12 * 100000 + rep)
        n = rng.randint(4, 7)
        n, edges = gc.random_graph(n, rng.choice([0.3, 0.5, 0.8]), rng)
        result = gc.total_colouring(n, edges)
        # brute over elements with independently built constraints
        m = len(edges)
        cons = list(edges)
        for i, (u, v) in enumerate(edges):
            cons += [(u, n + i), (v, n + i)]
            cons += [(n + i, n + j) for j in range(i + 1, m)
                     if set(edges[i]) & set(edges[j])]
        if result["chi"] != brute_chi(n + m, cons) or \
                not valid(n + m, cons, result["colouring"]):
            bad += 1
    record(12, 200, bad, note="total colouring exact")


def brute_equitable(n, edges, k):
    adj = brute_adj(n, edges)
    cap = -(-n // k)
    floor = n // k
    colour = [-1] * n
    sizes = [0] * k
    order = sorted(range(n), key=lambda x: -len(adj[x]))

    def go(i):
        if i == n:
            return list(colour) if all(s >= floor for s in sizes) else None
        v = order[i]
        used = {colour[u] for u in adj[v] if colour[u] != -1}
        for c in range(k):
            if c not in used and sizes[c] < cap:
                colour[v] = c
                sizes[c] += 1
                found = go(i + 1)
                if found is not None:
                    return found
                sizes[c] -= 1
                colour[v] = -1
        return None

    return go(0)


def cell13_equitable():
    bad = 0
    for rep in range(200):
        (n, edges), rng = rand_instance(13, rep, 6, 11)
        k = rng.randint(2, 4)
        colouring, _, cens = gc.equitable_colouring(n, edges, k)
        truth = None
        for assign in itertools.product(range(k), repeat=n):
            sizes = [assign.count(c) for c in range(k)]
            if max(sizes) - min(sizes) <= 1 and valid(n, edges, list(assign)):
                truth = assign
                break
        if cens or (colouring is None) != (truth is None):
            bad += 1
        elif colouring is not None:
            sizes = [colouring.count(c) for c in range(k)]
            if not valid(n, edges, colouring) or \
                    max(sizes) - min(sizes) > 1:
                bad += 1
    record(13, 200, bad, note="equitable colouring exact")


def cell14_square():
    bad = 0
    for rep in range(200):
        (n, edges), _ = rand_instance(14, rep, 6, 10)
        adj = brute_adj(n, edges)
        sq = []
        for a, b in itertools.combinations(range(n), 2):
            if b in adj[a] or (adj[a] & adj[b]):
                sq.append((a, b))
        if gc.square_graph(n, edges) != sq:
            bad += 1
        result = gc.chromatic_number(n, gc.square_graph(n, edges))
        if result["chi"] != brute_chi(n, sq) or \
                not valid(n, sq, result["colouring"]):
            bad += 1
    record(14, 200, bad, note="square (distance-2) colouring")


def brute_perfect(n, edges):
    for r in range(1, n + 1):
        for verts in itertools.combinations(range(n), r):
            idx = {v: i for i, v in enumerate(verts)}
            sub = [(idx[u], idx[w]) for u, w in edges
                   if u in idx and w in idx]
            if brute_chi(r, sub) != brute_omega(r, sub):
                return False
    return True


def cell15_perfect():
    bad = 0
    for rep in range(200):
        rng = random.Random(73000000 + 15 * 100000 + rep)
        kind = rep % 4
        if kind == 0:
            n, edges = gc.split_graph(rng.randint(6, 11), rng)
            expected = True
        elif kind == 1:
            n, edges = gc.random_chordal(rng.randint(6, 11), 0.6, rng)
            expected = True
        elif kind == 2:
            n = rng.randint(6, 9)
            side = [rng.random() < 0.5 for _ in range(n)]
            _, edges = gc.random_graph(n, 0.5, rng)
            edges = [(u, v) for u, v in edges if side[u] != side[v]]
            expected = True
        else:
            n, edges = gc.random_graph(rng.randint(6, 9), 0.5, rng)
            expected = brute_perfect(n, edges)
        if gc.is_perfect_small(n, edges) != expected:
            bad += 1
    for n, edges, expected in [(5, gc.cycle_graph(5)[1], False),
                               (7, gc.cycle_graph(7)[1], False)]:
        if gc.is_perfect_small(n, edges) != expected:
            bad += 1
    comp7 = [(i, j) for i in range(7) for j in range(i + 1, 7)
             if (j - i) % 7 not in (1, 6)]
    if gc.is_perfect_small(7, comp7):
        bad += 1
    record(15, 203, bad, note="perfect graphs (split/chordal/bipartite +, "
                              "odd hole/antihole -)")


def cell16_mycielski_brooks():
    bad = 0
    facts = {}
    for k in (3, 4, 5):
        n, edges = gc.mycielski(k)
        chi = gc.chromatic_number(n, edges)["chi"]
        omega = len(gc.max_clique(n, edges))
        facts[f"M{k}"] = {"n": n, "chi": chi, "omega": omega}
        if chi != k or omega != 2:
            bad += 1
    SUMMARY["mycielski"] = facts
    checked = 0
    for rep in range(220):
        (n, edges), _ = rand_instance(16, rep, 6, 13)
        holds, chi, delta = gc.brooks_holds(n, edges)
        if not holds or chi != brute_chi(n, edges):
            bad += 1
        checked += 1
    record(16, checked + 3, bad, note=f"Mycielski {facts} + Brooks x220")


def cell17_reconfiguration():
    bad = 0
    for rep in range(200):
        rng = random.Random(73000000 + 17 * 100000 + rep)
        n = rng.randint(4, 8)
        n, edges = gc.random_graph(n, rng.choice([0.2, 0.4]), rng)
        k = rng.randint(3, 4)
        result = gc.reconfiguration(n, edges, k)
        all_colourings = []
        _adj = brute_adj(n, edges)
        _col = [-1] * n

        def _enum(v):
            if v == n:
                all_colourings.append(tuple(_col))
                return
            used = {_col[u] for u in _adj[v] if _col[u] != -1}
            for c in range(k):
                if c not in used:
                    _col[v] = c
                    _enum(v + 1)
                    _col[v] = -1

        _enum(0)
        index = {a: i for i, a in enumerate(all_colourings)}
        seen = [False] * len(all_colourings)
        comps = frozen = largest = 0
        for s in range(len(all_colourings)):
            if seen[s]:
                continue
            comps += 1
            size, stack = 0, [s]
            seen[s] = True
            while stack:
                x = stack.pop()
                size += 1
                a = all_colourings[x]
                nbrs = 0
                for v in range(n):
                    for c in range(k):
                        if c == a[v]:
                            continue
                        b = list(a)
                        b[v] = c
                        if tuple(b) in index:
                            nbrs += 1
                            if not seen[index[tuple(b)]]:
                                seen[index[tuple(b)]] = True
                                stack.append(index[tuple(b)])
                if nbrs == 0:
                    frozen += 1
            largest = max(largest, size)
        if (result["colourings"], result["components"], result["frozen"],
                result["largest_component"]) != \
                (len(all_colourings), comps, frozen, largest):
            bad += 1
    record(17, 200, bad, note="reconfiguration components + frozen")


def cell18_critical():
    bad = 0
    for rep in range(200):
        (n, edges), _ = rand_instance(18, rep, 5, 10)
        result = gc.criticality(n, edges)
        chi = brute_chi(n, edges)
        vc = all(brute_chi(n - 1, [(u if u < x else u - 1,
                                     v if v < x else v - 1)
                                    for u, v in edges if x not in (u, v)])
                 < chi for x in range(n))
        ec = bool(edges) and all(
            brute_chi(n, edges[:i] + edges[i + 1:]) < chi
            for i in range(len(edges)))
        if (result["chi"], result["vertex_critical"],
                result["edge_critical"]) != (chi, vc, ec):
            bad += 1
    for (n, edges), vc in [(gc.cycle_graph(5), True),
                           (gc.complete_graph(4), True),
                           (gc.petersen_graph(), False)]:
        if gc.criticality(n, edges)["vertex_critical"] != vc:
            bad += 1
    record(18, 203, bad, note="criticality (C5/K4 +, Petersen -)")


def cell19_planar():
    bad = 0
    for rep in range(200):
        rng = random.Random(73000000 + 19 * 100000 + rep)
        rows, cols = rng.randint(2, 7), rng.randint(2, 7)
        n, edges = gc.grid_diagonal_graph(rows, cols)
        if rep % 2:
            edges = [e for e in edges if rng.random() < 0.8]
        if rep % 5 == 4:
            n, edges = gc.wheel_graph(rng.randint(5, 12))
        colouring, _, cens = gc.k_colourable(n, edges, 4)
        if cens or not valid(n, edges, colouring):
            bad += 1
    record(19, 200, bad, note="planar instances 4-coloured (theorem cell)")


def cell20_random_chi():
    bad = cens = 0
    medians = {}
    for p in (0.1, 0.3, 0.5, 0.7):
        ratios, chis = [], []
        # first-moment independence prediction
        alpha1 = max(k for k in range(1, 29)
                     if math.comb(28, k) * (1 - p) ** (k * (k - 1) // 2) >= 1)
        for rep in range(50):
            rng = random.Random(73000000 + 20 * 100000 +
                                int(p * 100) * 1000 + rep)
            n, edges = gc.random_graph(28, p, rng)
            result = gc.chromatic_number(n, edges)
            cens += result["censored"]
            if not valid(n, edges, result["colouring"]):
                bad += 1
            chis.append(result["chi"])
            ratios.append(result["chi"] / (28 / alpha1))
        medians[str(p)] = {"median_chi": statistics.median(chis),
                           "alpha1": alpha1,
                           "prediction": round(28 / alpha1, 3),
                           "median_ratio": round(statistics.median(ratios), 3)}
    SUMMARY["random_chi"] = medians
    record(20, 200, bad, cens, f"G(28,p) chi vs first-moment {medians}")


def cell21_planted():
    bad = 0
    door = {}
    for c in (4, 6, 8, 10):
        found = cens = heuristic = 0
        for rep in range(50):
            rng = random.Random(73000000 + 21 * 100000 + c * 1000 + rep)
            n, edges, planted = gc.planted_colouring(60, 3, c, rng)
            if not valid(n, edges, planted):
                bad += 1
            greedy = gc.dsatur_heuristic(n, edges)
            if max(greedy) + 1 <= 3:
                heuristic += 1
                found += 1
                continue
            colouring, _, censored = gc.k_colourable(
                n, edges, 3, node_limit=200000)
            cens += censored
            if colouring is not None:
                if not valid(n, edges, colouring):
                    bad += 1
                found += 1
        door[str(c)] = {"found": found, "of": 50, "heuristic": heuristic,
                        "censored": cens}
    SUMMARY["planted_door"] = door
    total_cens = sum(v["censored"] for v in door.values())
    record(21, 200, bad, total_cens, f"planted 3-colouring door {door}")


def cell22_large_islands():
    bad = 0
    times = {}
    rng = random.Random(73000000 + 22 * 100000)
    # bipartite n=2000
    side = [rng.random() < 0.5 for _ in range(2000)]
    edges = [(i, j) for i in range(2000) for j in range(i + 1, 2000)
             if side[i] != side[j] and rng.random() < 0.004]
    t = time.perf_counter()
    ok, colouring = gc.is_bipartite(2000, edges)
    times["bipartite_2000"] = time.perf_counter() - t
    bad += not (ok and valid(2000, edges, colouring))
    # chordal n=1000
    n, edges = gc.random_chordal(1000, 0.5, rng)
    t = time.perf_counter()
    ok, colouring, _ = gc.chordal(n, edges)
    times["chordal_1000"] = time.perf_counter() - t
    bad += not (ok and valid(n, edges, colouring))
    # 2-list n=500, planted lists
    planted = [rng.randrange(4) for _ in range(500)]
    edges = [(i, j) for i in range(500) for j in range(i + 1, 500)
             if planted[i] != planted[j] and rng.random() < 0.01]
    lists = [sorted({planted[v], rng.randrange(4)}) for v in range(500)]
    lists = [l if len(l) == 2 else [l[0], (l[0] + 1) % 4] for l in lists]
    t = time.perf_counter()
    colouring = gc.two_list_colourable(500, edges, lists)
    times["two_list_500"] = time.perf_counter() - t
    bad += not valid(500, edges, colouring)
    # bipartite edge colouring 150+150
    edges = [(i, 150 + j) for i in range(150) for j in range(150)
             if rng.random() < 0.05]
    t = time.perf_counter()
    result = gc.bipartite_edge_colouring(300, edges, range(150))
    times["bip_edge_150x150"] = time.perf_counter() - t
    adj = brute_adj(300, edges)
    delta = max(len(adj[v]) for v in range(300))
    at_vertex = {}
    ok = len(result) == len(edges)
    for i, (u, v) in enumerate(edges):
        for x in (u, v):
            if result[i] in at_vertex.setdefault(x, set()):
                ok = False
            at_vertex[x].add(result[i])
    bad += not (ok and max(result.values()) + 1 <= delta)
    SUMMARY["bip_edge_delta"] = delta
    # degeneracy n=2000
    n, edges = gc.random_graph(2000, 0.003, rng)
    t = time.perf_counter()
    order, d = gc.degeneracy_order(n, edges)
    colouring = gc.greedy_colouring(n, edges, order[::-1])
    times["degeneracy_2000"] = time.perf_counter() - t
    bad += not (valid(n, edges, colouring) and max(colouring) + 1 <= d + 1)
    SUMMARY["degeneracy_d"] = d
    SUMMARY["large_islands_under_1s"] = all(t < 1.0 for t in times.values())
    print("large island times:", {k: round(v, 3) for k, v in times.items()})
    record(22, 5, bad, note="polynomial islands at large n, timed")


def control():
    bad = 0
    # corrupted bipartite: one edge added inside a part forces odd cycle
    n, edges = 6, [(0, 3), (1, 3), (1, 4), (2, 4), (2, 5), (0, 5)]
    ok_before, _ = gc.is_bipartite(n, edges)
    corrupted = edges + [(0, 1)]
    ok_after, cycle = gc.is_bipartite(n, corrupted)
    if not ok_before or ok_after or len(cycle) % 2 == 0:
        bad += 1
    if brute_chi(n, edges) != 2 or brute_chi(n, corrupted) != 3:
        bad += 1
    # corrupted 3-colourable: diamond (K4 minus one edge) + that edge
    n = 4
    edges = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3)]
    chi_before = gc.chromatic_number(n, edges)["chi"]
    corrupted = edges + [(2, 3)]
    chi_after = gc.chromatic_number(n, corrupted)["chi"]
    if chi_before != 3 or chi_after != 4 or \
            brute_chi(n, edges) != 3 or brute_chi(n, corrupted) != 4:
        bad += 1
    # known-easy must succeed
    for n, edges, chi in [(10, [(i, i + 1) for i in range(9)], 2),
                          gc.cycle_graph(8) + (2,), gc.complete_graph(7) + (7,)]:
        if gc.chromatic_number(n, edges)["chi"] != chi:
            bad += 1
    record(0, 5, bad, note="control: corrupted data caught, easy knowns pass")


def main():
    started = time.perf_counter()
    control()
    for fn in [cell01_bipartite, cell02_chordal, cell03_bounds,
               cell04_clique, cell05_chi, cell06_k_precolour, cell07_list,
               cell08_counting, cell09_fractional, cell10_edge,
               cell11_bipartite_edge, cell12_total, cell13_equitable,
               cell14_square, cell15_perfect, cell16_mycielski_brooks,
               cell17_reconfiguration, cell18_critical, cell19_planar,
               cell20_random_chi, cell21_planted, cell22_large_islands]:
        fn()
    total_bad = sum(r["mismatches"] for r in ROWS)
    total_cens = sum(r["censored"] for r in ROWS)
    total_inst = sum(r["instances"] for r in ROWS)
    SUMMARY["totals"] = {"instances": total_inst, "mismatches": total_bad,
                         "censored": total_cens, "delta": 0.0 if not total_bad
                         else total_bad / total_inst}
    # predictions
    p3 = all(0.8 <= v["median_ratio"] <= 1.6
             for v in SUMMARY["random_chi"].values())
    p4 = SUMMARY["planted_door"]["4"]["found"] >= 45
    SUMMARY["predictions"] = {
        "P1_exactness": total_bad == 0,
        "P2_islands_under_1s": SUMMARY["large_islands_under_1s"],
        "P3_random_chi_band": p3,
        "P4_planted_c4_at_least_90pct": p4,
        "P5_control_and_knowns": ROWS[0]["mismatches"] == 0,
    }
    with open(HERE / "results.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(ROWS[0]))
        writer.writeheader()
        writer.writerows(ROWS)
    (HERE / "summary.json").write_text(
        json.dumps(SUMMARY, indent=2, ensure_ascii=False) + "\n")
    print(f"\nTOTAL: {total_inst} instances, {total_bad} mismatches, "
          f"{total_cens} censored, delta={SUMMARY['totals']['delta']}")
    print("predictions:", SUMMARY["predictions"])
    print(f"elapsed {time.perf_counter() - started:.1f}s")
    raise SystemExit(1 if total_bad else 0)


if __name__ == "__main__":
    main()
