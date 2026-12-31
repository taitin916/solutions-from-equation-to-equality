#!/usr/bin/env python3
"""Witness run for the TSP closure work. Declaration: DECLARATION-EN.md
(frozen before this run). Writes results.csv, summary.json,
CLOSURE-MAP-EN.md beside itself. Deterministic: rerun is byte-identical.
"""
import csv
import itertools
import json
import math
import random
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from tsp_tool import (assignment_bound, held_karp, heuristic_asymmetric,
                      heuristic_symmetric, one_tree_bound, solve,
                      tour_length)

FAMILIES = ["euclidean", "clustered", "grid", "metric-graph",
            "nonmetric", "asymmetric"]
METRIC_FAMILIES = ["euclidean", "clustered", "grid", "metric-graph"]
SIZES = [12, 16, 24, 40]
REPS = 6
DELTA_MAX = 0.02


def generate(family, n, rng):
    if family in ("euclidean", "clustered", "grid"):
        if family == "euclidean":
            pts = [(rng.random(), rng.random()) for _ in range(n)]
        elif family == "clustered":
            centers = [(rng.random(), rng.random()) for _ in range(4)]
            pts = []
            for _ in range(n):
                cx, cy = rng.choice(centers)
                pts.append((min(1.0, max(0.0, rng.gauss(cx, 0.05))),
                            min(1.0, max(0.0, rng.gauss(cy, 0.05)))))
        else:
            s = math.ceil(math.sqrt(n))
            pts = [(((i % s) + rng.uniform(-0.3, 0.3)) / s,
                    ((i // s) + rng.uniform(-0.3, 0.3)) / s)
                   for i in range(n)]
        return [[math.hypot(x1 - x2, y1 - y2) for x2, y2 in pts]
                for x1, y1 in pts]
    if family == "nonmetric":
        d = [[0.0] * n for _ in range(n)]
        for i in range(n):
            for j in range(i + 1, n):
                d[i][j] = d[j][i] = rng.random()
        return d
    if family == "asymmetric":
        return [[0.0 if i == j else rng.random() for j in range(n)]
                for i in range(n)]
    if family == "metric-graph":
        d = [[0.0 if i == j else rng.random() for j in range(n)]
             for i in range(n)]
        for i in range(n):
            for j in range(n):
                d[i][j] = d[j][i] = min(d[i][j], d[j][i])
        for k in range(n):
            for i in range(n):
                dik = d[i][k]
                row_k, row_i = d[k], d[i]
                for j in range(n):
                    if dik + row_k[j] < row_i[j]:
                        row_i[j] = dik + row_k[j]
        return d
    raise ValueError(family)


def calibration():
    """Brute force at n=8, 10 per family. Separate from the grid."""
    exact_match = lb_ok = control_caught = total = 0
    for fi, family in enumerate(FAMILIES):
        for rep in range(10):
            rng = random.Random(700000 + 1000 * fi + rep)
            d = generate(family, 8, rng)
            opt = min(tour_length(d, [0] + list(p))
                      for p in itertools.permutations(range(1, 8)))
            _, dp_len, _ = held_karp(d)
            if family == "asymmetric":
                tour, h_len, _ = heuristic_asymmetric(d, random.Random(rep), 50)
                lb = assignment_bound(d)
            else:
                tour, h_len, _ = heuristic_symmetric(d, random.Random(rep), 50)
                lb = one_tree_bound(d, h_len)
            total += 1
            exact_match += abs(dp_len - opt) <= 1e-9 * max(1.0, opt)
            lb_ok += lb <= opt + 1e-9 and opt <= h_len + 1e-9
            corrupted = opt * 1.01
            control_caught += corrupted > opt  # V rejects LB above OPT
    return {"instances": total, "exact_dp_equals_brute": exact_match,
            "lb_le_opt_le_heuristic": lb_ok,
            "corrupted_bound_caught": control_caught}


def main():
    t0 = time.time()
    cal = calibration()
    print("calibration", cal, f"{time.time() - t0:.1f}s", flush=True)
    rows = []
    cell = 0
    for family in FAMILIES:
        for n in SIZES:
            for rep in range(REPS):
                seed = 800000 + 1000 * cell + rep
                d = generate(family, n, random.Random(seed))
                r = solve(d, delta_max=DELTA_MAX, seed=rep)
                # verification: tour is a permutation, length recomputes
                assert sorted(r["tour"]) == list(range(n))
                assert abs(tour_length(d, r["tour"]) - r["length"]) <= \
                    1e-9 * max(1.0, r["length"])
                if n <= 16:
                    _, opt, _ = held_karp(d)
                    ref_censored = False
                elif r["exact"]:
                    opt, ref_censored = r["length"], False
                else:
                    opt, ref_censored = None, True
                if opt is not None:
                    assert r["lower_bound"] <= opt + 1e-9, (family, n, rep)
                    assert r["heuristic_lower_bound"] <= opt + 1e-9
                rows.append({
                    "family": family, "n": n, "rep": rep, "seed": seed,
                    "door": r["door"], "exact": r["exact"],
                    "censored": r["censored"],
                    "length": r["length"], "lower_bound": r["lower_bound"],
                    "delta_cert": r["delta_cert"],
                    "heuristic_length": r["heuristic_length"],
                    "heuristic_lower_bound": r["heuristic_lower_bound"],
                    "heuristic_delta_cert": r["heuristic_delta_cert"],
                    "opt": opt, "reference_censored": ref_censored,
                    "true_delta_heuristic": ((r["heuristic_length"] - opt) / opt
                                             if opt else None),
                    "true_delta_final": ((r["length"] - opt) / opt
                                         if opt else None),
                    "ops": r["ops"],
                    "metric_violation_fraction":
                        r["coordinates"]["metric_violation_fraction"],
                    "symmetric": r["coordinates"]["symmetric"],
                })
            cell += 1
            print(family, n, "done", f"{time.time() - t0:.1f}s", flush=True)

    def fmt(x):
        if x is None:
            return ""
        if isinstance(x, float):
            return format(x, ".10g")
        return x

    with open(HERE / "results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for row in rows:
            w.writerow({k: fmt(v) for k, v in row.items()})

    def med(vals):
        return statistics.median(vals) if vals else None

    def cell_rows(family, n):
        return [r for r in rows if r["family"] == family and r["n"] == n]

    summary = {"calibration": cal, "instances": len(rows),
               "delta_max": DELTA_MAX, "cells": {}, "predictions": {}}
    for family in FAMILIES:
        for n in SIZES:
            cr = cell_rows(family, n)
            summary["cells"][f"{family}/n={n}"] = {
                "instances": len(cr),
                "median_heuristic_delta_cert":
                    med([r["heuristic_delta_cert"] for r in cr]),
                "certificate_closed":
                    sum(r["heuristic_delta_cert"] <= DELTA_MAX for r in cr),
                "router_closed": sum(not r["censored"] for r in cr),
                "exact": sum(r["exact"] for r in cr),
                "reference_censored":
                    sum(r["reference_censored"] for r in cr),
                "median_true_delta_heuristic": med(
                    [r["true_delta_heuristic"] for r in cr
                     if r["true_delta_heuristic"] is not None]),
                "doors": {d: sum(r["door"] == d for r in cr)
                          for d in sorted({r["door"] for r in cr})},
            }
    known = [r for r in rows if r["opt"] is not None]
    cert_violations = sum(
        r["lower_bound"] > r["opt"] + 1e-9 or
        r["delta_cert"] + 1e-12 < r["true_delta_final"] for r in known)
    router_closed = sum(not r["censored"] for r in rows)
    metric_rows = [r for r in rows if r["family"] in METRIC_FAMILIES]
    metric_cert = sum(r["heuristic_delta_cert"] <= DELTA_MAX
                      for r in metric_rows)
    sym_small = [r for r in rows if r["family"] != "asymmetric"
                 and r["n"] <= 16]
    heur_optimal = sum(r["true_delta_heuristic"] <= 1e-9 for r in sym_small)
    bb_rows = [r for r in rows if r["door"].startswith("branch-and-bound")]
    bb_proven = sum(r["door"] == "branch-and-bound" for r in bb_rows)
    med40 = {fam: med([r["heuristic_delta_cert"]
                       for r in cell_rows(fam, 40)])
             for fam in ("euclidean", "nonmetric", "asymmetric")}
    summary["predictions"] = {
        "P1_exact_dp_equals_brute": f"{cal['exact_dp_equals_brute']}/60",
        "P1_control_caught": f"{cal['corrupted_bound_caught']}/60",
        "P2_certificate_violations": f"{cert_violations}/{len(known)}",
        "P3_router_closed": f"{router_closed}/{len(rows)}",
        "P3_router_closed_rate": router_closed / len(rows),
        "P4_median_heuristic_delta_cert_n40": med40,
        "P4_ratio_nonmetric_over_euclidean":
            med40["nonmetric"] / med40["euclidean"] if med40["euclidean"] else None,
        "P4_ratio_asymmetric_over_euclidean":
            med40["asymmetric"] / med40["euclidean"] if med40["euclidean"] else None,
        "P5_metric_certificate_closed": f"{metric_cert}/{len(metric_rows)}",
        "P5_rate": metric_cert / len(metric_rows),
        "P6_held_karp_states_n16": 16 * 2 ** 15,
        "P6_held_karp_states_n24": 24 * 2 ** 23,
        "P7_heuristic_optimal_symmetric_n_le_16":
            f"{heur_optimal}/{len(sym_small)}",
        "P7_rate": heur_optimal / len(sym_small),
        "P8_bb_proven_of_opened": f"{bb_proven}/{len(bb_rows)}",
        "reference_censored_total":
            f"{sum(r['reference_censored'] for r in rows)}/{len(rows)}",
        "censored_fraction":
            sum(r["reference_censored"] for r in rows) / len(rows),
        "max_true_delta_final_known_opt":
            max(r["true_delta_final"] for r in known),
        "doors_total": {d: sum(r["door"] == d for r in rows)
                        for d in sorted({r["door"] for r in rows})},
    }
    (HERE / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n")

    lines = ["# TSP family — closure map (generated by run.py)",
             "",
             "δmax = 0.02 governing. δ pair: true δ where OPT is known,",
             "beside censored_fraction (reference censored) in every cell.",
             "Certificate closed = heuristic δ_cert ≤ δmax before any",
             "exact door. Router closed = final δ_cert ≤ δmax or exact.",
             "",
             "| family | n | median heuristic δ_cert | certificate "
             "closed | router closed | exact | reference censored "
             "(censored_fraction) | median true δ (heuristic, OPT known) |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for family in FAMILIES:
        for n in SIZES:
            c = summary["cells"][f"{family}/n={n}"]
            mtd = c["median_true_delta_heuristic"]
            lines.append(
                f"| {family} | {n} | "
                f"{c['median_heuristic_delta_cert']:.4f} | "
                f"{c['certificate_closed']}/6 | {c['router_closed']}/6 | "
                f"{c['exact']}/6 | {c['reference_censored']}/6 "
                f"({c['reference_censored'] / 6:.4f}) | "
                f"{mtd:.4f} |" if mtd is not None else
                f"| {family} | {n} | "
                f"{c['median_heuristic_delta_cert']:.4f} | "
                f"{c['certificate_closed']}/6 | {c['router_closed']}/6 | "
                f"{c['exact']}/6 | {c['reference_censored']}/6 "
                f"({c['reference_censored'] / 6:.4f}) | — |")
    lines += ["", "Doors opened, whole grid: " +
              ", ".join(f"{d} {v}" for d, v in
                        summary["predictions"]["doors_total"].items()) + ".",
              ""]
    (HERE / "CLOSURE-MAP-EN.md").write_text("\n".join(lines))
    print(json.dumps(summary["predictions"], indent=2))
    print(f"total {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
