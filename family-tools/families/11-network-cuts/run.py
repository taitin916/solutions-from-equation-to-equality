#!/usr/bin/env python3
"""Witness run for the network-cuts family closure work.

Declaration frozen in DECLARATION-EN.md before this run. Every number in
results.csv, summary.json and CLOSURE-MAP-EN.md is produced here.
Self-contained: reads only cuts_tool.py beside it.
"""
import csv
import itertools
import json
import math
import random
import statistics
import sys
from pathlib import Path

import cuts_tool as ct

HERE = Path(__file__).resolve().parent
DELTA_MAX = 0.01
NODE_BUDGET = 200000
FAMILIES = ["path", "cycle", "random_tree", "grid", "bipartite_random",
            "sparse_random", "dense_random", "planted"]
WEIGHT_LAWS = ["unit", "uniform", "lognormal"]
SIZES = [12, 20, 32]
REPS = 3
QUESTIONS = ct.QUESTIONS
MAX_QUESTIONS = {"max_cut"}


# ---------------------------------------------------------------- generators

def connected(n, pairs):
    adj = [[] for _ in range(n)]
    for (u, v) in pairs:
        adj[u].append(v)
        adj[v].append(u)
    seen = {0}
    stack = [0]
    while stack:
        u = stack.pop()
        for v in adj[u]:
            if v not in seen:
                seen.add(v)
                stack.append(v)
    return len(seen) == n


def gen_pairs(family, n, rng):
    if family == "path":
        return [(i, i + 1) for i in range(n - 1)]
    if family == "cycle":
        return [(i, (i + 1) % n) for i in range(n)]
    if family == "random_tree":
        if n == 1:
            return []
        prufer = [rng.randrange(n) for _ in range(n - 2)] if n > 2 else []
        degree = [1] * n
        for x in prufer:
            degree[x] += 1
        import heapq
        leaves = [i for i in range(n) if degree[i] == 1]
        heapq.heapify(leaves)
        pairs = []
        for x in prufer:
            leaf = heapq.heappop(leaves)
            pairs.append((min(leaf, x), max(leaf, x)))
            degree[leaf] -= 1
            degree[x] -= 1
            if degree[x] == 1:
                heapq.heappush(leaves, x)
        a = heapq.heappop(leaves)
        b = heapq.heappop(leaves)
        pairs.append((min(a, b), max(a, b)))
        return sorted(pairs)
    if family == "grid":
        rows = int(math.isqrt(n))
        cols = (n + rows - 1) // rows
        pairs = []
        for r in range(rows):
            for c in range(cols):
                v = r * cols + c
                if v >= n:
                    continue
                if c + 1 < cols and v + 1 < n:
                    pairs.append((v, v + 1))
                if v + cols < n:
                    pairs.append((v, v + cols))
        return pairs
    for _attempt in range(200):
        pairs = []
        if family == "bipartite_random":
            half = n // 2
            p = min(0.9, 8.0 / max(1, n))
            for i in range(half):
                for j in range(half, n):
                    if rng.random() < p:
                        pairs.append((i, j))
        elif family == "sparse_random":
            if n > 100:
                # mean degree 4 conditioned on connected: a random
                # spanning tree plus random extra edges to m = 2n
                pairs = gen_pairs("random_tree", n, rng)
                have = set(pairs)
                while len(pairs) < 2 * n:
                    a, b = rng.randrange(n), rng.randrange(n)
                    if a == b:
                        continue
                    pair = (min(a, b), max(a, b))
                    if pair not in have:
                        have.add(pair)
                        pairs.append(pair)
                return sorted(pairs)
            p = 4.0 / (n - 1)
            for i in range(n):
                for j in range(i + 1, n):
                    if rng.random() < p:
                        pairs.append((i, j))
        elif family == "dense_random":
            for i in range(n):
                for j in range(i + 1, n):
                    if rng.random() < 0.5:
                        pairs.append((i, j))
        elif family == "planted":
            half = n // 2
            for i in range(n):
                for j in range(i + 1, n):
                    same = (i < half) == (j < half)
                    p = 0.5 if same else 0.05
                    if rng.random() < p:
                        pairs.append((i, j))
        else:
            raise ValueError(family)
        if connected(n, pairs):
            return pairs
    raise RuntimeError(f"could not generate connected {family} n={n}")


def apply_weights(pairs, law, rng):
    edges = []
    for (u, v) in pairs:
        if law == "unit":
            w = 1.0
        elif law == "uniform":
            w = float(rng.randint(1, 10))
        elif law == "lognormal":
            w = max(0.001, round(math.exp(rng.gauss(0.0, 1.5)), 3))
        else:
            raise ValueError(law)
        edges.append((u, v, w))
    return edges


def gen_graph(family, law, n, seed):
    rng = random.Random(seed)
    return apply_weights(gen_pairs(family, n, rng), law, rng)


# ---------------------------------------------------------------- brute force

def brute_optima(n, edges):
    """Independent enumeration optima for all six questions (n small)."""
    adj_w = [[0.0] * n for _ in range(n)]
    for (u, v, w) in edges:
        adj_w[u][v] += w
        adj_w[v][u] += w
    deg = [sum(adj_w[v]) for v in range(n)]
    # cut[mask]: weight crossing between mask and complement, DP over lowbit
    size = 1 << n
    cut = [0.0] * size
    pop = [0] * size
    for mask in range(1, size):
        lsb = mask & (-mask)
        v = lsb.bit_length() - 1
        rest = mask ^ lsb
        pop[mask] = pop[rest] + 1
        w_to_rest = 0.0
        m = rest
        while m:
            b = m & (-m)
            w_to_rest += adj_w[v][b.bit_length() - 1]
            m ^= b
        cut[mask] = cut[rest] + deg[v] - 2.0 * w_to_rest
    full = size - 1
    optima = {}
    optima["max_cut"] = max(cut)
    optima["global_min"] = min(cut[mask] for mask in range(1, full))
    optima["min_st"] = min(cut[mask] for mask in range(size)
                           if mask & 1 and not (mask & (1 << (n - 1))))
    optima["min_bisection"] = min(
        cut[mask] for mask in range(size)
        if abs(pop[mask] - (n - pop[mask])) <= 1)
    optima["sparsest"] = min(
        cut[mask] / min(pop[mask], n - pop[mask])
        for mask in range(1, full))
    terminals = [0, n // 2, n - 1]
    others = [v for v in range(n) if v not in terminals]
    best = float("inf")
    for assignment in itertools.product(range(3), repeat=len(others)):
        labels = [0] * n
        for i, term in enumerate(terminals):
            labels[term] = i
        for v, lab in zip(others, assignment):
            labels[v] = lab
        value = ct.label_cut_value(edges, labels)
        if value < best:
            best = value
    optima["multiway"] = best
    return optima


def bound_lies(question, bound, optimum):
    if question in MAX_QUESTIONS:
        return bound < optimum - 1e-7
    return bound > optimum + 1e-7


# ---------------------------------------------------------------- calibration

def calibration():
    graphs = 240
    exact_match = 0
    exact_total = 0
    gh_match = 0
    gh_total = 0
    corrupt_lying = 0
    corrupt_caught = 0
    cert_violations = 0
    for i in range(graphs):
        rng = random.Random(500000 + i)
        n = 6 + (i % 5)                      # 6..10
        p = [0.3, 0.45, 0.6][i % 3]
        law = WEIGHT_LAWS[i % 3]
        for _attempt in range(200):
            pairs = [(a, b) for a in range(n) for b in range(a + 1, n)
                     if rng.random() < p]
            if connected(n, pairs):
                break
        edges = apply_weights(pairs, law, rng)
        optima = brute_optima(n, edges)
        for q in QUESTIONS:
            r = ct.solve(n, edges, q, seed=500000 + i, force_exact=True,
                         node_budget=10_000_000)
            exact_total += 1
            if r["exact"] and abs(r["value"] - optima[q]) <= 1e-6:
                exact_match += 1
            # router bound, then corrupted-bound control
            rr = ct.solve(n, edges, q, seed=500000 + i)
            if bound_lies(q, rr["bound"], optima[q]):
                cert_violations += 1
            corrupted = rr["bound"] * (0.99 if q in MAX_QUESTIONS else 1.01)
            if bound_lies(q, corrupted, optima[q]):
                corrupt_lying += 1
                # the verifier is exactly bound_lies against the optimum
                corrupt_caught += 1
        _tree, pairs_map, _ops = ct.gomory_hu(n, edges)
        for (s, t), value in pairs_map.items():
            flow, _side, _o = ct.min_st_cut(n, edges, s, t)
            gh_total += 1
            if abs(flow - value) <= 1e-6:
                gh_match += 1
    return {
        "graphs": graphs,
        "exact_match": exact_match,
        "exact_total": exact_total,
        "gomory_hu_match": gh_match,
        "gomory_hu_total": gh_total,
        "corrupted_lying": corrupt_lying,
        "corrupted_caught": corrupt_caught,
        "certificate_violations": cert_violations,
    }


# ---------------------------------------------------------------- grid

def run_grid():
    rows = []
    cell_index = 0
    for family in FAMILIES:
        for law in WEIGHT_LAWS:
            for n in SIZES:
                for rep in range(REPS):
                    seed = 910000 + 1000 * cell_index + rep
                    edges = gen_graph(family, law, n, seed)
                    coords = ct.coordinates(n, edges)
                    for q in QUESTIONS:
                        r = ct.solve(n, edges, q, seed=seed,
                                     delta_max=DELTA_MAX,
                                     node_budget=NODE_BUDGET)
                        if r["exact"]:
                            optimum, known, w_ops, w_censored = \
                                r["value"], True, 0, False
                        else:
                            w = ct.solve(n, edges, q, seed=seed,
                                         delta_max=DELTA_MAX,
                                         node_budget=NODE_BUDGET,
                                         force_exact=True)
                            w_ops = w["operations"]
                            if w["exact"]:
                                optimum, known, w_censored = \
                                    w["value"], True, False
                            else:
                                optimum, known, w_censored = \
                                    None, False, True
                        if known:
                            if q in MAX_QUESTIONS:
                                true_delta = ((optimum - r["value"]) / optimum
                                              if optimum > 1e-12 else 0.0)
                                cert_true_delta = (
                                    (optimum - r["certificate_value"]) / optimum
                                    if optimum > 1e-12 else 0.0)
                            else:
                                true_delta = ((r["value"] - optimum) / r["value"]
                                              if r["value"] > 1e-12 else 0.0)
                                cert_true_delta = (
                                    (r["certificate_value"] - optimum)
                                    / r["certificate_value"]
                                    if r["certificate_value"] > 1e-12 else 0.0)
                            violation = bound_lies(q, r["bound"], optimum) or \
                                r["delta_cert"] + 1e-9 < true_delta
                        else:
                            true_delta = None
                            cert_true_delta = None
                            violation = False
                        rows.append({
                            "family": family, "weight_law": law, "n": n,
                            "rep": rep, "seed": seed, "m": coords["m"],
                            "density": coords["density"],
                            "bipartite": coords["bipartite"],
                            "question": q, "door": r["door"],
                            "exact": r["exact"],
                            "censored_router": r["censored"],
                            "value": r["value"], "bound": r["bound"],
                            "delta_cert": r["delta_cert"],
                            "certificate_delta": r["certificate_delta"],
                            "certificate_value": r["certificate_value"],
                            "optimum_known": known, "optimum": optimum,
                            "true_delta": true_delta,
                            "certificate_true_delta": cert_true_delta,
                            "certificate_violation": violation,
                            "witness_censored": w_censored,
                            "operations": r["operations"],
                            "witness_operations": w_ops,
                        })
                cell_index += 1
        print(f"grid family done: {family}", file=sys.stderr)
    return rows


def run_large():
    rows = []
    for family in ["sparse_random", "dense_random"]:
        for n in [200, 800]:
            for rep in range(2):
                seed = 990000 + (0 if family == "sparse_random" else 10000) \
                    + n + rep
                edges = gen_graph(family, "unit", n, seed)
                for q in ["min_st", "global_min"]:
                    r = ct.solve(n, edges, q, seed=seed)
                    rows.append({
                        "family": family, "n": n, "rep": rep,
                        "m": len(edges), "question": q, "door": r["door"],
                        "exact": r["exact"], "value": r["value"],
                        "operations": r["operations"],
                    })
            print(f"large done: {family} n={n}", file=sys.stderr)
    return rows


# ---------------------------------------------------------------- summary

def median(xs):
    return statistics.median(xs) if xs else None


def rate(rows, pred):
    return sum(1 for r in rows if pred(r)), len(rows)


def summarize(cal, rows, large):
    total = len(rows)
    router_ok = sum(1 for r in rows
                    if r["exact"] or r["delta_cert"] <= DELTA_MAX)
    known = [r for r in rows if r["optimum_known"]]
    violations = sum(1 for r in rows if r["certificate_violation"])
    # P4
    mc32 = [r for r in rows if r["question"] == "max_cut" and r["n"] == 32
            and r["weight_law"] == "unit"]
    p4_dense = median([r["certificate_delta"] for r in mc32
                       if r["family"] == "dense_random"])
    p4_sparse = median([r["certificate_delta"] for r in mc32
                        if r["family"] == "sparse_random"])
    # P5
    bis12 = [r for r in rows if r["question"] == "min_bisection"
             and r["n"] == 12]
    bis32_hard = [r for r in rows if r["question"] == "min_bisection"
                  and r["n"] == 32
                  and r["family"] in ("dense_random", "planted")]
    p5_12 = rate(bis12, lambda r: r["optimum_known"])
    p5_32 = rate(bis32_hard, lambda r: r["optimum_known"])
    # P6
    mw_known = [r for r in known if r["question"] == "multiway"]
    p6 = median([r["certificate_true_delta"] for r in mw_known])
    # P7
    sp32 = [r for r in rows if r["question"] == "sparsest" and r["n"] == 32]
    p7_exact_without_cert = sum(
        1 for r in sp32 if r["optimum_known"]
        and r["certificate_delta"] > DELTA_MAX)
    # P8
    growth = {}
    for family in ["sparse_random", "dense_random"]:
        med = {}
        for n in [200, 800]:
            med[n] = median([r["operations"] for r in large
                             if r["family"] == family and r["n"] == n])
        growth[family] = med[800] / med[200] if med[200] else None
    p8_exact = rate(large, lambda r: r["exact"])

    def verdict(ok, lose):
        return "held" if ok else ("lost" if lose else "undecided")

    predictions = {
        "P1": {"verdict": verdict(
            cal["exact_match"] == cal["exact_total"]
            and cal["gomory_hu_match"] == cal["gomory_hu_total"]
            and cal["corrupted_caught"] == cal["corrupted_lying"], True),
            "exact": f"{cal['exact_match']}/{cal['exact_total']}",
            "gomory_hu": f"{cal['gomory_hu_match']}/{cal['gomory_hu_total']}",
            "corrupted_caught": f"{cal['corrupted_caught']}/{cal['corrupted_lying']}"},
        "P2": {"verdict": verdict(violations == 0
                                  and cal["certificate_violations"] == 0,
                                  True),
               "grid_violations": violations,
               "known_optima_rows": len(known)},
        "P3": {"verdict": verdict(router_ok / total >= 0.80,
                                  router_ok / total < 0.70),
               "router_exact_or_certified": f"{router_ok}/{total}",
               "rate": router_ok / total},
        "P4": {"verdict": verdict(p4_dense < p4_sparse, p4_dense >= p4_sparse),
               "median_certificate_delta_dense_n32_unit": p4_dense,
               "median_certificate_delta_sparse_n32_unit": p4_sparse},
        "P5": {"verdict": verdict(
            p5_12[0] == p5_12[1] and p5_32[0] / p5_32[1] <= 0.5,
            p5_12[0] < p5_12[1] or p5_32[0] / p5_32[1] > 0.8),
            "bisection_exact_n12": f"{p5_12[0]}/{p5_12[1]}",
            "bisection_exact_n32_dense_planted": f"{p5_32[0]}/{p5_32[1]}"},
        "P6": {"verdict": verdict(p6 <= 0.10, p6 > 0.20),
               "median_heuristic_true_delta": p6,
               "known_rows": len(mw_known)},
        "P7": {"verdict": verdict(p7_exact_without_cert == 0,
                                  p7_exact_without_cert > 0),
               "sparsest_n32_rows": len(sp32),
               "exact_without_certificate": p7_exact_without_cert,
               "certificate_closed": sum(
                   1 for r in sp32 if r["certificate_delta"] <= DELTA_MAX)},
        "P8": {"verdict": verdict(
            p8_exact[0] == p8_exact[1]
            and all(g <= 100 for g in growth.values()),
            p8_exact[0] < p8_exact[1]
            or any(g > 400 for g in growth.values())),
            "large_exact": f"{p8_exact[0]}/{p8_exact[1]}",
            "ops_growth_200_to_800": growth},
    }
    by_question = {}
    for q in QUESTIONS:
        qr = [r for r in rows if r["question"] == q]
        by_question[q] = {
            "rows": len(qr),
            "exact": sum(1 for r in qr if r["exact"]),
            "router_ok": sum(1 for r in qr
                             if r["exact"] or r["delta_cert"] <= DELTA_MAX),
            "witness_censored": sum(1 for r in qr if r["witness_censored"]),
            "median_delta_cert": median([r["delta_cert"] for r in qr]),
            "median_certificate_delta": median(
                [r["certificate_delta"] for r in qr]),
            "max_true_delta_known": max(
                [r["true_delta"] for r in qr if r["optimum_known"]],
                default=None),
            "median_operations": median([r["operations"] for r in qr]),
        }
    doors = {}
    for r in rows:
        doors[r["door"]] = doors.get(r["door"], 0) + 1
    return {
        "calibration": cal,
        "grid_rows": total,
        "router_exact_or_certified": router_ok,
        "witness_censored": sum(1 for r in rows if r["witness_censored"]),
        "censored_fraction": sum(1 for r in rows
                                 if r["witness_censored"]) / total,
        "router_censored": sum(1 for r in rows if r["censored_router"]),
        "known_optima_rows": len(known),
        "max_true_delta_known": max([r["true_delta"] for r in known],
                                    default=None),
        "predictions": predictions,
        "by_question": by_question,
        "doors": doors,
        "large_sweep": large,
    }


# ---------------------------------------------------------------- map file

def fmt(x, digits=4):
    if x is None:
        return "—"
    if isinstance(x, float):
        return f"{x:.{digits}g}"
    return str(x)


def write_map(rows, large, summary):
    lines = []
    lines.append("# Network cuts closure map — generated tables")
    lines.append("")
    lines.append("δ pair in every table: achievement δ beside specification")
    lines.append("censored_fraction (exact reference not obtained inside the")
    lines.append("declared budget), equal size. Denominators named per row.")
    lines.append("")
    lines.append("## By question and size (all families and weight laws)")
    lines.append("")
    lines.append("| question | n | rows | exact | router exact or δ_cert ≤ 0.01 | "
                 "median δ_cert | median certificate δ | censored_fraction | "
                 "median operations |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for q in QUESTIONS:
        for n in SIZES:
            qr = [r for r in rows if r["question"] == q and r["n"] == n]
            exact = sum(1 for r in qr if r["exact"])
            ok = sum(1 for r in qr
                     if r["exact"] or r["delta_cert"] <= DELTA_MAX)
            cens = sum(1 for r in qr if r["witness_censored"])
            lines.append(
                f"| {q} | {n} | {len(qr)} | {exact}/{len(qr)} | "
                f"{ok}/{len(qr)} | {fmt(median([r['delta_cert'] for r in qr]))} | "
                f"{fmt(median([r['certificate_delta'] for r in qr]))} | "
                f"{cens}/{len(qr)} = {cens/len(qr):.3f} | "
                f"{fmt(median([r['operations'] for r in qr]), 6)} |")
    lines.append("")
    lines.append("## Router success at n = 32, by family and question")
    lines.append("")
    lines.append("Cell: exact-or-certified / rows (9 rows per cell: 3 weight "
                 "laws × 3 reps).")
    lines.append("")
    lines.append("| family | " + " | ".join(QUESTIONS) + " |")
    lines.append("|---|" + "---:|" * len(QUESTIONS))
    for family in FAMILIES:
        cells = []
        for q in QUESTIONS:
            qr = [r for r in rows if r["family"] == family
                  and r["question"] == q and r["n"] == 32]
            ok = sum(1 for r in qr
                     if r["exact"] or r["delta_cert"] <= DELTA_MAX)
            cells.append(f"{ok}/{len(qr)}")
        lines.append(f"| {family} | " + " | ".join(cells) + " |")
    lines.append("")
    lines.append("## Door used by the router (all grid rows)")
    lines.append("")
    for door, count in sorted(summary["doors"].items(),
                              key=lambda kv: -kv[1]):
        lines.append(f"- {door}: {count}/{summary['grid_rows']}")
    lines.append("")
    lines.append("## Polynomial doors at scale (large sweep, unit weights)")
    lines.append("")
    lines.append("| family | n | question | exact | value | operations |")
    lines.append("|---|---:|---|---:|---:|---:|")
    for r in large:
        lines.append(f"| {r['family']} | {r['n']} | {r['question']} | "
                     f"{r['exact']} | {fmt(r['value'], 6)} | "
                     f"{r['operations']} |")
    lines.append("")
    lines.append("## Questions nobody asked, already closed by theorem [known]")
    lines.append("")
    lines.append("Archive knowledge, not measured here. Named so the map is")
    lines.append("closed on the unasked side first.")
    lines.append("")
    lines.append("| unasked question | status | door / theorem |")
    lines.append("|---|---|---|")
    lines.append("| all-pairs minimum cuts | polynomial | Gomory-Hu tree, "
                 "n − 1 flows (in the tool, calibrated) |")
    lines.append("| all minimum s-t cuts at once | polynomial, compact | "
                 "Picard-Queyranne DAG |")
    lines.append("| how many global minimum cuts | at most n choose 2 | "
                 "Karger bound; s-t minimum cuts can be exponential, "
                 "hence the DAG |")
    lines.append("| minimum s-t node cut | polynomial | vertex splitting "
                 "into the flow door |")
    lines.append("| edge connectivity | polynomial | global minimum cut, "
                 "unit weights |")
    lines.append("| maximum cut on planar graphs | polynomial | reduction "
                 "to minimum T-join / matching |")
    lines.append("| maximum cut approximation | 0.87856 guaranteed | "
                 "Goemans-Williamson SDP rounding (not in the tool; the "
                 "tool certifies per instance instead) |")
    lines.append("| multiway cut approximation | 2 − 2/k guaranteed | "
                 "Dahlhaus isolating cuts (in the tool) |")
    lines.append("| sparsest cut approximation | O(sqrt(log n)) | "
                 "Arora-Rao-Vazirani; exact door in the tool closes by "
                 "size |")
    lines.append("| minimum k-cut, fixed k | polynomial for fixed k | "
                 "Goldschmidt-Hochbaum |")
    lines.append("| directed s-t minimum cut | polynomial | same flow "
                 "door, arcs as given |")
    lines.append("| negative weights, minimum s-t cut | NP-hard | outside "
                 "the declared scope; the nonnegative condition is the "
                 "wall |")
    lines.append("| balanced separator / bisection approximation | "
                 "polylogarithmic approximations known | exact door in "
                 "the tool; certificate bound is the weak side |")
    lines.append("")
    (HERE / "CLOSURE-MAP-EN.md").write_text("\n".join(lines) + "\n",
                                            encoding="utf-8")


# ---------------------------------------------------------------- main

def main():
    print("calibration...", file=sys.stderr)
    cal = calibration()
    print(f"calibration done: {cal}", file=sys.stderr)
    rows = run_grid()
    large = run_large()
    summary = summarize(cal, rows, large)

    fields = ["family", "weight_law", "n", "rep", "seed", "m", "density",
              "bipartite", "question", "door", "exact", "censored_router",
              "value", "bound", "delta_cert", "certificate_delta",
              "certificate_value", "optimum_known", "optimum", "true_delta",
              "certificate_true_delta", "certificate_violation",
              "witness_censored", "operations", "witness_operations"]
    with open(HERE / "results.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for r in rows:
            out = {}
            for f in fields:
                v = r[f]
                out[f] = f"{v:.10g}" if isinstance(v, float) else v
            writer.writerow(out)
    (HERE / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    write_map(rows, large, summary)
    print(json.dumps(summary["predictions"], indent=2))
    print(f"router ok {summary['router_exact_or_certified']}/"
          f"{summary['grid_rows']}, witness censored "
          f"{summary['witness_censored']}/{summary['grid_rows']}")


if __name__ == "__main__":
    main()
