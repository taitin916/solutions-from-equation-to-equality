#!/usr/bin/env python3
"""Witness run for the number-partitioning closure map.

Calibration against brute force first (separate from the grid), then
the declared grid.  Writes results.csv, summary.json and
CLOSURE-MAP-EN.md beside itself.  Deterministic seeds throughout;
rerunning produces byte-identical outputs.
"""
import csv
import itertools
import json
import random
import statistics
from collections import Counter, defaultdict
from pathlib import Path

import partition_tool as pt

HERE = Path(__file__).resolve().parent
FAMILIES = ["uniform", "near-equal", "geometric", "two-giants",
            "clustered", "planted-perfect"]
GRID_N = [24, 40, 64]
GRID_B = [8, 24, 40, 64]
REPS = 6
DELTA_MAX = 0.01
BUDGET_OPS = 5_000_000
BNB_NODE_CAP = 100_000


def generate(family, n, b, rng):
    if family == "uniform":
        return [rng.randint(1, 1 << b) for _ in range(n)]
    if family == "near-equal":
        base = 1 << b
        return [base + rng.randint(0, base // 16) for _ in range(n)]
    if family == "geometric":
        a = []
        for i in range(n):
            e = round(i * b / max(1, n - 1))
            a.append((1 << e) + rng.randint(0, 1 << max(0, e - 2)))
        rng.shuffle(a)
        return a
    if family == "two-giants":
        giants = [1 << b, (1 << b) - (1 << (b - 2))]
        rest = [rng.randint(1, 1 << max(0, b - 8)) for _ in range(n - 2)]
        a = giants + rest
        rng.shuffle(a)
        return a
    if family == "clustered":
        half = n // 2
        a = [rng.randint(1 << (b - 1), 1 << b) for _ in range(half)]
        a += [rng.randint(1, 1 << max(1, b // 2))
              for _ in range(n - half)]
        rng.shuffle(a)
        return a
    if family == "planted-perfect":
        while True:
            a = [rng.randint(1, 1 << b) for _ in range(n - 1)]
            signs = [rng.choice([1, -1]) for _ in range(n - 1)]
            last = abs(sum(s * x for s, x in zip(signs, a)))
            if 0 < last <= (1 << (b + 2)):
                a.append(last)
                rng.shuffle(a)
                return a
    raise ValueError(family)


def brute(a):
    """(optimal difference, unordered optimal partition count)."""
    total = sum(a)
    sums = [0]
    for x in a:
        sums = sums + [s + x for s in sums]
    d_opt = min(abs(total - 2 * s) for s in sums)
    low = (total - d_opt) // 2
    subsets = sum(1 for s in sums if s == low)
    count = subsets // 2 if d_opt == 0 else subsets
    return d_opt, count


def calibration():
    rows = 300
    checks = Counter()
    totals = Counter()
    for i in range(rows):
        family = FAMILIES[i % len(FAMILIES)]
        n = 8 + (i % 13)
        b = [4, 8, 12, 16][i % 4]
        rng = random.Random(910000 + i)
        a = generate(family, n, b, rng)
        d_opt, count = brute(a)
        res = pt.solve(a, exact=True)
        totals["exact"] += 1
        checks["exact"] += res["exact"] and res["difference"] == d_opt
        totals["verify"] += 1
        checks["verify"] += pt.verify(a, res)
        totals["count"] += 1
        checks["count"] += pt.count_optimal(a) == count
        enum = pt.enumerate_optimal(a, k=5)
        totals["enumerate"] += 1
        checks["enumerate"] += bool(enum) and all(
            abs(sum(s * x for s, x in zip(signs, a))) == d_opt
            for signs in enum)
        approx = pt.approx_partition(a, 0.05)
        totals["approx"] += 1
        checks["approx"] += approx["difference"] <= d_opt + 0.05 * sum(a)
        fixed = {0: 1}
        pa = pt.preassigned(a, fixed, exact=True)
        rest = a[1:]
        d_pre = min(abs(a[0] + sum(s * x for s, x in zip(signs, rest)))
                    for signs in itertools.product([1, -1],
                                                   repeat=len(rest)))
        totals["preassigned"] += 1
        checks["preassigned"] += pa["difference"] == d_pre
        if n <= 10:
            best = min(
                max(sum(a[t] for t in range(n) if assign[t] == j)
                    for j in range(3))
                for assign in itertools.product(range(3), repeat=n))
            kw = pt.k_way(a, 3)
            totals["k_way"] += 1
            checks["k_way"] += kw["exact"] and kw["makespan"] == best
        # controls: corrupted lower bound and flipped number, both
        # run through the verifier itself on the corrupted data
        g = res["coordinates"]["gcd"] or 1
        corrupted = dict(res)
        corrupted["lower_bound"] = res["lower_bound"] + 2 * g
        totals["control_corrupted_lb"] += 1
        checks["control_corrupted_lb"] += not pt.verify(a, corrupted)
        flipped = list(a)
        flipped[0] += 2 * g
        totals["control_flipped_number"] += 1
        checks["control_flipped_number"] += not pt.verify(flipped, res)
    return {k: {"passed": checks[k], "total": totals[k]}
            for k in sorted(totals)}


def reference(a, heuristic_signs, heuristic_d):
    """Exact reference attempt, declared doors and caps.

    Returns (difference or None, door, ops, censored)."""
    coords = pt.coordinates(a)
    if coords["n"] <= 40:
        _, d, ops = pt.mitm_exact(a)
        return d, "mitm", ops, False
    if coords["dp_predicted_ops"] <= BUDGET_OPS:
        _, d, ops = pt.dp_exact(a)
        return d, "dp", ops, False
    if heuristic_d == coords["lower_bound"]:
        return heuristic_d, "certificate", 0, False
    _, d, nodes, completed = pt.bnb_exact(
        a, node_cap=BNB_NODE_CAP,
        incumbent=(heuristic_d, heuristic_signs))
    if completed:
        return d, "bnb", nodes, False
    return None, "bnb", nodes, True


def grid():
    rows = []
    cell = 0
    for family in FAMILIES:
        for n in GRID_N:
            for b in GRID_B:
                for rep in range(REPS):
                    seed = 700000 + 1000 * cell + rep
                    rng = random.Random(seed)
                    a = generate(family, n, b, rng)
                    coords = pt.coordinates(a)
                    h_signs, h_d, _ = pt.heuristic(a)
                    res = pt.solve(a, delta_max=DELTA_MAX,
                                   budget_ops=BUDGET_OPS,
                                   bnb_node_cap=BNB_NODE_CAP)
                    ref_d, ref_door, ref_ops, ref_cens = reference(
                        a, h_signs, h_d)
                    total = coords["total"]
                    cheapest = ("dp" if coords["dp_predicted_ops"]
                                <= coords["mitm_predicted_ops"]
                                else "mitm")
                    rows.append({
                        "family": family, "n": n, "b": b, "rep": rep,
                        "seed": seed, "total": total,
                        "bits": coords["bits"],
                        "kappa": round(coords["kappa_bits_per_number"], 6),
                        "expected_log2_perfect": round(
                            coords["expected_log2_perfect_uniform"], 6),
                        "lower_bound": coords["lower_bound"],
                        "heuristic_d": h_d,
                        "heuristic_delta_cert": (h_d - coords["lower_bound"]) / total,
                        "router_door": res["door"],
                        "router_d": round(res["difference"]),
                        "router_delta_cert": res["delta_cert"],
                        "router_exact": int(res["exact"]),
                        "router_censored": int(res["censored"]),
                        "router_ops": res["ops"],
                        "reference_d": "" if ref_d is None else ref_d,
                        "reference_door": ref_door,
                        "reference_ops": ref_ops,
                        "reference_censored": int(ref_cens),
                        "true_delta": ("" if ref_d is None else
                                       (round(res["difference"]) - ref_d) / total),
                        "dp_predicted_ops": coords["dp_predicted_ops"],
                        "mitm_predicted_ops": coords["mitm_predicted_ops"],
                        "cheapest_predicted_exact": cheapest,
                    })
                cell += 1
    return rows


def median(xs):
    return statistics.median(xs) if xs else None


def summarize(cal, rows):
    total_rows = len(rows)
    known = [r for r in rows if not r["reference_censored"]]
    cert_violations = sum(
        1 for r in known
        if not (r["lower_bound"] <= r["reference_d"] <= r["router_d"]
                and r["router_delta_cert"] >= r["true_delta"] - 1e-15))
    router_ok = sum(1 for r in rows
                    if r["router_exact"]
                    or r["router_delta_cert"] <= DELTA_MAX)
    by_n = {}
    for n in GRID_N:
        sub = [r for r in rows if r["n"] == n]
        by_n[str(n)] = {
            "rows": len(sub),
            "router_exact": sum(r["router_exact"] for r in sub),
            "router_censored": sum(r["router_censored"] for r in sub),
            "reference_censored": sum(r["reference_censored"]
                                      for r in sub),
            "median_delta_cert": median([r["router_delta_cert"]
                                         for r in sub]),
        }
    uniform_64_64 = [r for r in rows if r["family"] == "uniform"
                     and r["n"] == 64 and r["b"] == 64]
    giants = [r for r in rows if r["family"] == "two-giants"]
    giants_known = [r for r in giants if not r["reference_censored"]]
    planted = {}
    for n in GRID_N:
        sub = [r for r in rows if r["family"] == "planted-perfect"
               and r["n"] == n]
        planted[str(n)] = {
            "rows": len(sub),
            "heuristic_perfect": sum(1 for r in sub
                                     if r["heuristic_d"] == 0),
            "router_exact": sum(r["router_exact"] for r in sub),
        }
    return {
        "calibration": cal,
        "grid_rows": total_rows,
        "certificate_violations": cert_violations,
        "reference_known_rows": len(known),
        "router_exact_or_certified": router_ok,
        "router_censored": sum(r["router_censored"] for r in rows),
        "reference_censored": sum(r["reference_censored"] for r in rows),
        "max_true_delta": max((r["true_delta"] for r in known),
                              default=None),
        "door_used": dict(Counter(r["router_door"] for r in rows)),
        "cheapest_predicted_exact": dict(
            Counter(r["cheapest_predicted_exact"] for r in rows)),
        "by_n": by_n,
        "uniform_n64_b64": {
            "rows": len(uniform_64_64),
            "median_delta_cert": median(
                [r["router_delta_cert"] for r in uniform_64_64]),
            "reference_censored": sum(r["reference_censored"]
                                      for r in uniform_64_64),
            "router_exact": sum(r["router_exact"]
                                for r in uniform_64_64),
        },
        "two_giants": {
            "rows": len(giants),
            "known_rows": len(giants_known),
            "heuristic_optimal_known": sum(
                1 for r in giants_known
                if r["heuristic_d"] == r["reference_d"]),
            "heuristic_delta_above_max": sum(
                1 for r in giants
                if r["heuristic_delta_cert"] > DELTA_MAX),
            "router_exact": sum(r["router_exact"] for r in giants),
        },
        "planted_perfect": planted,
        "family_router_exact": {
            fam: sum(r["router_exact"] for r in rows
                     if r["family"] == fam)
            for fam in FAMILIES},
        "family_rows": {fam: sum(1 for r in rows if r["family"] == fam)
                        for fam in FAMILIES},
    }


def closure_map(rows):
    lines = [
        "# Number partitioning closure map -- generated tables",
        "",
        "Medians over 6 instances per cell.  delta_cert is the router's",
        "certified deficiency (difference - lower bound) / total;",
        "reference censored counts exact-reference attempts that hit",
        "the declared node cap, beside it at the same size.",
        "",
    ]
    for n in GRID_N:
        lines += [f"## n = {n}", "",
                  "| family | b | median delta_cert | router exact | "
                  "router door (mode) | reference censored | "
                  "median router ops |",
                  "|---|---:|---:|---:|---|---:|---:|"]
        for family in FAMILIES:
            for b in GRID_B:
                sub = [r for r in rows if r["family"] == family
                       and r["n"] == n and r["b"] == b]
                door = Counter(r["router_door"] for r in sub).most_common(1)[0][0]
                lines.append(
                    f"| {family} | {b} | "
                    f"{median([r['router_delta_cert'] for r in sub]):.3e} | "
                    f"{sum(r['router_exact'] for r in sub)}/{len(sub)} | "
                    f"{door} | "
                    f"{sum(r['reference_censored'] for r in sub)}/{len(sub)} | "
                    f"{median([r['router_ops'] for r in sub]):.0f} |")
        lines.append("")
    lines += ["## Door used by the router (all rows)", ""]
    for door, count in sorted(Counter(r["router_door"]
                                      for r in rows).items()):
        lines.append(f"- {door}: {count}/{len(rows)}")
    lines += ["", "## Cheapest predicted exact door (all rows)", ""]
    for door, count in sorted(Counter(
            r["cheapest_predicted_exact"] for r in rows).items()):
        lines.append(f"- {door}: {count}/{len(rows)}")
    lines.append("")
    return "\n".join(lines)


def main():
    cal = calibration()
    rows = grid()
    summary = summarize(cal, rows)
    with open(HERE / "results.csv", "w", newline="",
              encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (HERE / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    (HERE / "CLOSURE-MAP-EN.md").write_text(closure_map(rows),
                                            encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
