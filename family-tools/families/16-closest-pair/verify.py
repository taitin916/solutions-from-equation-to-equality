#!/usr/bin/env python3
"""Independent verification for the closest-pair family.

References here are written separately from closest_pair.py: plain
all-pairs enumeration for every cell.  Declaration: DECLARATION-EN.md
(frozen before any run).  Writes results.json and results.csv beside
itself and prints the verdicts.  Stdlib only.
"""

import csv
import json
import math
import random
import statistics
import time
from pathlib import Path

import closest_pair as cp

HERE = Path(__file__).resolve().parent
INF = float("inf")
CELLS = {}
PERF = {}


def cell(name, checked, mismatches, censored=0, **extra):
    CELLS[name] = {"checked": checked, "mismatches": mismatches,
                   "censored": censored, **extra}
    print(f"{name}: {checked - mismatches}/{checked} "
          f"censored={censored} {extra if extra else ''}")


def close(a, b):
    return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))


# ------------------------------------------------------- independent refs

def ref_pairs(points, p=2, groups=None, weights=None):
    """All valid (key, i, j), key = dist_pow or weighted objective."""
    out = []
    n = len(points)
    for i in range(n):
        for j in range(i + 1, n):
            if groups is not None and groups[i] == groups[j]:
                continue
            if p == INF:
                d = max(abs(x - y) for x, y in zip(points[i], points[j]))
                key = d + weights[i] + weights[j] if weights else d
            elif weights is not None:
                d = sum(abs(x - y) ** p
                        for x, y in zip(points[i], points[j])) ** (1.0 / p)
                key = d + weights[i] + weights[j]
            else:
                key = sum(abs(x - y) ** p
                          for x, y in zip(points[i], points[j]))
            out.append((key, i, j))
    return out


def ref_best(points, p=2, groups=None, weights=None):
    pairs = ref_pairs(points, p, groups, weights)
    return min(pairs)[0] if pairs else None


def gen(rng, family, n, dim=2):
    if family == "uniform":
        return [tuple(rng.random() for _ in range(dim)) for _ in range(n)]
    if family == "clustered":
        centers = [tuple(rng.random() for _ in range(dim)) for _ in range(3)]
        return [tuple(c[d] + rng.gauss(0, 0.02) for d in range(dim))
                for c in (rng.choice(centers) for _ in range(n))]
    if family == "gaussian":
        return [tuple(rng.gauss(0, 1) for _ in range(dim)) for _ in range(n)]
    if family == "integer":
        return [tuple(rng.randint(0, 20) for _ in range(dim))
                for _ in range(n)]
    if family == "lattice":
        side = math.ceil(math.sqrt(n))
        return [(i % side, i // side) for i in range(n)]
    if family == "circle":
        return [(math.cos(2 * math.pi * i / n + rng.gauss(0, 0.001)),
                 math.sin(2 * math.pi * i / n + rng.gauss(0, 0.001)))
                for i in range(n)]
    if family == "collinear":
        return [(rng.random() * 10, 2.0) for _ in range(n)]
    if family == "duplicates":
        base = [tuple(rng.random() for _ in range(dim))
                for _ in range(max(2, n // 3))]
        return [rng.choice(base) for _ in range(n)]
    raise ValueError(family)


FAMILIES = ["uniform", "clustered", "gaussian", "integer", "lattice",
            "circle", "collinear", "duplicates"]


# ------------------------------------------------------------------- cells

def c01_certificate():
    ok = caught_a = caught_b = 0
    total = 200
    for rep in range(total):
        rng = random.Random(75000000 + 1 * 100000 + rep)
        pts = gen(rng, FAMILIES[rep % 4], rng.randint(10, 60))
        r = cp.closest_2d_dc(pts)
        v = cp.verify_certificate(pts, r["pair"][0], r["pair"][1], r["key"])
        ok += bool(v["ok"] and v["delta_cert"] == 0.0)
        # corruption (a): farthest pair claimed as closest
        far = max(ref_pairs(pts))
        va = cp.verify_certificate(pts, far[1], far[2], far[0])
        caught_a += not va["ok"]
        # corruption (b): true pair, inflated claimed distance
        vb = cp.verify_certificate(pts, r["pair"][0], r["pair"][1],
                                   r["key"] * 1.5 + 1e-6)
        caught_b += not vb["ok"]
    cell("01-certificate", total, total - ok,
         corrupted_nonclosest_caught=f"{caught_a}/{total}",
         corrupted_inflated_caught=f"{caught_b}/{total}")
    return ok, caught_a, caught_b


def c02_degenerate_ties():
    total, bad = 220, 0
    for rep in range(total):
        rng = random.Random(75000000 + 2 * 100000 + rep)
        kind = rep % 5
        if kind == 0:
            pts = gen(rng, "duplicates", rng.randint(4, 30))
        elif kind == 1:
            pts = [(rng.random(), rng.random())] * rng.randint(0, 1)
        elif kind == 2:
            pts = [(1.0, 1.0)] * rng.randint(2, 10)
        elif kind == 3:
            pts = [(i, 0) for i in range(rng.randint(2, 15))]
        else:
            pts = gen(rng, "lattice", rng.randint(4, 36))
        r = cp.solve(pts)
        ref = ref_best(pts)
        if ref is None:
            bad += r["pair"] is not None
            continue
        bad += not (r["pair"] is not None and close(r["key"], ref))
        if all(isinstance(c, int) for pt in pts for c in pt):
            ref_ties = sum(1 for k, _, _ in ref_pairs(pts) if k == ref)
            bad += cp.count_ties(pts, ref) != ref_ties
    cell("02-degenerate-ties", total, bad)


def c03_grouped():
    total, bad = 220, 0
    for rep in range(total):
        rng = random.Random(75000000 + 3 * 100000 + rep)
        n = rng.randint(6, 30)
        pts = gen(rng, FAMILIES[rep % len(FAMILIES)], n)
        groups = [rng.randrange(2 if rep % 2 else 3) for _ in range(n)]
        if len(set(groups)) < 2:
            groups[0] = 1 - groups[0]
        r = cp.solve(pts, groups=groups)
        bad += not close(r["key"], ref_best(pts, groups=groups))
        bad += groups[r["pair"][0]] == groups[r["pair"][1]]
    cell("03-grouped-bichromatic", total, bad)


def c04_weighted():
    total, bad = 220, 0
    for rep in range(total):
        rng = random.Random(75000000 + 4 * 100000 + rep)
        n = rng.randint(5, 30)
        pts = gen(rng, FAMILIES[rep % 4], n)
        weights = [rng.random() * 0.5 for _ in range(n)]
        r = cp.solve(pts, weights=weights)
        bad += not close(r["objective"], ref_best(pts, weights=weights))
    cell("04-weighted", total, bad)


def c05_k_closest():
    total, bad = 220, 0
    for rep in range(total):
        rng = random.Random(75000000 + 5 * 100000 + rep)
        n = rng.randint(8, 30)
        pts = gen(rng, FAMILIES[rep % len(FAMILIES)], n)
        k = min(5, n * (n - 1) // 2)
        r = cp.k_closest(pts, k)
        ref = sorted(kk for kk, _, _ in ref_pairs(pts))[:k]
        bad += len(r["pairs"]) != k or any(
            not close(e["key"], ref[t]) for t, e in enumerate(r["pairs"]))
    cell("05-k-closest", total, bad)


def c06_threshold():
    total, bad = 220, 0
    for rep in range(total):
        rng = random.Random(75000000 + 6 * 100000 + rep)
        n = rng.randint(8, 35)
        pts = gen(rng, FAMILIES[rep % 4], n)
        keys = sorted(kk for kk, _, _ in ref_pairs(pts))
        r_thr = math.sqrt(keys[len(keys) // 4])
        r = cp.pairs_within(pts, r_thr)
        ref = {(i, j) for kk, i, j in ref_pairs(pts)
               if kk <= r_thr * r_thr * (1 + 1e-12)}
        got = {e["pair"] for e in r["pairs"]}
        bad += got != ref or r["count"] != len(ref)
    cell("06-threshold-pairs", total, bad)


def c07_all_nearest():
    total, bad = 220, 0
    for rep in range(total):
        rng = random.Random(75000000 + 7 * 100000 + rep)
        n = rng.randint(5, 35)
        dim = 2 + rep % 3
        pts = gen(rng, FAMILIES[rep % 4], n, dim=dim)
        r = cp.all_nearest(pts)
        for e in r["neighbors"]:
            i = e["index"]
            ref = min(sum((x - y) ** 2 for x, y in zip(pts[i], pts[j]))
                      for j in range(n) if j != i)
            bad += not close(e["key"], ref)
    cell("07-all-nearest", total, bad)


def c08_diameter():
    total, bad = 220, 0
    for rep in range(total):
        rng = random.Random(75000000 + 8 * 100000 + rep)
        n = rng.randint(4, 40)
        pts = gen(rng, FAMILIES[rep % len(FAMILIES)], n)
        r = cp.diameter_2d(pts)
        bad += not close(r["key"], max(kk for kk, _, _ in ref_pairs(pts)))
    cell("08a-diameter-2d-hull", total, bad)
    bad = 0
    for rep in range(total):
        rng = random.Random(75000000 + 8 * 100000 + 50000 + rep)
        n = rng.randint(5, 30)
        dim = 3 + rep % 3
        pts = gen(rng, "uniform", n, dim=dim)
        r = cp.dual_farthest(pts)
        bad += not close(r["key"], max(kk for kk, _, _ in ref_pairs(pts)))
    cell("08b-diameter-d-dim", total, bad)


def c09_dynamic():
    total, bad = 220, 0
    for rep in range(total):
        rng = random.Random(75000000 + 9 * 100000 + rep)
        n = rng.randint(10, 30)
        pts = gen(rng, FAMILIES[rep % 4], n)
        inc = cp.IncrementalClosestPair()
        for t, pt in enumerate(pts):
            inc.insert(pt)
            if t >= 1:
                bad += not close(inc.best_d2, ref_best(pts[:t + 1]))
        # deletion by declared rebuild, twice
        rest = list(pts)
        for _ in range(2):
            idx = rng.randrange(len(rest))
            inc.delete(idx)
            del rest[idx]
            if len(rest) >= 2:
                bad += not close(inc.best_d2, ref_best(rest))
    cell("09-dynamic-insert-delete", total, bad)


def c10_toroidal():
    total, bad = 220, 0
    for rep in range(total):
        rng = random.Random(75000000 + 10 * 100000 + rep)
        n = rng.randint(5, 30)
        lx, ly = 1.0 + rng.random(), 1.0 + rng.random()
        pts = [(rng.random() * lx, rng.random() * ly) for _ in range(n)]
        r = cp.closest_toroidal(pts, (lx, ly))
        ref = INF
        for i in range(n):
            for j in range(i + 1, n):
                dx = abs(pts[i][0] - pts[j][0]); dx = min(dx, lx - dx)
                dy = abs(pts[i][1] - pts[j][1]); dy = min(dy, ly - dy)
                ref = min(ref, dx * dx + dy * dy)
        bad += not close(r["key"], ref)
    cell("10-toroidal", total, bad)


def c11_spherical():
    total, bad = 220, 0
    for rep in range(total):
        rng = random.Random(75000000 + 11 * 100000 + rep)
        n = rng.randint(5, 30)
        pts = [(rng.uniform(-80, 80), rng.uniform(-180, 180))
               for _ in range(n)]
        r = cp.closest_spherical(pts, radius=6371.0)
        ref = INF
        for i in range(n):
            for j in range(i + 1, n):
                p1, p2 = math.radians(pts[i][0]), math.radians(pts[j][0])
                dp = p2 - p1
                dl = math.radians(pts[j][1] - pts[i][1])
                h = (math.sin(dp / 2) ** 2
                     + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2)
                ref = min(ref, 2 * math.asin(min(1.0, math.sqrt(h))))
        bad += not close(r["angle_rad"], ref)
    cell("11-spherical", total, bad)


def c12_hamming():
    total, bad = 220, 0
    for rep in range(total):
        rng = random.Random(75000000 + 12 * 100000 + rep)
        bits = (16, 32, 64)[rep % 3]
        n = rng.randint(8, 40)
        codes = [rng.getrandbits(bits) for _ in range(n)]
        if rep % 7 == 0:
            codes[1] = codes[0]
        r = cp.closest_hamming(codes)
        ref = min((codes[i] ^ codes[j]).bit_count()
                  for i in range(n) for j in range(i + 1, n))
        bad += r["distance"] != ref
        below = cp.hamming_within(codes, ref - 1, bits)
        at = cp.hamming_within(codes, ref, bits)
        bad += below["pair"] is not None
        bad += at["pair"] is None or at["distance"] > ref
    cell("12-hamming", total, bad)


def c13_metrics():
    total, bad = 220, 0
    ps = [1, INF, 3, 1.5]
    for rep in range(total):
        rng = random.Random(75000000 + 13 * 100000 + rep)
        p = ps[rep % 4]
        n = rng.randint(5, 30)
        dim = 2 + rep % 3
        pts = gen(rng, FAMILIES[rep % 4], n, dim=dim)
        r = cp.solve(pts, p=p)
        bad += not close(r["key"], ref_best(pts, p=p))
    cell("13-lp-metrics", total, bad)


def c14_d_dim():
    total, bad = 220, 0
    for rep in range(total):
        rng = random.Random(75000000 + 14 * 100000 + rep)
        dim = 2 + rep % 7
        n = rng.randint(10, 40)
        pts = gen(rng, "uniform" if rep % 2 else "gaussian", n, dim=dim)
        r = cp.dual_closest(pts)
        bad += not close(r["key"], ref_best(pts))
    cell("14-d-dimensional", total, bad)


def c15_1d():
    total, bad = 220, 0
    for rep in range(total):
        rng = random.Random(75000000 + 15 * 100000 + rep)
        n = rng.randint(2, 40)
        pts = [(rng.randint(0, 50),) if rep % 2 else (rng.random() * 10,)
               for _ in range(n)]
        r = cp.solve(pts)
        bad += not close(r["key"], ref_best(pts))
    cell("15-1d", total, bad)


def c16_2d_engines():
    total, bad = 220, 0
    for rep in range(total):
        rng = random.Random(75000000 + 16 * 100000 + rep)
        n = rng.randint(4, 80)
        pts = gen(rng, FAMILIES[rep % len(FAMILIES)], n)
        ref = ref_best(pts)
        bad += not close(cp.closest_2d_dc(pts)["key"], ref)
        inc = cp.IncrementalClosestPair()
        for pt in pts:
            inc.insert(pt)
        bad += not close(inc.best_d2, ref)
    cell("16-2d-dc-and-grid", total, bad)


def c18_router():
    total, bad = 240, 0
    doors = {}
    for rep in range(total):
        rng = random.Random(75000000 + 18 * 100000 + rep)
        kind = rep % 8
        if kind == 0:
            pts, kw = gen(rng, "duplicates", 20), {}
        elif kind == 1:
            pts, kw = [(rng.random() * 5,) for _ in range(20)], {}
        elif kind == 2:
            pts, kw = gen(rng, "uniform", 20), {}
        elif kind == 3:
            pts, kw = gen(rng, "uniform", 120), {}
        elif kind == 4:
            pts, kw = gen(rng, "uniform", 25, dim=3), {}
        elif kind == 5:
            pts = gen(rng, "uniform", 25)
            kw = {"groups": [rng.randrange(2) for _ in range(25)]}
            kw["groups"][0], kw["groups"][1] = 0, 1
        elif kind == 6:
            pts = gen(rng, "uniform", 25)
            kw = {"weights": [rng.random() * 0.3 for _ in range(25)]}
        else:
            pts, kw = gen(rng, "uniform", 25, dim=3), {"p": 1}
        r = cp.solve(pts, **kw)
        doors[r["method"]] = doors.get(r["method"], 0) + 1
        ref = ref_best(pts, p=kw.get("p", 2), groups=kw.get("groups"),
                       weights=kw.get("weights"))
        got = r.get("objective", r["key"])
        bad += not close(got, ref)
    cell("18-router", total, bad, doors=doors)


# -------------------------------------------------------------------- perf

def perf():
    # P3: divide-and-conquer evaluation count, n=20,000 uniform
    ratios = []
    for rep in range(10):
        rng = random.Random(76000000 + rep)
        pts = [(rng.random(), rng.random()) for _ in range(20000)]
        ratios.append(cp.closest_2d_dc(pts)["evals"] / 20000)
    PERF["P3_dc_evals_per_n_median"] = statistics.median(ratios)
    # extra, unasked: lattice + clustered evaluation counts
    side = math.ceil(math.sqrt(20000))
    lattice = [(i % side, i // side) for i in range(20000)]
    PERF["dc_evals_per_n_lattice"] = cp.closest_2d_dc(lattice)["evals"] / 20000
    rng = random.Random(76000100)
    clustered = gen(rng, "clustered", 20000)
    PERF["dc_evals_per_n_clustered"] = \
        cp.closest_2d_dc(clustered)["evals"] / 20000

    # P4: brute vs divide-and-conquer timing crossover
    PERF["P4_crossover"] = {}
    for n in (250, 500, 1000, 2000):
        rng = random.Random(76001000 + n)
        pts = [(rng.random(), rng.random()) for _ in range(n)]
        tb, td = [], []
        for _ in range(5):
            t = time.perf_counter(); cp.brute(pts); tb.append(time.perf_counter() - t)
            t = time.perf_counter(); cp.closest_2d_dc(pts); td.append(time.perf_counter() - t)
        PERF["P4_crossover"][str(n)] = {
            "brute_s": statistics.median(tb), "dc_s": statistics.median(td)}

    # P5: dimension curse in the dual kd-tree
    PERF["P5_dual_eval_fraction"] = {}
    for d in (2, 4, 8, 16):
        fracs = []
        for rep in range(5):
            rng = random.Random(76100000 + d * 100 + rep)
            pts = [tuple(rng.random() for _ in range(d)) for _ in range(2000)]
            r = cp.dual_closest(pts)
            fracs.append(r["evals"] / (2000 * 1999 / 2))
        PERF["P5_dual_eval_fraction"][str(d)] = statistics.median(fracs)

    # P6: incremental grid neighbour checks
    means = []
    for rep in range(5):
        rng = random.Random(76200000 + rep)
        pts = [(rng.random(), rng.random()) for _ in range(20000)]
        inc = cp.IncrementalClosestPair()
        for pt in pts:
            inc.insert(pt)
        assert close(inc.best_d2, cp.closest_2d_dc(pts)["key"])
        means.append(inc.checks / 20000)
    PERF["P6_grid_checks_per_insertion_median"] = statistics.median(means)

    # P7: diameter hull
    hulls, cand = [], []
    for rep in range(5):
        rng = random.Random(76300000 + rep)
        pts = [(rng.random(), rng.random()) for _ in range(20000)]
        r = cp.diameter_2d(pts)
        hulls.append(r["hull_size"])
        cand.append(r["candidates"] / r["hull_size"])
    PERF["P7_hull_size_median"] = statistics.median(hulls)
    PERF["P7_candidates_per_hull_median"] = statistics.median(cand)

    # P8 + cell 17: large scale with certificate audit
    rng = random.Random(76400000)
    pts = [(rng.random(), rng.random()) for _ in range(200000)]
    t = time.perf_counter()
    r = cp.closest_2d_dc(pts)
    elapsed = time.perf_counter() - t
    t = time.perf_counter()
    v = cp.verify_certificate(pts, r["pair"][0], r["pair"][1], r["key"])
    audit = time.perf_counter() - t
    PERF["P8_large"] = {"n": 200000, "dc_s": elapsed, "evals": r["evals"],
                        "distance": math.sqrt(r["key"]),
                        "certificate_ok": v["ok"], "audit_s": audit,
                        "audit_checks": v["checks"]}
    cell("17-large-200k", 1, 0 if v["ok"] else 1,
         dc_s=round(elapsed, 3), audit_checks=v["checks"])


def main():
    cert = c01_certificate()
    c02_degenerate_ties(); c03_grouped(); c04_weighted(); c05_k_closest()
    c06_threshold(); c07_all_nearest(); c08_diameter(); c09_dynamic()
    c10_toroidal(); c11_spherical(); c12_hamming(); c13_metrics()
    c14_d_dim(); c15_1d(); c16_2d_engines()
    perf()
    c18_router()

    total_checked = sum(c["checked"] for c in CELLS.values())
    total_bad = sum(c["mismatches"] for c in CELLS.values())
    total_censored = sum(c["censored"] for c in CELLS.values())
    preds = {
        "P1": total_bad == 0 and total_censored == 0,
        "P2": cert == (200, 200, 200),
        "P3": PERF["P3_dc_evals_per_n_median"] <= 20,
        "P4": (PERF["P4_crossover"]["500"]["dc_s"]
               < PERF["P4_crossover"]["500"]["brute_s"]),
        "P5": (PERF["P5_dual_eval_fraction"]["16"]
               >= 10 * PERF["P5_dual_eval_fraction"]["2"]),
        "P6": PERF["P6_grid_checks_per_insertion_median"] <= 15,
        "P7": (PERF["P7_hull_size_median"] <= 120
               and PERF["P7_candidates_per_hull_median"] <= 4),
        "P8": PERF["P8_large"]["dc_s"] <= 60 and PERF["P8_large"]["certificate_ok"],
    }
    summary = {"cells": CELLS, "perf": PERF, "predictions": preds,
               "total_checked": total_checked, "total_mismatches": total_bad,
               "censored_fraction": total_censored / total_checked}
    (HERE / "results.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    with open(HERE / "results.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["cell", "checked", "mismatches", "censored"])
        for name, c in CELLS.items():
            w.writerow([name, c["checked"], c["mismatches"], c["censored"]])
    print(json.dumps({"predictions": preds, "perf": PERF,
                      "total_checked": total_checked,
                      "total_mismatches": total_bad,
                      "censored_fraction": summary["censored_fraction"]},
                     indent=2))
    return 0 if all(preds.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
