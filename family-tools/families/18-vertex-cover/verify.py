#!/usr/bin/env python3
"""Verification for the Vertex Cover family closure.

Every exact cell is checked against brute-force enumeration over all
2^n vertex subsets (the denominator pi declared in DECLARATION-EN.md).
Writes results.json / results.csv (deterministic) and timings.json
(not part of the byte-identity claim).  Exit code is non-zero if any
check mismatches.
"""
import csv
import itertools
import json
import random
import sys
import time

import vertex_cover as vc

SEED_BASE = 83000000
FRESH_BASE = 84000000
REPS = 220


# ---------------------------------------------------------------- brute force

class Brute:
    def __init__(self, n, edges, weights=None):
        self.n = n
        self.edges, self.w, self.forced = vc.normalize(n, edges, weights)
        self.covers = []          # (mask, cost, size)
        costs = [0] * (1 << n)
        for mask in range(1, 1 << n):
            bit = mask & -mask
            v = bit.bit_length() - 1
            costs[mask] = costs[mask ^ bit] + self.w[v]
        # a mask is a cover iff its complement is independent
        adj_mask = [0] * n
        for u, v in self.edges:
            adj_mask[u] |= 1 << v
            adj_mask[v] |= 1 << u
        independent = bytearray(1 << n)
        independent[0] = 1
        for mask in range(1, 1 << n):
            bit = mask & -mask
            v = bit.bit_length() - 1
            rest = mask ^ bit
            independent[mask] = independent[rest] and not (adj_mask[v] & rest)
        full = (1 << n) - 1
        for mask in range(1 << n):
            if not independent[mask]:
                continue
            cover = full ^ mask
            if any(not (cover >> v & 1) for v in self.forced):
                continue
            self.covers.append((cover, costs[cover], bin(cover).count("1")))
        self.opt_cost = min(c for _, c, _ in self.covers)
        self.opt_size = min(s for _, _, s in self.covers)
        self.min_covers = [m for m, c, _ in self.covers if c == self.opt_cost]
        self.min_size_covers = [m for m, _, s in self.covers if s == self.opt_size]

    def mask_of(self, cover):
        m = 0
        for v in cover:
            m |= 1 << v
        return m


def rand_graph(rng, n=None, p=None):
    n = n or rng.randint(8, 13)
    p = p if p is not None else rng.choice([0.2, 0.35, 0.5])
    edges = [(i, j) for i in range(n) for j in range(i + 1, n)
             if rng.random() < p]
    return n, edges


def rand_weights(rng, n):
    return [rng.randint(0, 5) for _ in range(n)]


class Cell:
    def __init__(self, name):
        self.name = name
        self.checks = 0
        self.mismatches = 0
        self.details = {}

    def check(self, ok, detail=""):
        self.checks += 1
        if not ok:
            self.mismatches += 1
            if self.mismatches <= 5:
                print(f"MISMATCH {self.name}: {detail}", file=sys.stderr)
        return ok

    def row(self):
        return {"cell": self.name, "checks": self.checks,
                "mismatches": self.mismatches, **self.details}


# ---------------------------------------------------------------- cells

def cell_weighted(base=SEED_BASE, reps=REPS):
    cell = Cell("01-weighted")
    routes = {}
    for rep in range(reps):
        rng = random.Random(base + 1 * 100000 + rep)
        n, edges = rand_graph(rng)
        w = rand_weights(rng, n)
        brute = Brute(n, edges, w)
        for r in (vc.solve_general(n, edges, w), vc.solve(n, edges, w)):
            routes[r["route"]] = routes.get(r["route"], 0) + 1
            cell.check(r["cost"] == brute.opt_cost
                       and vc.is_cover(n, edges, r["cover"]),
                       f"rep {rep} cost {r['cost']} opt {brute.opt_cost}")
    cell.details["routes"] = routes
    return cell


def cell_unweighted(base=SEED_BASE, reps=REPS):
    cell = Cell("02-unweighted")
    for rep in range(reps):
        rng = random.Random(base + 2 * 100000 + rep)
        n, edges = rand_graph(rng)
        brute = Brute(n, edges)
        r = vc.solve(n, edges)
        cell.check(r["size"] == brute.opt_size
                   and vc.is_cover(n, edges, r["cover"]),
                   f"rep {rep} size {r['size']} opt {brute.opt_size}")
        cell.check(r["lower_bound"] <= brute.opt_size,
                   f"rep {rep} certificate above opt")
    return cell


def cell_decision(base=SEED_BASE, reps=REPS):
    cell = Cell("03-decision")
    for rep in range(reps):
        rng = random.Random(base + 3 * 100000 + rep)
        n, edges = rand_graph(rng)
        w = rand_weights(rng, n)
        brute = Brute(n, edges)
        brute_w = Brute(n, edges, w)
        for k in (brute.opt_size - 1, brute.opt_size, brute.opt_size + 1):
            if k < 0:
                continue
            r = vc.decision_k(n, edges, k)
            cell.check(r["verdict"] == (brute.opt_size <= k),
                       f"rep {rep} k={k} verdict {r['verdict']}")
            if r["verdict"]:
                cell.check(len(r["witness"]) <= k
                           and vc.is_cover(n, edges, r["witness"]),
                           f"rep {rep} k={k} bad witness")
        for budget in (brute_w.opt_cost - 1, brute_w.opt_cost):
            if budget < 0:
                continue
            r = vc.decision_budget(n, edges, budget, w)
            cell.check(r["verdict"] == (brute_w.opt_cost <= budget),
                       f"rep {rep} budget={budget}")
            if r["verdict"]:
                cell.check(vc.cost_of(r["witness"], w) <= budget
                           and vc.is_cover(n, edges, r["witness"]),
                           f"rep {rep} budget witness")
    return cell


def cell_complement(base=SEED_BASE, reps=REPS):
    cell = Cell("04-mis-clique-complement")
    for rep in range(reps):
        rng = random.Random(base + 4 * 100000 + rep)
        n, edges = rand_graph(rng)
        brute = Brute(n, edges)
        alpha = n - brute.opt_size
        mis = vc.solve_mis(n, edges)
        cell.check(mis["size"] == alpha
                   and not any(u in mis["independent_set"]
                               and v in mis["independent_set"]
                               for u, v in edges),
                   f"rep {rep} mis {mis['size']} alpha {alpha}")
        clique = vc.max_clique_on_complement(n, edges)
        edge_set = set(vc.normalize(n, edges)[0])
        cell.check(clique["size"] == alpha
                   and all((min(a, b), max(a, b)) not in edge_set
                           for a, b in itertools.combinations(clique["clique"], 2)),
                   f"rep {rep} clique {clique['size']} alpha {alpha}")
    return cell


def rand_bipartite(rng):
    n = rng.randint(9, 15)
    colour = [rng.randint(0, 1) for _ in range(n)]
    if all(c == colour[0] for c in colour):
        colour[0] ^= 1
    edges = [(i, j) for i in range(n) for j in range(i + 1, n)
             if colour[i] != colour[j] and rng.random() < 0.35]
    return n, edges


def cell_bipartite(base=SEED_BASE, reps=REPS):
    cell = Cell("05-bipartite-konig")
    for rep in range(reps):
        rng = random.Random(base + 5 * 100000 + rep)
        n, edges = rand_bipartite(rng)
        brute = Brute(n, edges)
        r = vc.solve_bipartite(n, edges)
        cell.check(r is not None and r["route"] == "bipartite-konig"
                   and r["size"] == brute.opt_size
                   and r["matching_size"] == brute.opt_size
                   and vc.is_cover(n, edges, r["cover"]),
                   f"rep {rep} {r} opt {brute.opt_size}")
    return cell


def cell_bipartite_weighted(base=SEED_BASE, reps=REPS):
    cell = Cell("06-bipartite-weighted")
    for rep in range(reps):
        rng = random.Random(base + 6 * 100000 + rep)
        n, edges = rand_bipartite(rng)
        w = rand_weights(rng, n)
        brute = Brute(n, edges, w)
        r = vc.solve_bipartite(n, edges, w)
        cell.check(r is not None and r["cost"] == brute.opt_cost
                   and vc.is_cover(n, edges, r["cover"]),
                   f"rep {rep} cost {r and r['cost']} opt {brute.opt_cost}")
    return cell


def cell_tree(base=SEED_BASE, reps=REPS):
    cell = Cell("07-tree-forest")
    for rep in range(reps):
        rng = random.Random(base + 7 * 100000 + rep)
        n = rng.randint(8, 15)
        edges = []
        for i in range(1, n):
            if rng.random() < 0.85:
                edges.append((rng.randint(0, i - 1), i))
        w = rand_weights(rng, n)
        brute = Brute(n, edges, w)
        r = vc.solve_forest(n, edges, w)
        cell.check(r is not None and r["route"] == "tree-dp"
                   and r["cost"] == brute.opt_cost
                   and vc.is_cover(n, edges, r["cover"]),
                   f"rep {rep} cost {r and r['cost']} opt {brute.opt_cost}")
    return cell


def rand_chordal(rng, n, max_clique_extra=6):
    """Chordal by construction: reverse PEO, each vertex joins a subset
    of a later clique."""
    adj = [set() for _ in range(n)]
    edges = set()
    for v in range(n - 2, -1, -1):
        later = list(range(v + 1, n))
        if not later or rng.random() < 0.1:
            continue
        u = rng.choice(later)
        clique = [u] + [x for x in adj[u] if x > u]
        rng.shuffle(clique)
        take = clique[:rng.randint(1, min(len(clique), max_clique_extra))]
        for x in take:
            edges.add((v, x))
            adj[v].add(x)
            adj[x].add(v)
    return sorted(edges)


def cell_chordal(base=SEED_BASE, reps=REPS):
    cell = Cell("08-chordal-interval")
    interval_checks = 0
    for rep in range(reps):
        rng = random.Random(base + 8 * 100000 + rep)
        n = rng.randint(8, 14)
        edges = rand_chordal(rng, n)
        w = rand_weights(rng, n)
        brute = Brute(n, edges, w)
        r = vc.solve_chordal(n, edges, w)
        cell.check(r is not None and r["route"] == "chordal-peo-dp"
                   and r["cost"] == brute.opt_cost
                   and vc.is_cover(n, edges, r["cover"]),
                   f"rep {rep} chordal cost {r and r['cost']} opt {brute.opt_cost}")
        # interval graph instance
        intervals = []
        for _ in range(n):
            a = rng.uniform(0, 10)
            intervals.append((a, a + rng.uniform(0.5, 4)))
        iedges = [(i, j) for i in range(n) for j in range(i + 1, n)
                  if intervals[i][0] <= intervals[j][1]
                  and intervals[j][0] <= intervals[i][1]]
        brute_i = Brute(n, iedges, w)
        r = vc.solve_chordal(n, iedges, w)
        interval_checks += 1
        cell.check(r is not None and r["cost"] == brute_i.opt_cost
                   and vc.is_cover(n, iedges, r["cover"]),
                   f"rep {rep} interval cost {r and r['cost']} opt {brute_i.opt_cost}")
    cell.details["interval_instances"] = interval_checks
    return cell


def cell_treewidth(base=SEED_BASE, reps=REPS):
    cell = Cell("09-treewidth")
    widths = []
    for rep in range(reps):
        rng = random.Random(base + 9 * 100000 + rep)
        if rep % 2 == 0:
            side = rng.choice([3, 4])
            n = side * side
            edges = []
            for r_ in range(side):
                for c_ in range(side):
                    v = r_ * side + c_
                    if c_ + 1 < side and rng.random() < 0.9:
                        edges.append((v, v + 1))
                    if r_ + 1 < side and rng.random() < 0.9:
                        edges.append((v, v + side))
        else:
            n, edges = rand_graph(rng)
        w = rand_weights(rng, n)
        brute = Brute(n, edges, w)
        r = vc.solve_treewidth(n, edges, w)
        widths.append(r["width"])
        cell.check(r["route"] == "treewidth-dp"
                   and r["cost"] == brute.opt_cost
                   and vc.is_cover(n, edges, r["cover"]),
                   f"rep {rep} cost {r['cost']} opt {brute.opt_cost}")
    cell.details["max_width"] = max(widths)
    return cell


def cell_degree2(base=SEED_BASE, reps=REPS):
    cell = Cell("10-degree2")
    for rep in range(reps):
        rng = random.Random(base + 10 * 100000 + rep)
        n = rng.randint(8, 15)
        perm = list(range(n))
        rng.shuffle(perm)
        edges = []
        i = 0
        while i < n:
            size = min(rng.randint(1, 6), n - i)
            comp = perm[i:i + size]
            for a, b in zip(comp, comp[1:]):
                edges.append((min(a, b), max(a, b)))
            if size >= 3 and rng.random() < 0.5:
                edges.append((min(comp[0], comp[-1]), max(comp[0], comp[-1])))
            i += size
        w = rand_weights(rng, n)
        brute = Brute(n, edges, w)
        r = vc.solve_degree2(n, edges, w)
        cell.check(r is not None and r["route"] == "degree2-dp"
                   and r["cost"] == brute.opt_cost
                   and vc.is_cover(n, edges, r["cover"]),
                   f"rep {rep} cost {r and r['cost']} opt {brute.opt_cost}")
    return cell


def cell_kernel_fpt(base=SEED_BASE, reps=REPS):
    cell = Cell("11-kernel-fpt")
    kernel_sizes = []
    for rep in range(reps):
        rng = random.Random(base + 11 * 100000 + rep)
        n, edges = rand_graph(rng)
        brute = Brute(n, edges)
        for k in (brute.opt_size - 1, brute.opt_size):
            if k < 0:
                continue
            kern = vc.kernelize_decision(n, edges, k)
            if kern["verdict"] == "no":
                cell.check(brute.opt_size > k,
                           f"rep {rep} kernel said no, opt {brute.opt_size} k {k}")
            else:
                kernel_sizes.append(kern["kernel_size"])
                cell.check(kern["kernel_size"] <= 2 * k,
                           f"rep {rep} kernel {kern['kernel_size']} > 2k={2*k}")
                core_n = len(kern["core"])
                idx = {v: i for i, v in enumerate(kern["core"])}
                core_edges = [(idx[u], idx[v]) for u, v in kern["core_edges"]]
                sub = vc.decision_k(core_n, core_edges, kern["k_prime"])
                cell.check(sub["verdict"] == (brute.opt_size <= k),
                           f"rep {rep} kernel verdict flip k={k}")
            fpt = vc.decision_k(n, edges, k)
            cell.check(fpt["verdict"] == (brute.opt_size <= k),
                       f"rep {rep} fpt verdict k={k}")
    cell.details["max_kernel_size"] = max(kernel_sizes) if kernel_sizes else 0
    return cell


def cell_lp(base=SEED_BASE, reps=REPS):
    cell = Cell("12-lp-persistency")
    gaps = []
    for rep in range(reps):
        rng = random.Random(base + 12 * 100000 + rep)
        n, edges = rand_graph(rng)
        w = rand_weights(rng, n)
        brute = Brute(n, edges, w)
        lp = vc.lp_relaxation(n, edges, w)
        cell.check(all(lp["x"][v] in (0, 0.5, 1) for v in range(n)),
                   f"rep {rep} not half-integral")
        cell.check(all(lp["x"][u] + lp["x"][v] >= 1 - 1e-9 for u, v in edges),
                   f"rep {rep} LP infeasible")
        cell.check(lp["value"] <= brute.opt_cost + 1e-9,
                   f"rep {rep} LP value above opt")
        cell.check(abs(sum(w[v] * lp["x"][v] for v in range(n))
                       - lp["value"]) < 1e-6,
                   f"rep {rep} LP value mismatch")
        persist = any(set(lp["V1"]) <= {v for v in range(n) if m >> v & 1}
                      and not set(lp["V0"]) & {v for v in range(n) if m >> v & 1}
                      for m in brute.min_covers)
        cell.check(persist, f"rep {rep} persistency failed")
        nt = vc.solve_nt_branch(n, edges, w)
        cell.check(nt["cost"] == brute.opt_cost
                   and vc.is_cover(n, edges, nt["cover"]),
                   f"rep {rep} nt cost {nt['cost']} opt {brute.opt_cost}")
        if brute.opt_cost:
            gaps.append(brute.opt_cost / lp["value"] if lp["value"] else 1.0)
    cell.details["max_integrality_gap"] = round(max(gaps), 4) if gaps else 1.0
    return cell


def cell_approx(base=SEED_BASE, reps=REPS):
    cell = Cell("13-approximations")
    worst = {"matching": 0, "primal_dual": 0, "lp_rounding": 0, "greedy": 0}
    for rep in range(reps):
        rng = random.Random(base + 13 * 100000 + rep)
        n, edges = rand_graph(rng)
        w = rand_weights(rng, n)
        brute = Brute(n, edges)
        brute_w = Brute(n, edges, w)
        r = vc.matching_approx(n, edges)
        cell.check(vc.is_cover(n, edges, r["cover"])
                   and r["cost"] <= 2 * brute.opt_size
                   and r["lower_bound"] <= brute.opt_size,
                   f"rep {rep} matching approx")
        if brute.opt_size:
            worst["matching"] = max(worst["matching"], r["cost"] / brute.opt_size)
        for name, r in (("primal_dual", vc.primal_dual(n, edges, w)),
                        ("lp_rounding", vc.lp_rounding(n, edges, w))):
            cell.check(vc.is_cover(n, edges, r["cover"])
                       and r["cost"] <= 2 * brute_w.opt_cost + 1e-9
                       and r["lower_bound"] <= brute_w.opt_cost + 1e-9,
                       f"rep {rep} {name}")
            if brute_w.opt_cost:
                worst[name] = max(worst[name], r["cost"] / brute_w.opt_cost)
        g = vc.greedy_degree(n, edges, w)
        cell.check(vc.is_cover(n, edges, g["cover"]), f"rep {rep} greedy cover")
        if brute_w.opt_cost:
            worst["greedy"] = max(worst["greedy"], g["cost"] / brute_w.opt_cost)
    cell.details["worst_ratio"] = {k: round(v, 4) for k, v in worst.items()}
    return cell


def cell_counting(base=SEED_BASE, reps=REPS):
    cell = Cell("14-counting")
    for rep in range(reps):
        rng = random.Random(base + 14 * 100000 + rep)
        n, edges = rand_graph(rng, n=rng.randint(7, 12))
        brute = Brute(n, edges)
        cell.check(vc.count_covers(n, edges) == len(brute.covers),
                   f"rep {rep} count covers")
        size, count = vc.count_min_covers(n, edges)
        cell.check(size == brute.opt_size and count == len(brute.min_size_covers),
                   f"rep {rep} count min {(size, count)}")
        # maximal independent sets by brute
        adj = vc.adjacency(n, edges)
        mis = 0
        for mask in range(1 << n):
            S = {v for v in range(n) if mask >> v & 1}
            if any(u in S and v in S for u, v in edges):
                continue
            if all(v in S or adj[v] & S for v in range(n)):
                mis += 1
        cell.check(vc.count_maximal_independent_sets(n, edges) == mis,
                   f"rep {rep} maximal IS count")
        enum = vc.enumerate_min_covers(n, edges)
        cell.check(len(enum) == len(brute.min_size_covers)
                   and all(vc.is_cover(n, edges, c) and len(c) == size
                           for c in enum),
                   f"rep {rep} enumerate min covers")
    return cell


def cell_partial(base=SEED_BASE, reps=REPS):
    cell = Cell("15-partial")
    for rep in range(reps):
        rng = random.Random(base + 15 * 100000 + rep)
        n, edges = rand_graph(rng, n=rng.randint(8, 12))
        for k in (0, 1, 2, 3):
            best = 0
            for comb in itertools.combinations(range(n), min(k, n)):
                covered = sum(1 for u, v in edges if u in comb or v in comb)
                best = max(best, covered)
            if k == 0:
                best = 0
            r = vc.partial_max_edges(n, edges, k)
            cell.check(r["max_edges"] == best and r["size"] <= k,
                       f"rep {rep} k={k} {r['max_edges']} vs {best}")
        for t in (0, len(edges) // 2, len(edges)):
            r = vc.partial_min_vertices(n, edges, t)
            brute_k = next(
                k for k in range(n + 1)
                if any(sum(1 for u, v in edges if u in comb or v in comb) >= t
                       for comb in itertools.combinations(range(n), k)))
            cell.check(r["verdict"] and r["size"] == brute_k
                       and sum(1 for u, v in edges
                               if u in r["cover"] or v in r["cover"]) >= t,
                       f"rep {rep} t={t} size {r.get('size')} vs {brute_k}")
    return cell


def cell_connected(base=SEED_BASE, reps=REPS):
    cell = Cell("16-connected")
    infeasible = 0
    for rep in range(reps):
        rng = random.Random(base + 16 * 100000 + rep)
        n, edges = rand_graph(rng, n=rng.randint(7, 12))
        w = rand_weights(rng, n)
        adj = vc.adjacency(n, edges)
        brute_best = None
        for mask in range(1 << n):
            cover = [v for v in range(n) if mask >> v & 1]
            if not vc.is_cover(n, edges, cover):
                continue
            if edges and not cover:
                continue
            if cover and not vc._connected(n, adj, cover):
                continue
            c = vc.cost_of(cover, w)
            if brute_best is None or c < brute_best:
                brute_best = c
        r = vc.connected_cover(n, edges, w)
        if brute_best is None:
            infeasible += 1
            cell.check(not r["verdict"], f"rep {rep} connected should be infeasible")
        else:
            cell.check(r["verdict"] and r["cost"] == brute_best
                       and vc.is_cover(n, edges, r["cover"])
                       and vc._connected(n, adj, r["cover"]),
                       f"rep {rep} connected cost {r.get('cost')} vs {brute_best}")
    cell.details["infeasible_instances"] = infeasible
    return cell


def cell_total(base=SEED_BASE, reps=REPS):
    cell = Cell("17-total")
    infeasible = 0
    for rep in range(reps):
        rng = random.Random(base + 17 * 100000 + rep)
        n, edges = rand_graph(rng, n=rng.randint(7, 12))
        w = rand_weights(rng, n)
        adj = vc.adjacency(n, edges)
        brute_best = None
        for mask in range(1 << n):
            cover = {v for v in range(n) if mask >> v & 1}
            if all(adj[v] & cover for v in range(n)) \
                    and vc.is_cover(n, edges, cover):
                c = vc.cost_of(cover, w)
                if brute_best is None or c < brute_best:
                    brute_best = c
        r = vc.total_cover(n, edges, w)
        if brute_best is None:
            infeasible += 1
            cell.check(not r["verdict"], f"rep {rep} total should be infeasible")
        else:
            cover = set(r["cover"]) if r["verdict"] else set()
            cell.check(r["verdict"] and r["cost"] == brute_best
                       and all(adj[v] & cover for v in range(n)),
                       f"rep {rep} total cost {r.get('cost')} vs {brute_best}")
    cell.details["infeasible_instances"] = infeasible
    return cell


def cell_edge_cover(base=SEED_BASE, reps=REPS):
    cell = Cell("18-edge-cover")
    for rep in range(reps):
        rng = random.Random(base + 18 * 100000 + rep)
        n = rng.randint(7, 10)
        if rep % 2 == 0:
            colour = [rng.randint(0, 1) for _ in range(n)]
            edges = [(i, j) for i in range(n) for j in range(i + 1, n)
                     if colour[i] != colour[j] and rng.random() < 0.4]
        else:
            _, edges = rand_graph(rng, n=n, p=0.3)
        adj = vc.adjacency(n, edges)
        # remove isolated vertices from the instance by adding a pendant edge
        edges = list(edges)
        for v in range(n):
            if not adj[v]:
                u = rng.choice([x for x in range(n) if x != v])
                edges.append((min(u, v), max(u, v)))
                adj = vc.adjacency(n, edges)
        brute_best = None
        for mask in range(1 << len(edges)):
            chosen = [edges[i] for i in range(len(edges)) if mask >> i & 1]
            if {x for e in chosen for x in e} == set(range(n)):
                if brute_best is None or len(chosen) < brute_best:
                    brute_best = len(chosen)
        r = vc.edge_cover(n, edges)
        cell.check(r["verdict"] and r["exact"] and r["size"] == brute_best
                   and {x for e in r["edges"] for x in e} == set(range(n)),
                   f"rep {rep} edge cover {r.get('size')} vs {brute_best}")
    # isolated vertex is infeasible
    r = vc.edge_cover(3, [(0, 1)])
    cell.check(not r["verdict"], "edge cover isolated should be infeasible")
    return cell


def cell_hypergraph(base=SEED_BASE, reps=REPS):
    cell = Cell("19-hypergraph")
    for rep in range(reps):
        rng = random.Random(base + 19 * 100000 + rep)
        n = rng.randint(9, 13)
        uniformity = rng.choice([3, 4])
        hyper = [sorted(rng.sample(range(n), uniformity))
                 for _ in range(rng.randint(8, 16))]
        w = rand_weights(rng, n)
        hits_by_vertex = [0] * n
        for i, h in enumerate(hyper):
            for v in h:
                hits_by_vertex[v] |= 1 << i
        all_hits = (1 << len(hyper)) - 1
        hits = [0] * (1 << n)
        costs = [0] * (1 << n)
        brute_best = None
        for mask in range(1 << n):
            if mask:
                bit = mask & -mask
                v = bit.bit_length() - 1
                rest = mask ^ bit
                hits[mask] = hits[rest] | hits_by_vertex[v]
                costs[mask] = costs[rest] + w[v]
            if hits[mask] == all_hits and (
                    brute_best is None or costs[mask] < brute_best):
                brute_best = costs[mask]
        r = vc.hypergraph_cover(n, hyper, w)
        cell.check(r["verdict"] and r["cost"] == brute_best
                   and all(any(v in r["cover"] for v in h) for h in hyper),
                   f"rep {rep} hyper cost {r.get('cost')} vs {brute_best}")
    r = vc.hypergraph_cover(4, [[0, 1], []])
    cell.check(not r["verdict"], "empty hyperedge should be infeasible")
    return cell


def cell_reductions(base=SEED_BASE, reps=REPS):
    cell = Cell("20-reductions-edge-cases")
    cases = [
        (0, [], None), (1, [], None), (1, [(0, 0)], None),
        (4, [], None), (4, [(i, j) for i in range(4) for j in range(i + 1, 4)], None),
        (5, [(0, 1), (0, 1), (1, 0), (2, 2), (3, 4)], [0, 3, 2, 1, 1]),
        (6, [(0, 1), (2, 3)], [5, 1, 5, 1, 9, 9]),
        (3, [(0, 1), (1, 2), (2, 0)], [0, 0, 0]),
    ]
    for n, edges, w in cases:
        brute = Brute(n, edges, w)
        r = vc.solve(n, edges, w)
        cell.check(r["cost"] == brute.opt_cost
                   and vc.is_cover(n, edges, r["cover"])
                   and brute.forced <= set(r["cover"]),
                   f"crafted n={n} edges={edges} cost {r['cost']} opt {brute.opt_cost}")
    for rep in range(reps):
        rng = random.Random(base + 20 * 100000 + rep)
        n, edges = rand_graph(rng)
        edges = edges + [(rng.randrange(n),) * 2 for _ in range(rng.randint(0, 2))]
        edges = edges + [edges[rng.randrange(len(edges))]] if edges else edges
        w = rand_weights(rng, n)
        brute = Brute(n, edges, w)
        r = vc.solve(n, edges, w)
        cell.check(r["cost"] == brute.opt_cost
                   and vc.is_cover(n, edges, r["cover"])
                   and brute.forced <= set(r["cover"]),
                   f"rep {rep} loops/dup cost {r['cost']} opt {brute.opt_cost}")
    return cell


# ---------------------------------------------------------------- control

def control():
    cell = Cell("control")
    # adding an edge in the data itself raises the optimum
    n, edges = 4, [(0, 1), (2, 3)]
    before = vc.solve(n, edges)["size"]
    after = vc.solve(n, edges + [(0, 2), (1, 3), (0, 3), (1, 2)])["size"]
    cell.check(before == 2 and after == 3,
               f"edge corruption {before} -> {after}")
    # raising a weight in the data itself raises the optimum
    w1 = [1, 1, 1, 1]
    w2 = [10, 10, 1, 1]
    c1 = vc.solve_general(n, [(0, 2), (1, 3)], w1)["cost"]
    c2 = vc.solve_general(n, [(0, 2), (1, 3)], w2)["cost"]
    cell.check(c1 == 2 and c2 == 2 and vc.solve_general(
        n, [(0, 1)], w2)["cost"] == 10, "weight corruption not seen")
    # planted cover found at planted size or below
    rng = random.Random(SEED_BASE + 999)
    n = 60
    planted = set(rng.sample(range(n), 8))
    edges = []
    for v in range(n):
        if v not in planted:
            for u in rng.sample(sorted(planted), rng.randint(1, 3)):
                edges.append((min(u, v), max(u, v)))
    r = vc.solve(n, edges)
    cell.check(r["size"] <= 8 and vc.is_cover(n, edges, r["cover"]),
               f"planted cover size {r['size']}")
    # total cover with isolated vertex is infeasible, never covered
    r = vc.total_cover(3, [(0, 1)])
    cell.check(not r["verdict"], "total isolated not infeasible")
    return cell


# ---------------------------------------------------------------- scale

def scale(timings):
    cell = Cell("21-scale")

    def timed(name, fn, line):
        t0 = time.time()
        r = fn()
        dt = time.time() - t0
        timings[name] = round(dt, 3)
        cell.check(dt < line, f"{name} {dt:.2f}s over line {line}s")
        return r

    rng = random.Random(SEED_BASE + 2100000)
    # bipartite n=2000, m~6000
    n = 2000
    edges = set()
    while len(edges) < 6000:
        u = rng.randrange(1000)
        v = 1000 + rng.randrange(1000)
        edges.add((u, v))
    edges = sorted(edges)
    r = timed("bipartite_2000", lambda: vc.solve_bipartite(n, edges), 5)
    cell.check(r["route"] == "bipartite-konig"
               and vc.is_cover(n, edges, r["cover"])
               and r["lower_bound"] == r["size"],
               "bipartite scale certificate")
    cell.details["bipartite_opt"] = r["size"]

    # tree n=20000
    n = 20000
    edges = [(rng.randint(0, i - 1), i) for i in range(1, n)]
    r = timed("tree_20000", lambda: vc.solve_forest(n, edges), 5)
    cell.check(r["route"] == "tree-dp" and vc.is_cover(n, edges, r["cover"]),
               "tree scale cover")
    cell.details["tree_opt"] = r["size"]

    # chordal n=5000
    n = 5000
    edges = rand_chordal(rng, n, max_clique_extra=7)
    r = timed("chordal_5000", lambda: vc.solve_chordal(n, edges), 5)
    cell.check(r is not None and r["route"] == "chordal-peo-dp"
               and vc.is_cover(n, edges, r["cover"]),
               "chordal scale cover")
    cell.details["chordal_opt"] = r["size"]
    cell.details["chordal_width"] = r["width"]

    # LP n=1000, m~4000
    n = 1000
    edges = set()
    while len(edges) < 4000:
        u, v = rng.randrange(n), rng.randrange(n)
        if u != v:
            edges.add((min(u, v), max(u, v)))
    edges = sorted(edges)
    lp = timed("lp_1000", lambda: vc.lp_relaxation(n, edges), 5)
    cell.check(all(lp["x"][u] + lp["x"][v] >= 1 - 1e-9 for u, v in edges),
               "LP scale feasible")
    rounding = vc.lp_rounding(n, edges)
    cell.check(vc.is_cover(n, edges, rounding["cover"])
               and rounding["cost"] <= 2 * lp["value"] + 1e-9,
               "LP scale rounding bound")
    cell.details["lp_value"] = lp["value"]
    cell.details["lp_rounding_cost"] = rounding["cost"]

    # planted small cover in a large sparse graph: kernel + FPT
    n = 5000
    planted = list(range(12))
    edges = []
    for i, p in enumerate(planted):
        edges.append((p, 100 + i))          # private leaf: matching of 12
    for v in range(200, n):
        for u in rng.sample(planted, rng.randint(1, 3)):
            edges.append((u, v))
    edges = sorted(set(edges))

    def planted_decision():
        kern = vc.kernelize_decision(n, edges, 12)
        verdict = vc.decision_k(n, edges, 12)
        refuted = vc.kernelize_decision(n, edges, 11)
        return kern, verdict, refuted

    kern, verdict, refuted = timed("planted_kernel_5000", planted_decision, 5)
    cell.check(verdict["verdict"] and len(verdict["witness"]) <= 12
               and vc.is_cover(n, edges, verdict["witness"]),
               "planted k=12 witness")
    cell.check(refuted["verdict"] == "no", "planted k=11 should be refuted")
    cell.details["planted_kernel_size"] = kern.get("kernel_size")

    # grid 12x12 by treewidth DP; bipartite optimum is 72
    side = 12
    n = side * side
    edges = []
    for r_ in range(side):
        for c_ in range(side):
            v = r_ * side + c_
            if c_ + 1 < side:
                edges.append((v, v + 1))
            if r_ + 1 < side:
                edges.append((v, v + side))
    r = timed("grid_12x12_treewidth", lambda: vc.solve_treewidth(n, edges), 10)
    cell.check(r["size"] == 72 and vc.is_cover(n, edges, r["cover"]),
               f"grid opt {r['size']} != 72")
    cell.details["grid_width"] = r["width"]

    # general engine n=70, p=0.06, second route = clique on complement
    opts, gaps, nodes = [], [], []
    for rep in range(20):
        rng_i = random.Random(SEED_BASE + 2200000 + rep)
        n = 70
        edges = [(i, j) for i in range(n) for j in range(i + 1, n)
                 if rng_i.random() < 0.06]
        r = timed(f"general_70_{rep}",
                  lambda e=edges: vc.solve_general(n, e), 10)
        clique = vc.max_clique_on_complement(n, edges)
        cell.check(vc.is_cover(n, edges, r["cover"])
                   and r["size"] == n - clique["size"],
                   f"general rep {rep} size {r['size']} "
                   f"second route {n - clique['size']}")
        lp = vc.lp_relaxation(n, edges)
        opts.append(r["size"])
        gaps.append(round(r["size"] / lp["value"], 4))
        nodes.append(r["nodes"])
    cell.details["general_opts"] = opts
    cell.details["general_lp_gap_max"] = max(gaps)
    cell.details["general_nodes_max"] = max(nodes)
    return cell


# ---------------------------------------------------------------- main

def main():
    timings = {}
    cells = [
        cell_weighted(), cell_unweighted(), cell_decision(),
        cell_complement(), cell_bipartite(), cell_bipartite_weighted(),
        cell_tree(), cell_chordal(), cell_treewidth(), cell_degree2(),
        cell_kernel_fpt(), cell_lp(), cell_approx(), cell_counting(),
        cell_partial(), cell_connected(), cell_total(),
        cell_edge_cover(), cell_hypergraph(), cell_reductions(),
        control(), scale(timings),
    ]
    fresh = [
        cell_weighted(base=FRESH_BASE),
        cell_bipartite(base=FRESH_BASE),
        cell_counting(base=FRESH_BASE),
    ]
    for c in fresh:
        c.name = "fresh-" + c.name
    cells += fresh

    total_checks = sum(c.checks for c in cells)
    total_mismatch = sum(c.mismatches for c in cells)
    summary = {
        "family": "vertex-cover",
        "date": "2026-12-30",
        "cells": [c.row() for c in cells],
        "total_checks": total_checks,
        "total_mismatches": total_mismatch,
        "delta": (total_mismatch / total_checks) if total_checks else 0,
        "censored_fraction": 0.0,
        "censored_cases": 0,
    }
    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, sort_keys=True)
        f.write("\n")
    with open("results.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["cell", "checks", "mismatches"])
        for c in cells:
            writer.writerow([c.name, c.checks, c.mismatches])
    with open("timings.json", "w", encoding="utf-8") as f:
        json.dump(timings, f, indent=2, sort_keys=True)
        f.write("\n")
    print(f"checks {total_checks} mismatches {total_mismatch} "
          f"delta {summary['delta']:.4f} censored_fraction 0.0000")
    for c in cells:
        print(f"{c.name}: {c.checks - c.mismatches}/{c.checks}")
    return 1 if total_mismatch else 0


if __name__ == "__main__":
    sys.exit(main())
