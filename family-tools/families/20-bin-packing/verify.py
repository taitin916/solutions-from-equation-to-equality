#!/usr/bin/env python3
"""Reproduce every number in the report. References here are written
separately from the tool: set-partition DP over subsets for the exact
cells, direct overlap count for intervals, planted optima by
construction for the witness. Writes results.json and results.csv
(no timings inside, so a rerun is byte-identical)."""
import csv
import json
import math
import random
import statistics
from collections import Counter

import bin_packing as bp

C = 100


# ------------------------------------------------------- brute references
def brute_opt(sizes, cap=C):
    n = len(sizes)
    feasible = []
    for mask in range(1, 1 << n):
        if sum(sizes[i] for i in range(n) if mask >> i & 1) <= cap:
            feasible.append(mask)
    INF = 10 ** 9
    dp = [INF] * (1 << n)
    dp[0] = 0
    for mask in range(1 << n):
        for f in feasible:
            if f & mask == 0:
                dp[mask | f] = min(dp[mask | f], dp[mask] + 1)
    return dp[(1 << n) - 1]


def brute_variable(sizes, bin_types):
    n = len(sizes)
    INF = float("inf")
    dp = [INF] * (1 << n)
    dp[0] = 0
    for mask in range(1 << n):
        rest = [i for i in range(n) if not mask >> i & 1]
        if not rest:
            continue
        # branch on subsets containing the first unpacked item
        first, others = rest[0], rest[1:]
        for sub in range(1 << len(others)):
            chosen = [first] + [others[j] for j in range(len(others))
                                if sub >> j & 1]
            load = sum(sizes[i] for i in chosen)
            fits = [cost for cap, cost in bin_types if load <= cap]
            if fits:
                nmask = mask
                for i in chosen:
                    nmask |= 1 << i
                dp[nmask] = min(dp[nmask], dp[mask] + min(fits))
    return dp[(1 << n) - 1]


def brute_constrained(sizes, cap, ok_bin):
    """Min bins where ok_bin(list of indices) must hold per bin."""
    n = len(sizes)
    feasible = []
    for mask in range(1, 1 << n):
        idx = [i for i in range(n) if mask >> i & 1]
        if sum(sizes[i] for i in idx) <= cap and ok_bin(idx):
            feasible.append(mask)
    INF = 10 ** 9
    dp = [INF] * (1 << n)
    dp[0] = 0
    for mask in range(1 << n):
        for f in feasible:
            if f & mask == 0:
                dp[mask | f] = min(dp[mask | f], dp[mask] + 1)
    return dp[(1 << n) - 1]


def brute_covering(sizes, cap=C):
    n = len(sizes)
    best = 0
    for mask in range(1 << n):
        # dp over masks: covered bins using exactly mask
        pass
    dp = [0] * (1 << n)
    for mask in range(1 << n):
        rest = [i for i in range(n) if not mask >> i & 1]
        for sub in range(1, 1 << len(rest)):
            chosen = [rest[j] for j in range(len(rest)) if sub >> j & 1]
            if sum(sizes[i] for i in chosen) >= cap:
                nmask = mask
                for i in chosen:
                    nmask |= 1 << i
                dp[nmask] = max(dp[nmask], dp[mask] + 1)
    return max(dp)


def brute_max_packed(sizes, cap, K):
    n = len(sizes)
    best = 0
    for mask in range(1 << n):
        chosen = [sizes[i] for i in range(n) if mask >> i & 1]
        if len(chosen) > best and brute_opt(chosen, cap) <= K:
            best = len(chosen)
    return best


def rand_sizes(rng, n, lo=5, hi=95):
    return [rng.randint(lo, hi) for _ in range(n)]


# ------------------------------------------------------------------ cells
def cell_certificate():
    ok = caught_over = caught_drop = caught_lb = infeasible = 0
    trials = 200
    for rep in range(trials):
        rng = random.Random(75000000 + 1 * 100000 + rep)
        sizes = rand_sizes(rng, rng.randint(8, 14))
        while sum(sizes) <= C:
            sizes = rand_sizes(rng, rng.randint(8, 14))
        res = bp.solve(sizes, C)
        ok += bp.verify_certificate(sizes, C, res["packing"], res["LB"])
        caught_over += not bp.verify_certificate(sizes, C, [sizes], res["LB"])
        dropped = [list(b) for b in res["packing"]]
        dropped[0] = dropped[0][1:]
        caught_drop += not bp.verify_certificate(sizes, C, dropped, res["LB"])
        caught_lb += not bp.verify_certificate(
            sizes, C, res["packing"], res["UB"] + 1)
        bad = sizes + [C + rng.randint(1, 50)]
        infeasible += bp.solve(bad, C)["feasible"] is False
    return {"trials": trials, "valid_accepted": ok,
            "overfull_caught": caught_over, "dropped_caught": caught_drop,
            "inflated_lb_caught": caught_lb, "oversize_infeasible": infeasible}


def cell_bounds():
    trials, valid, wins = 200, 0, Counter()
    gaps = []
    for rep in range(trials):
        rng = random.Random(75000000 + 2 * 100000 + rep)
        sizes = rand_sizes(rng, rng.randint(6, 12))
        opt = brute_opt(sizes)
        bounds = bp.lower_bounds(sizes, C)
        valid += all(v <= opt for k, v in bounds.items())
        wins[max((k for k in bounds if k != "best"),
                 key=lambda k: bounds[k])] += 1
        gaps.append(opt - bounds["best"])
    return {"trials": trials, "all_bounds_valid": valid,
            "winning_bound": dict(wins), "median_gap_to_opt": statistics.median(gaps),
            "ladder_exact": sum(1 for g in gaps if g == 0)}


def cell_decision():
    trials, match = 200, 0
    for rep in range(trials):
        rng = random.Random(75000000 + 3 * 100000 + rep)
        sizes = rand_sizes(rng, rng.randint(6, 12))
        opt = brute_opt(sizes)
        for K in (opt - 1, opt, opt + 1):
            match += bp.decision(sizes, C, K) == (K >= opt)
    return {"trials": trials, "checks": trials * 3, "match": match}


def cell_online():
    trials = 200
    ratios = {"next_fit": [], "first_fit": [], "best_fit": [], "harmonic": []}
    exact = 0
    for rep in range(trials):
        rng = random.Random(75000000 + 4 * 100000 + rep)
        sizes = [rng.randint(1, 100) for _ in range(60)]
        res = bp.solve(sizes, C)
        exact += res["exact_proven"]
        denom = res["UB"] if res["exact_proven"] else res["LB"]
        ratios["next_fit"].append(len(bp.next_fit(sizes, C)) / denom)
        ratios["first_fit"].append(len(bp.first_fit(sizes, C)) / denom)
        ratios["best_fit"].append(len(bp.best_fit(sizes, C)) / denom)
        ratios["harmonic"].append(len(bp.harmonic(sizes, C)) / denom)
    return {"trials": trials, "offline_exact": exact,
            "median_ratio": {k: round(statistics.median(v), 4)
                             for k, v in ratios.items()},
            "max_ratio": {k: round(max(v), 4) for k, v in ratios.items()}}


def cell_variable():
    trials, match = 200, 0
    bin_types = [(60, 5), (100, 8), (150, 11)]
    for rep in range(trials):
        rng = random.Random(75000000 + 5 * 100000 + rep)
        sizes = rand_sizes(rng, rng.randint(5, 10), 10, 90)
        match += bp.variable_size(sizes, bin_types)["cost"] == \
            brute_variable(sizes, bin_types)
    return {"trials": trials, "match": match, "bin_types": bin_types}


def cell_cardinality():
    trials, match = 200, 0
    for rep in range(trials):
        rng = random.Random(75000000 + 6 * 100000 + rep)
        sizes = rand_sizes(rng, rng.randint(6, 11), 5, 60)
        k = rng.choice([2, 3])
        match += bp.cardinality(sizes, C, k)["bins"] == \
            brute_constrained(sizes, C, lambda idx: len(idx) <= k)
    return {"trials": trials, "match": match}


def cell_conflicts():
    trials, match = 200, 0
    for rep in range(trials):
        rng = random.Random(75000000 + 7 * 100000 + rep)
        n = rng.randint(6, 11)
        sizes = rand_sizes(rng, n, 5, 60)
        pairs = [(i, j) for i in range(n) for j in range(i + 1, n)
                 if rng.random() < 0.2]
        bad = set(pairs)
        match += bp.conflicts(sizes, C, pairs)["bins"] == brute_constrained(
            sizes, C,
            lambda idx: all((min(a, b), max(a, b)) not in bad
                            for a in idx for b in idx if a < b))
    return {"trials": trials, "match": match}


def cell_interval():
    trials, match = 200, 0
    for rep in range(trials):
        rng = random.Random(75000000 + 8 * 100000 + rep)
        intervals = []
        for _ in range(rng.randint(5, 30)):
            start = rng.randint(0, 50)
            intervals.append((start, start + rng.randint(1, 20)))
        got = bp.interval_packing(intervals)
        overlap = max(sum(1 for s, e in intervals if s <= t < e)
                      for t in range(71))
        valid = all(
            not (got["assignment"][i] == got["assignment"][j]
                 and intervals[i][0] < intervals[j][1]
                 and intervals[j][0] < intervals[i][1])
            for i in range(len(intervals)) for j in range(i + 1, len(intervals)))
        match += got["resources"] == overlap and valid
    return {"trials": trials, "match": match}


def cell_divisible():
    trials, match = 200, 0
    for rep in range(trials):
        rng = random.Random(75000000 + 9 * 100000 + rep)
        sizes = [rng.choice([8, 16, 32, 64]) for _ in range(rng.randint(6, 12))]
        match += len(bp.divisible_packing(sizes, 128)) == brute_opt(sizes, 128)
    return {"trials": trials, "match": match}


def cell_splittable():
    trials, match = 200, 0
    for rep in range(trials):
        rng = random.Random(75000000 + 10 * 100000 + rep)
        sizes = rand_sizes(rng, rng.randint(5, 30))
        bins = bp.splittable(sizes, C)
        match += (len(bins) == math.ceil(sum(sizes) / C)
                  and all(sum(b) <= C for b in bins)
                  and sum(sum(b) for b in bins) == sum(sizes))
    return {"trials": trials, "match": match}


def cell_covering():
    trials, match = 200, 0
    for rep in range(trials):
        rng = random.Random(75000000 + 11 * 100000 + rep)
        sizes = rand_sizes(rng, rng.randint(6, 11), 10, 90)
        match += bp.bin_covering(sizes, C)["covered"] == brute_covering(sizes)
    return {"trials": trials, "match": match}


def cell_max_packed():
    trials, match = 200, 0
    for rep in range(trials):
        rng = random.Random(75000000 + 12 * 100000 + rep)
        sizes = rand_sizes(rng, rng.randint(6, 10), 5, 80)
        K = rng.randint(1, 3)
        match += bp.max_packed(sizes, C, K)["packed"] == \
            brute_max_packed(sizes, C, K)
    return {"trials": trials, "match": match}


def cell_config_dp():
    trials, match = 200, 0
    for rep in range(trials):
        rng = random.Random(75000000 + 13 * 100000 + rep)
        sizes = [rng.choice([10, 20, 30, 40, 60])
                 for _ in range(rng.randint(6, 12))]
        opt, _states = bp.configuration_dp(sizes, C)
        match += opt == brute_opt(sizes)
    return {"trials": trials, "match": match}


def cell_large():
    trials, match = 200, 0
    for rep in range(trials):
        rng = random.Random(75000000 + 14 * 100000 + rep)
        sizes = [rng.randint(51, 100) if rng.random() < 0.6
                 else rng.randint(5, 49) for _ in range(rng.randint(6, 12))]
        res = bp.solve(sizes, C)
        match += res["UB"] == brute_opt(sizes) and res["exact_proven"]
    return {"trials": trials, "match": match}


def cell_solve_exact():
    trials, match, ffd_ok = 200, 0, 0
    for rep in range(trials):
        rng = random.Random(75000000 + 15 * 100000 + rep)
        sizes = rand_sizes(rng, rng.randint(6, 12))
        opt = brute_opt(sizes)
        res = bp.solve(sizes, C)
        match += res["UB"] == opt and res["exact_proven"]
        ffd_ok += len(bp.ffd(sizes, C)) <= math.ceil(11 / 9 * opt) + 1
    return {"trials": trials, "match": match, "ffd_theorem_holds": ffd_ok}


# ---------------------------------------------------------------- witness
def gen_family(family, n, rng):
    if family == "uniform":
        return [rng.randint(1, 100) for _ in range(n)], 100
    if family == "small":
        return [rng.randint(1, 25) for _ in range(n)], 100
    if family == "large":
        return [rng.randint(34, 100) for _ in range(n)], 100
    if family == "bimodal":
        sizes = [rng.randint(51, 90) if i % 2 == 0 else rng.randint(5, 20)
                 for i in range(n)]
        rng.shuffle(sizes)
        return sizes, 100
    if family == "planted":
        sizes = []
        for _ in range(n // 3):
            while True:
                a, b = rng.randint(10, 60), rng.randint(10, 60)
                if 10 <= 100 - a - b <= 60:
                    break
            sizes += [a, b, 100 - a - b]
        rng.shuffle(sizes)
        return sizes, 100
    if family == "triplet":
        return [rng.randint(26, 49) for _ in range(n)], 100
    if family == "few_sizes":
        return [rng.choice([10, 20, 30, 40, 60]) for _ in range(n)], 100
    if family == "divisible":
        return [rng.choice([8, 16, 32, 64]) for _ in range(n)], 128
    raise ValueError(family)


FAMILIES = ["uniform", "small", "large", "bimodal", "planted",
            "triplet", "few_sizes", "divisible"]


def witness():
    rows = []
    for fi, family in enumerate(FAMILIES):
        for n in (24, 48, 96):
            for rep in range(12):
                rng = random.Random(76000000 + fi * 10000 + n * 100 + rep)
                sizes, cap = gen_family(family, n, rng)
                res = bp.solve(sizes, cap)
                ladder = bp.lower_bounds(sizes, cap)["best"]
                rows.append({
                    "family": family, "n": len(sizes), "rep": rep,
                    "capacity": cap, "UB": res["UB"], "LB": res["LB"],
                    "LB_ladder": ladder,
                    "delta_cert": round(res["delta_cert"], 6),
                    "door": res["door"], "exact_proven": res["exact_proven"],
                    "censored": res["censored"],
                    "ffd_bins": len(bp.ffd(sizes, cap)),
                })
    return rows


def summarise(rows):
    total = len(rows)
    within = sum(1 for r in rows if r["exact_proven"]
                 or r["UB"] - r["LB"] <= 1)
    cert_alone = sum(1 for r in rows if r["door"].startswith("certificate") and r["UB"] == r["LB"])
    by_n = {}
    for n in (24, 48, 96):
        sub = [r for r in rows if r["n"] == n]
        by_n[str(n)] = {
            "instances": len(sub),
            "certificate_alone": sum(1 for r in sub if r["door"].startswith("certificate") and r["UB"] == r["LB"]),
            "exact_proven": sum(1 for r in sub if r["exact_proven"]),
            "censored": sum(1 for r in sub if r["censored"]),
        }
    by_family = {}
    for family in FAMILIES:
        sub = [r for r in rows if r["family"] == family]
        by_family[family] = {
            "instances": len(sub),
            "certificate_alone": sum(1 for r in sub if r["door"].startswith("certificate") and r["UB"] == r["LB"]),
            "exact_proven": sum(1 for r in sub if r["exact_proven"]),
            "censored": sum(1 for r in sub if r["censored"]),
            "median_delta_cert": round(
                statistics.median(r["delta_cert"] for r in sub), 6),
            "max_gap_bins": max(r["UB"] - r["LB"] for r in sub),
            "median_ladder_gap": statistics.median(
                r["UB"] - r["LB_ladder"] for r in sub),
            "median_ladder_delta": round(statistics.median(
                (r["UB"] - r["LB_ladder"]) / r["LB_ladder"] for r in sub), 6),
        }
    planted_etc = [r for r in rows
                   if r["family"] in ("planted", "divisible", "few_sizes")]
    ffd_checked = [r for r in rows if r["exact_proven"]]
    return {
        "instances": total,
        "exact_or_within_one_bin": within,
        "certificate_alone": cert_alone,
        "exact_proven": sum(1 for r in rows if r["exact_proven"]),
        "censored": sum(1 for r in rows if r["censored"]),
        "censored_fraction": round(
            sum(1 for r in rows if r["censored"]) / total, 6),
        "by_n": by_n,
        "by_family": by_family,
        "planted_divisible_few_certificate": {
            "instances": len(planted_etc),
            "certificate_alone": sum(1 for r in planted_etc
                                     if r["door"].startswith("certificate") and r["UB"] == r["LB"])},
        "ffd_theorem_witness": {
            "checked_exact": len(ffd_checked),
            "holds": sum(1 for r in ffd_checked
                         if r["ffd_bins"] <= math.ceil(11 / 9 * r["UB"]) + 1)},
        "doors": dict(Counter(r["door"] for r in rows)),
    }


def main():
    cells = {
        "certificate_control": cell_certificate(),
        "lower_bounds": cell_bounds(),
        "decision_K": cell_decision(),
        "online": cell_online(),
        "variable_size": cell_variable(),
        "cardinality": cell_cardinality(),
        "conflicts": cell_conflicts(),
        "interval": cell_interval(),
        "divisible": cell_divisible(),
        "splittable": cell_splittable(),
        "bin_covering": cell_covering(),
        "max_packed": cell_max_packed(),
        "configuration_dp": cell_config_dp(),
        "large_items": cell_large(),
        "solve_exact_small": cell_solve_exact(),
    }
    rows = witness()
    summary = summarise(rows)
    out = {"cells": cells, "witness": summary}
    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, sort_keys=True)
        f.write("\n")
    with open("results.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(out, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
