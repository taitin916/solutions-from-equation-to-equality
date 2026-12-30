"""Main run. Refuses to run unless DECLARATION-EN.md matches FREEZE.lock."""
import csv
import hashlib
import json
import math
import random
import statistics
import sys

from ceilings import ceilings, exact_counts, fourier_integral

CANDIDATES = ["proven_combined", "moment_local", "effective_n",
              "fourier", "fourier_combined"]


def check_freeze():
    h = hashlib.sha256(open("DECLARATION-EN.md", "rb").read()).hexdigest()
    locked = open("FREEZE.lock").read().split()[0]
    if h != locked:
        sys.exit(f"declaration hash {h} != freeze lock {locked}; refusing")
    return h


def targets_for(weights, rng):
    mu = sum(weights) / 2.0
    sigma = math.sqrt(sum(w * w for w in weights) / 4.0)
    planted = sum(w for w in weights if rng.random() < 0.5)
    return [("center", round(mu)), ("planted", planted),
            ("plus1sigma", round(mu + sigma)),
            ("plus2sigma", round(mu + 2 * sigma)),
            ("plus3sigma", round(mu + 3 * sigma))]


def adversarial(name, n, rng):
    if name == "equal1":
        return [1] * n
    if name == "equal2":
        return [2] * n
    if name == "cluster1000":
        return list(range(1000, 1000 + n))
    if name == "cluster_jitter":
        return [1000 + rng.randint(0, n) for _ in range(n)]
    if name == "huge_tiny":
        return [100000] + [1] * (n - 1)
    if name == "huge_small":
        return [10000] + [rng.randint(1, 10) for _ in range(n - 1)]
    if name == "two_scale":
        return [1] * (n // 2) + [1000] * (n - n // 2)
    if name == "arithmetic":
        return list(range(1, n + 1))
    if name == "geometric":
        return [2**i for i in range(n)]
    if name == "duplicates":
        return [rng.choice([100, 101]) for _ in range(n)]
    if name == "sparse":
        return [rng.choice([6, 10, 15]) for _ in range(n)]
    raise ValueError(name)


def percentile(values, q):
    if not values:
        return None
    s = sorted(values)
    idx = min(len(s) - 1, math.ceil(q * len(s)) - 1)
    return s[max(0, idx)]


def main():
    decl_hash = check_freeze()
    cases = []
    seed = 2026123000
    for n in (16, 20, 24, 28):
        for W in (10, 100, 1000):
            for rep in range(12):
                rng = random.Random(seed)
                seed += 1
                cases.append((f"randomW{W}", n, [rng.randint(1, W) for _ in range(n)], rng))
    adv_names = ["equal1", "equal2", "cluster1000", "cluster_jitter",
                  "huge_tiny", "huge_small", "two_scale", "arithmetic",
                  "geometric", "duplicates", "sparse"]
    seed = 2026124000
    for name in adv_names:
        for n in (20, 24, 28):
            for rep in range(4):
                rng = random.Random(seed)
                seed += 1
                cases.append((name, n, adversarial(name, n, rng), rng))

    rows = []
    for family, n, w, rng in cases:
        tg = targets_for(w, rng)
        exact = exact_counts(w, [t for _, t in tg])
        fi, dropped, grid = fourier_integral(w)
        for (tname, t), s in zip(tg, exact):
            c = ceilings(w, t, fourier_i=fi)
            row = {"family": family, "n": n, "target": tname, "t": t, "S": s,
                   "fourier_dropped": dropped, "fourier_grid": grid}
            for key in CANDIDATES:
                row[key] = c[key]
                row[key + "_ratio"] = (c[key] / s) if s > 0 else ""
                row[key + "_break"] = int(c[key] < s)
            rows.append(row)

    with open("results.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    def stats(key, subset):
        ratios = [r[key + "_ratio"] for r in subset if r["S"] > 0]
        breaks = sum(r[key + "_break"] for r in subset)
        return {
            "rows": len(subset),
            "breaks": breaks,
            "delta": breaks / len(subset) if subset else None,
            "censored_fraction": (sum(1 for r in subset if r["S"] == 0) / len(subset)
                                  if subset else None),
            "median_ratio": statistics.median(ratios) if ratios else None,
            "p90_ratio": percentile(ratios, 0.90),
            "max_ratio": max(ratios) if ratios else None,
        }

    center = [r for r in rows if r["target"] in ("center", "planted")]
    far = [r for r in rows if r["target"] in ("plus2sigma", "plus3sigma")]
    summary = {"declaration_sha256": decl_hash, "cases": len(cases),
               "rows": len(rows), "candidates": {}}
    for key in CANDIDATES:
        summary["candidates"][key] = {
            "all": stats(key, rows),
            "center_planted": stats(key, center),
            "far": stats(key, far),
        }
    # per-family fourier_combined center/planted
    fams = {}
    for fam in sorted({r["family"] for r in rows}):
        sub = [r for r in center if r["family"] == fam]
        fams[fam] = stats("fourier_combined", sub)
        fams[fam]["moment_breaks"] = sum(r["moment_local_break"] for r in sub)
    summary["fourier_by_family_center"] = fams
    # door closing: how often the governing ceiling itself is small
    summary["door_closing"] = {
        "ceiling_lt_10": sum(1 for r in rows if r["fourier_combined"] < 10),
        "ceiling_lt_100": sum(1 for r in rows if r["fourier_combined"] < 100),
        "ceiling_lt_1000": sum(1 for r in rows if r["fourier_combined"] < 1000),
        "rows": len(rows),
    }
    fc = summary["candidates"]["fourier_combined"]
    pv = summary["candidates"]["proven_combined"]
    ml = summary["candidates"]["moment_local"]
    summary["predictions"] = {
        "P1_proven_breaks_0": pv["all"]["breaks"] == 0,
        "P2_fourier_breaks_0": fc["all"]["breaks"] == 0,
        "P3_fourier_median_le_1.5_p90_le_3": bool(
            fc["center_planted"]["median_ratio"] <= 1.50
            and fc["center_planted"]["p90_ratio"] <= 3.0),
        "P4_moment_breaks_ge_5pct_center": bool(
            ml["center_planted"]["breaks"] / len(center) >= 0.05),
        "P5_proven_median_ge_10x_fourier": bool(
            pv["center_planted"]["median_ratio"]
            >= 10 * fc["center_planted"]["median_ratio"]),
        "P6_fourier_far_median_le_25": bool(fc["far"]["median_ratio"] <= 25),
    }
    with open("results-summary.json", "w") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
