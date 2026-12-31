#!/usr/bin/env python3
"""Witness grid for the knapsack closure map. Declaration: DECLARATION-EN.md §1.
Deterministic; writes results.csv, summary.json, CLOSURE-MAP-EN.md.
Reference optimum: B&B to 300k nodes, else numpy DP by capacity when
C <= 400,000 (witness only), else censored reference. The tool itself is
stdlib-only (knapsack_tool.py)."""
import csv
import itertools
import json
import math
import random
import statistics
from collections import Counter
from pathlib import Path

from knapsack_tool import (_bnb, _density_order, _greedy, _validate, solve)

HERE = Path(__file__).parent
FAMILIES = ["uncorrelated", "weakly-correlated", "strongly-correlated",
            "inverse-strongly-correlated", "subset-sum", "similar-weights"]
NS, WS, FS, REPS = [20, 40, 80], [10, 1000, 100000], [0.2, 0.5, 0.8], 6


def gen(family, n, W, f, seed):
    rng = random.Random(seed)
    items = []
    for _ in range(n):
        if family == "similar-weights":
            w = rng.randint(W, W + W // 10)
            v = rng.randint(1, W)
        else:
            w = rng.randint(1, W)
            if family == "uncorrelated":
                v = rng.randint(1, W)
            elif family == "weakly-correlated":
                v = max(1, w + rng.randint(-W // 10, W // 10))
            elif family == "strongly-correlated":
                v = w + W // 10
            elif family == "inverse-strongly-correlated":
                v = (W + 1 - w) + W // 10
            else:  # subset-sum
                v = w
        items.append((w, v))
    capacity = int(f * sum(w for w, _ in items))
    return items, capacity


def brute(items, capacity):
    return max((sum(v for _, v in c)
                for r in range(len(items) + 1)
                for c in itertools.combinations(items, r)
                if sum(w for w, _ in c) <= capacity), default=0)


def calibration():
    ok, caught, total = 0, 0, 0
    for fi, family in enumerate(FAMILIES):
        for rep in range(50):
            n = 12 + rep % 7
            W = [10, 1000, 100000][rep % 3]
            f = FS[rep % 3]
            items, capacity = gen(family, n, W, f, 900000 + 1000 * fi + rep)
            opt = brute(items, capacity)
            r = solve(items, capacity, delta_max=0.0, budget=10 ** 9)
            total += 1
            ok += int(r["exact"] and r["value"] == opt
                      and r["chosen_weight"] <= capacity)
            # corrupted-bound control: UB scaled by 0.99 must break V
            if not (r["value"] <= opt <= r["upper_bound"] * 0.99):
                caught += 1
    return {"exact_vs_brute": f"{ok}/{total}", "corrupted_bound_caught": caught,
            "of": total}


def reference(items, capacity):
    """Returns (opt or None, bnb_nodes, bnb_finished, source)."""
    usable = [t for t in _validate(items, capacity) if t[1] <= capacity]
    order = _density_order(usable)
    gv, gc, _ = _greedy(order, capacity)
    val, _, nodes, _, finished = _bnb(order, capacity, gv, gc, 300_000)
    if finished:
        return val, nodes, True, "bnb"
    if capacity <= 400_000:
        import numpy as np
        dp = np.zeros(capacity + 1, dtype=np.int64)
        for _, w, v in usable:
            dp[w:] = np.maximum(dp[w:], dp[:capacity + 1 - w] + v)
        return int(dp[capacity]), nodes, False, "dp-capacity-numpy-witness"
    return None, nodes, False, "censored"


def spearman(xs, ys):
    def ranks(vals):
        order = sorted(range(len(vals)), key=lambda i: vals[i])
        r = [0.0] * len(vals)
        i = 0
        while i < len(vals):
            j = i
            while j + 1 < len(vals) and vals[order[j + 1]] == vals[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return r
    rx, ry = ranks(xs), ranks(ys)
    mx, my = statistics.mean(rx), statistics.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else 0.0


def median(vals):
    return statistics.median(vals) if vals else None


def main():
    cal = calibration()
    rows = []
    cell = 0
    for family in FAMILIES:
        for n in NS:
            for W in WS:
                for f in FS:
                    for rep in range(REPS):
                        seed = 700000 + 1000 * cell + rep
                        items, capacity = gen(family, n, W, f, seed)
                        r = solve(items, capacity)  # delta_max .01, budget 5e6
                        opt, bnb_nodes, bnb_fin, source = reference(items, capacity)
                        if opt is None and r["exact"]:
                            opt, source = r["value"], "router-exact"
                        coords = r["coordinates"]
                        pred = coords["predicted_costs"]
                        cheapest = min(pred, key=lambda d: pred[d])
                        true_delta = ((opt - r["value"]) / opt
                                      if opt else None)
                        cert_ok = (r["value"] <= opt <= r["upper_bound"] + 1e-9
                                   and r["delta_cert"] + 1e-12 >=
                                   (opt - r["value"]) / r["upper_bound"]
                                   if opt is not None and r["upper_bound"] else None)
                        rows.append({
                            "family": family, "n": n, "W": W, "f": f, "rep": rep,
                            "seed": seed, "capacity": capacity,
                            "total_weight": coords["total_weight"],
                            "total_value": coords["total_value"],
                            "corr": coords["weight_value_corr"],
                            "core_size": coords["core_size"],
                            "lp_bound": coords["lp_bound"],
                            "lp_gap_rel": coords["lp_gap_rel"],
                            "door": r["door"], "value": r["value"],
                            "upper_bound": r["upper_bound"],
                            "delta_cert": r["delta_cert"],
                            "exact": r["exact"], "censored": r["censored"],
                            "ops": r["ops"],
                            "cheapest_predicted_door": cheapest,
                            "cheapest_predicted_cost": pred[cheapest],
                            "bnb_nodes": bnb_nodes, "bnb_finished": bnb_fin,
                            "opt": opt, "opt_source": source,
                            "true_delta": true_delta,
                            "lp_gap_opt": ((coords["lp_bound"] - opt) / opt
                                           if opt else None),
                            "cert_ok": cert_ok,
                        })
                    cell += 1

    with open(HERE / "results.csv", "w", newline="") as fh:
        wtr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wtr.writeheader()
        for row in rows:
            wtr.writerow({k: (f"{v:.10g}" if isinstance(v, float) else v)
                          for k, v in row.items()})

    total = len(rows)
    success = sum(1 for r in rows if r["exact"] or r["delta_cert"] <= 0.01)
    cert_rows = [r for r in rows if r["cert_ok"] is not None]
    cert_violations = sum(1 for r in cert_rows if not r["cert_ok"])
    ref_censored = sum(1 for r in rows if r["opt"] is None)

    def cell_rows(family, n, W, f):
        return [r for r in rows if r["family"] == family and r["n"] == n
                and r["W"] == W and r["f"] == f]

    bnb_med = {fam: median([r["bnb_nodes"] for r in cell_rows(fam, 80, 1000, 0.5)])
               for fam in FAMILIES}
    lp_gap = {n: median([r["lp_gap_opt"] for r in cell_rows("uncorrelated", n, 1000, 0.5)
                         if r["lp_gap_opt"] is not None]) for n in NS}
    w10 = [r for r in rows if r["W"] == 10]
    w10_dp = sum(1 for r in w10 if r["cheapest_predicted_door"] == "dp_capacity")
    big20 = [r for r in rows if r["W"] == 100000 and r["n"] == 20]
    big20_ok = sum(1 for r in big20
                   if r["cheapest_predicted_door"] in ("mitm", "bnb"))
    fin = [r for r in rows if r["bnb_finished"]]
    rho = spearman([r["core_size"] for r in fin],
                   [math.log10(max(r["bnb_nodes"], 1)) for r in fin])

    summary = {
        "calibration": cal,
        "instances": total,
        "router_success_exact_or_delta_cert_le_0.01": f"{success}/{total}",
        "router_success_share": success / total,
        "router_censored": sum(1 for r in rows if r["censored"]),
        "reference_censored": ref_censored,
        "censored_fraction_reference": ref_censored / total,
        "certificate_violations": cert_violations,
        "certificate_rows_checked": len(cert_rows),
        "door_counts": dict(Counter(r["door"] for r in rows)),
        "cheapest_predicted_door_counts": dict(
            Counter(r["cheapest_predicted_door"] for r in rows)),
        "bnb_median_nodes_n80_W1000_f0.5": bnb_med,
        "lp_gap_opt_median_uncorrelated_W1000_f0.5": {str(k): v for k, v in lp_gap.items()},
        "cheapest_is_dp_capacity_at_W10": f"{w10_dp}/{len(w10)}",
        "cheapest_is_mitm_or_bnb_at_W100000_n20": f"{big20_ok}/{len(big20)}",
        "spearman_core_vs_log10_bnb_nodes_finished": rho,
        "bnb_finished_rows": f"{len(fin)}/{total}",
        "delta_cert_median_by_family": {
            fam: median([r["delta_cert"] for r in rows if r["family"] == fam])
            for fam in FAMILIES},
        "delta_cert_max": max(r["delta_cert"] for r in rows),
        "true_delta_max_known_opt": max(
            (r["true_delta"] for r in rows if r["true_delta"] is not None),
            default=None),
        "descriptive_delta_cert_thresholds_share": {
            str(t): sum(1 for r in rows if r["delta_cert"] <= t) / total
            for t in (0.01, 0.001, 0.0001, 0.0)},
        "predictions": {
            "P1_known_calibration": cal["exact_vs_brute"] == "300/300"
                                    and cal["corrupted_bound_caught"] > 0,
            "P2_known_certificate": cert_violations == 0,
            "P3_open_router_95pct": success / total >= 0.95,
            "P4_open_bnb_ordering_10x": (
                bnb_med["strongly-correlated"] >= 10 * bnb_med["uncorrelated"]
                and bnb_med["subset-sum"] >= 10 * bnb_med["uncorrelated"]),
            "P5_open_lp_gap_halves": lp_gap[80] < lp_gap[20] / 2,
            "P6_open_cheapest_door": w10_dp == len(w10) and big20_ok == len(big20),
            "P7_open_core_spearman_0.7": rho >= 0.7,
        },
    }
    (HERE / "summary.json").write_text(
        json.dumps(summary, indent=1, sort_keys=True) + "\n")

    # closure map tables (generated, never hand-typed)
    lines = ["# Knapsack closure map — generated tables", "",
             "Medians over 6 instances per cell, f = 0.5 unless stated.",
             "δ pair: achievement δ_cert median beside reference",
             "censored_fraction for the same cells.", ""]
    for n in NS:
        lines += [f"## n = {n}, f = 0.5", "",
                  "| family | W | core | LP gap rel | δ_cert median | "
                  "B&B nodes median | cheapest exact door (mode) | "
                  "cheapest predicted cost median | ref censored |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for family in FAMILIES:
            for W in WS:
                cr = cell_rows(family, n, W, 0.5)
                mode = Counter(r["cheapest_predicted_door"] for r in cr).most_common(1)[0][0]
                lines.append(
                    f"| {family} | {W} | {median([r['core_size'] for r in cr]):.0f} "
                    f"| {median([r['lp_gap_rel'] for r in cr]):.5f} "
                    f"| {median([r['delta_cert'] for r in cr]):.5f} "
                    f"| {median([r['bnb_nodes'] for r in cr]):.0f} "
                    f"| {mode} "
                    f"| {median([r['cheapest_predicted_cost'] for r in cr]):.3g} "
                    f"| {sum(1 for r in cr if r['opt'] is None)}/{len(cr)} |")
        lines.append("")
    lines += ["## Door used by the router (all 972 instances)", ""]
    for door, count in sorted(summary["door_counts"].items()):
        lines.append(f"- {door}: {count}/{total}")
    lines += ["", "## Cheapest predicted exact door (all 972 instances)", ""]
    for door, count in sorted(summary["cheapest_predicted_door_counts"].items()):
        lines.append(f"- {door}: {count}/{total}")
    lines.append("")
    (HERE / "CLOSURE-MAP-EN.md").write_text("\n".join(lines))
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
