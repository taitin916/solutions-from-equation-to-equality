#!/usr/bin/env python3
"""Distance between questions: conversion of failure rows along a question ladder.

Stdlib only. Deterministic. Writes results.csv and results.json in its own folder.
Modes:
  python3 experiment.py --calibration   print calibration JSON to stdout (separate cases)
  python3 experiment.py                 run main experiment, write results files
"""
import csv
import itertools
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

NS = [12, 16, 20]
WS = [50, 500]
ATTEMPTS = 2000
CASES_PER_CELL = 10
CAL_CASES_PER_CELL = 20
CAL_SEED_BASE = 1700000
MAIN_SEED_BASE = 1800000
DIFF_BANK = [-200, -100, 0, 100, 200]


def k_of(n):
    return (2 * n) // 3


def make_case(n, W, seed):
    rng = random.Random(seed)
    weights = [rng.randint(1, W) for _ in range(n)]
    while True:
        planted = [rng.random() < 0.5 for _ in range(n)]
        if any(planted) and not all(planted):
            break
    target = sum(w for w, p in zip(weights, planted) if p)
    return weights, planted, target


def attempts(weights, target, seed):
    rng = random.Random(seed)
    n = len(weights)
    total = sum(weights)
    rows = []
    for _ in range(ATTEMPTS):
        chosen = [rng.random() < 0.5 for _ in range(n)]
        s = sum(w for w, c in zip(weights, chosen) if c)
        rows.append({
            "sum": s,
            "card": sum(chosen),
            "first": bool(chosen[0]),
            "diff": 2 * s - total,
            "hit": s == target,
        })
    return rows


def reachable_by_card(weights, max_card, must_first=False):
    """Set of sums achievable with cardinality <= max_card (optionally containing element 0)."""
    # dp[card] = bitset of sums as Python int bitmask
    dp = [0] * (max_card + 1)
    if must_first:
        if max_card < 1:
            return set()
        dp[1] = 1 << weights[0]
        rest = weights[1:]
    else:
        dp[0] = 1
        rest = weights
    for w in rest:
        for c in range(max_card, 0, -1):
            dp[c] |= dp[c - 1] << w
    sums = set()
    for c in range(max_card + 1):
        bits = dp[c]
        s = 0
        while bits:
            if bits & 1:
                sums.add(s)
            bits >>= 1
            s += 1
    return sums


def censored_fractions(weights, n, W):
    """Fraction of bank questions no subset at all answers, per degree."""
    bank_size = n * W + 1  # s in 0..nW
    reach_all = reachable_by_card(weights, n)
    reach_k = reachable_by_card(weights, k_of(n))
    reach_k_first = reachable_by_card(weights, k_of(n), must_first=True)
    total = sum(weights)
    diff_answerable = 0
    for v in DIFF_BANK:
        if (total + v) % 2 == 0 and (total + v) // 2 in reach_all:
            diff_answerable += 1
    return {
        0: 1.0 - len([s for s in reach_all if s <= n * W]) / bank_size,
        1: 1.0 - len([s for s in reach_k if s <= n * W]) / bank_size,
        2: 1.0 - len([s for s in reach_k_first if s <= n * W]) / bank_size,
        3: 1.0 - diff_answerable / len(DIFF_BANK),
    }


def converts(row, d, n):
    if d == 0:
        return True  # bank covers every s in 0..nW; row sum is in range
    if d == 1:
        return row["card"] <= k_of(n)
    if d == 2:
        return row["card"] <= k_of(n) and row["first"]
    if d == 3:
        return row["diff"] in DIFF_BANK
    raise ValueError(d)


def run_cells(seed_base, cases_per_cell):
    cells = []
    cell_index = 0
    for n in NS:
        for W in WS:
            agg = {d: [0, 0] for d in range(4)}  # converted, failures
            cens = {d: [] for d in range(4)}
            cond = {"card": [0, 0], "first": [0, 0], "diff": [0, 0], "joint": [0, 0]}
            hits = 0
            total_rows = 0
            for case in range(cases_per_cell):
                seed = seed_base + cell_index * 10000 + case
                weights, planted, target = make_case(n, W, seed)
                rows = attempts(weights, target, seed + 500000)
                cf = censored_fractions(weights, n, W)
                for d in range(4):
                    cens[d].append(cf[d])
                for row in rows:
                    total_rows += 1
                    if row["hit"]:
                        hits += 1
                        continue
                    for d in range(4):
                        agg[d][1] += 1
                        if converts(row, d, n):
                            agg[d][0] += 1
                    cond["card"][1] += 1
                    cond["first"][1] += 1
                    cond["diff"][1] += 1
                    cond["joint"][1] += 1
                    if row["card"] <= k_of(n):
                        cond["card"][0] += 1
                    if row["first"]:
                        cond["first"][0] += 1
                    if row["diff"] in DIFF_BANK:
                        cond["diff"][0] += 1
                    if row["card"] <= k_of(n) and row["first"]:
                        cond["joint"][0] += 1
            cell = {
                "n": n, "W": W, "k": k_of(n), "cases": cases_per_cell,
                "attempts": total_rows, "hits": hits,
                "failures": agg[0][1],
                "degrees": {},
                "conditions": {name: (v[0] / v[1] if v[1] else None)
                               for name, v in cond.items()},
            }
            for d in range(4):
                conv, fail = agg[d]
                rate = conv / fail if fail else None
                cell["degrees"][str(d)] = {
                    "converted": conv,
                    "conversion": rate,
                    "delta": (1.0 - rate) if rate is not None else None,
                    "censored_fraction": sum(cens[d]) / len(cens[d]),
                }
            cells.append(cell)
            cell_index += 1
    return cells


def overall(cells):
    out = {}
    for d in range(4):
        conv = sum(c["degrees"][str(d)]["converted"] for c in cells)
        fail = sum(c["failures"] for c in cells)
        rate = conv / fail
        # censored: mean over cases (equal cases per cell)
        cens = sum(c["degrees"][str(d)]["censored_fraction"] for c in cells) / len(cells)
        out[str(d)] = {"converted": conv, "failures": fail, "conversion": rate,
                       "delta": 1.0 - rate, "censored_fraction": cens}
    return out


def calibration_120():
    factors = [1, 2, 3, 4, 5]
    target = 120
    removal = []
    for i, f in enumerate(factors):
        rest = factors[:i] + factors[i + 1:]
        prod = 1
        for x in rest:
            prod *= x
        removal.append({"removed": f, "remaining_product": prod,
                        "equals_120": prod == target})
    zeros = [r for r in removal if not r["equals_120"]]
    pairs = [(a, target // a) for a in range(1, target + 1)
             if target % a == 0 and a <= target // a]
    from_first = [(r["removed"], r["remaining_product"]) for r in removal]
    converted = [z for z in zeros
                 if (z["removed"], z["remaining_product"]) in pairs]
    return {
        "removal_rows": removal,
        "zeros": len(zeros),
        "zeros_converted": len(converted),
        "pairs": [list(p) for p in pairs],
        "pairs_from_first_page": len([p for p in from_first if p in pairs]),
        "pairs_total": len(pairs),
    }


def calibration():
    cells = run_cells(CAL_SEED_BASE, CAL_CASES_PER_CELL)
    ov = overall(cells)
    # condition probabilities pooled over calibration failure rows
    # recompute pooled from cell condition rates weighted by failures
    cond = {}
    for name in ("card", "first", "diff", "joint"):
        num = sum(c["conditions"][name] * c["failures"] for c in cells)
        den = sum(c["failures"] for c in cells)
        cond[name] = num / den
    prediction = {
        "0": 1.0,
        "1": cond["card"],
        "2": cond["joint"],
        "3": cond["diff"],
    }
    prediction_product = dict(prediction)
    prediction_product["2"] = cond["card"] * cond["first"]
    return {
        "paper_120": calibration_120(),
        "cells": cells,
        "overall": ov,
        "condition_probabilities": cond,
        "prediction_joint": prediction,
        "prediction_independent_product": prediction_product,
    }


def main():
    if "--calibration" in sys.argv:
        print(json.dumps(calibration(), indent=2, sort_keys=True))
        return
    cells = run_cells(MAIN_SEED_BASE, CASES_PER_CELL)
    locked = {
        "prediction_joint": {"0": 1.0, "1": 0.9205831839436373,
                             "2": 0.442774344252362, "3": 0.005398922722695115},
        "prediction_independent_product_d2": 0.461801488881219,
    }
    result = {"cells": cells, "overall": overall(cells), "locked": locked}
    (HERE / "results.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with open(HERE / "results.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["n", "W", "k", "cases", "attempts", "hits", "failures",
                         "d", "converted", "conversion", "delta",
                         "censored_fraction"])
        for c in cells:
            for d in range(4):
                deg = c["degrees"][str(d)]
                writer.writerow([c["n"], c["W"], c["k"], c["cases"],
                                 c["attempts"], c["hits"], c["failures"], d,
                                 deg["converted"], f"{deg['conversion']:.6f}",
                                 f"{deg['delta']:.6f}",
                                 f"{deg['censored_fraction']:.6f}"])
        ov = result["overall"]
        for d in range(4):
            deg = ov[str(d)]
            writer.writerow(["all", "all", "", sum(c["cases"] for c in cells),
                             sum(c["attempts"] for c in cells),
                             sum(c["hits"] for c in cells), deg["failures"], d,
                             deg["converted"], f"{deg['conversion']:.6f}",
                             f"{deg['delta']:.6f}",
                             f"{deg['censored_fraction']:.6f}"])


if __name__ == "__main__":
    main()
