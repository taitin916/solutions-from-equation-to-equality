import random, json, csv, statistics, math, sys
from pathlib import Path
import numpy as np

# Python 3.12.3, numpy 1.26.4; rest standard library.
# Door constant III (Edgeworth correction), declaration frozen in
# DECLARATION-EN.md / FREEZE.lock before the main run.
# Same grid, versions, dense DP and generation as session II; new seeds.
# Dense DP counting (uint64; every counter <= 2^n <= 2^40 < 2^64, so
# nothing overflows, nothing removed for counters).

HERE = Path(__file__).parent
NS = [16, 20, 24, 28, 32, 36, 40]
WS = [50, 200, 1000]
REPS = 100

# Session II pooled (n >= 24) median q per version and W, recomputed from
# that session's results.csv; the locked P2 baseline for this session.
SESSION_II_MEDIAN_Q = {
    ("center", 50): 0.9896983953,
    ("center", 200): 0.9894111398,
    ("center", 1000): 0.9899939923,
    ("planted", 50): 0.9973652386,
    ("planted", 200): 0.9958513391,
    ("planted", 1000): 0.9967876378,
}


def dp_dense(weights, target):
    counts = np.zeros(target + 1, dtype=np.uint64)
    counts[0] = 1
    for wi in weights:
        if wi <= target:
            counts[wi:] = counts[wi:] + counts[: target + 1 - wi]
    return int(counts[target])


def predictions_for_case(w, target):
    """Session II conditional-normal prediction and its Edgeworth form."""
    n = len(w)
    g = 0
    for x in w:
        g = math.gcd(g, x)
    mu_c = sum(w) / 2
    sigma_c = math.sqrt(sum(x * x for x in w) / 4)
    gamma2 = -2 * sum(x ** 4 for x in w) / (sum(x * x for x in w) ** 2)
    z = (target - mu_c) / sigma_c
    factor = 1 + gamma2 / 24 * (z ** 4 - 6 * z ** 2 + 3)
    if target % g != 0:
        s_pred = 0.0
    else:
        s_pred = (g * (1 << n) / (sigma_c * math.sqrt(2 * math.pi))
                  * math.exp(-(z ** 2) / 2))
    return dict(g=g, mu_c=mu_c, sigma_c=sigma_c, gamma2=gamma2, z=z,
                edgeworth_factor=factor, S_pred=s_pred,
                S_pred2=s_pred * factor)


def calibration():
    # 1. Dense DP against brute force, separate seed, not in the result.
    rng = random.Random(849000001)
    for _ in range(200):
        n = rng.randint(1, 14)
        W = rng.choice(WS)
        w = [rng.randint(1, W) for _ in range(n)]
        t = rng.randint(0, sum(w))
        brute = sum(1 for mask in range(1 << n)
                    if sum(w[i] for i in range(n) if mask >> i & 1) == t)
        assert dp_dense(w, t) == brute
    print("calibration ok: dense DP matches brute force (200 cases, n <= 14)")

    # 2. Edgeworth formula against hand arithmetic on one fixed case.
    w = [1, 2, 3, 4]
    target = 5
    got = predictions_for_case(w, target)
    mu = 10 / 2
    sigma = math.sqrt(30 / 4)
    gamma2 = -2 * (1 + 16 + 81 + 256) / (30 ** 2)
    z = (target - mu) / sigma
    factor = 1 + gamma2 / 24 * (z ** 4 - 6 * z ** 2 + 3)
    s_pred = 16 / (sigma * math.sqrt(2 * math.pi)) * math.exp(-z ** 2 / 2)
    for key, expected in [("mu_c", mu), ("sigma_c", sigma),
                          ("gamma2", gamma2), ("z", z),
                          ("edgeworth_factor", factor), ("S_pred", s_pred),
                          ("S_pred2", s_pred * factor)]:
        assert abs(got[key] - expected) < 1e-12, (key, got[key], expected)
    print("calibration ok: gamma2, z, Edgeworth factor and S_pred2 match "
          "hand arithmetic on weights [1, 2, 3, 4], target 5 "
          f"(gamma2={gamma2:.6f}, z={z:.6f}, factor={factor:.6f})")

    # 3. Separate calibration cases: the correction is finite, positive and
    #    actually moves the prediction (median factor away from 1), so the
    #    grid can discriminate q from q2. These cases do not enter the result.
    for version in ["center", "planted"]:
        factors = []
        for wi, W in enumerate(WS):
            Ex = (W + 1) / 2
            for n in NS:
                for rep in range(10):
                    seed = 849100000 + wi * 100000 + n * 100 + rep
                    rng = random.Random(seed)
                    w = [rng.randint(1, W) for _ in range(n)]
                    key = [rng.random() < 0.5 for _ in range(n)]
                    if not any(key):
                        key[0] = True
                    target = (round(n * Ex / 2) if version == "center"
                              else sum(x for x, kk in zip(w, key) if kk))
                    p = predictions_for_case(w, target)
                    assert math.isfinite(p["edgeworth_factor"])
                    assert p["edgeworth_factor"] > 0
                    factors.append(p["edgeworth_factor"])
        med = statistics.median(factors)
        print(f"calibration {version}: median Edgeworth factor {med:.6f} "
              f"over {len(factors)} separate cases")
        assert abs(med - 1) > 0.001


def main():
    calibration()
    rows = []
    for wi, W in enumerate(WS):
        Ex = (W + 1) / 2
        for n in NS:
            for rep in range(REPS):
                seed = 840000000 + wi * 1000000 + n * 1000 + rep
                rng = random.Random(seed)
                w = [rng.randint(1, W) for _ in range(n)]
                key = [rng.random() < 0.5 for _ in range(n)]
                if not any(key):
                    key[0] = True
                targets = {
                    "center": round(n * Ex / 2),
                    "planted": sum(x for x, kk in zip(w, key) if kk),
                }
                door_S = (1 << n) / (W * math.sqrt(n))
                for version, target in targets.items():
                    S = dp_dense(w, target)
                    p = predictions_for_case(w, target)
                    if p["S_pred"] == 0:
                        q = None
                        q2 = None
                        removed = "g_does_not_divide_target"
                    elif p["edgeworth_factor"] <= 0:
                        q = S / p["S_pred"]
                        q2 = None
                        removed = "edgeworth_factor_nonpositive"
                    else:
                        q = S / p["S_pred"]
                        q2 = S / p["S_pred2"]
                        removed = ""
                    rows.append(dict(
                        version=version, n=n, W=W, seed=seed, target=target,
                        S=S, mu_c=p["mu_c"], sigma_c=p["sigma_c"], g=p["g"],
                        gamma2=p["gamma2"], z=p["z"],
                        edgeworth_factor=p["edgeworth_factor"],
                        S_pred=p["S_pred"], S_pred2=p["S_pred2"],
                        q=q, q2=q2, door_predicted_S=door_S, r=S / door_S,
                        removed_reason=removed,
                    ))
            print("done", W, n, flush=True)

    with open(HERE / "results.json", "w") as f:
        json.dump(rows, f, indent=1)
    with open(HERE / "results.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)

    def sub(version=None, W=None, n=None, n_min=None):
        out = rows
        if version is not None:
            out = [r for r in out if r["version"] == version]
        if W is not None:
            out = [r for r in out if r["W"] == W]
        if n is not None:
            out = [r for r in out if r["n"] == n]
        if n_min is not None:
            out = [r for r in out if r["n"] >= n_min]
        return out

    print("\nper-cell: version W n med_q med_q2 mean_q2 med_r mean_r")
    for version in ["center", "planted"]:
        for W in WS:
            for n in NS:
                cell = sub(version, W, n)
                qs = [r["q"] for r in cell if r["q"] is not None]
                q2s = [r["q2"] for r in cell if r["q2"] is not None]
                print(version, W, n,
                      f"{statistics.median(qs):.4f}",
                      f"{statistics.median(q2s):.4f}",
                      f"{statistics.mean(q2s):.4f}",
                      f"{statistics.median(r['r'] for r in cell):.4f}",
                      f"{statistics.mean(r['r'] for r in cell):.4f}")

    print("\nP1 pooled n>=24 median q2 (band 1 +- 0.005):")
    for version in ["center", "planted"]:
        for W in WS:
            q2s = [r["q2"] for r in sub(version, W, n_min=24)
                   if r["q2"] is not None]
            med = statistics.median(q2s)
            print(version, W, f"median_q2={med:.6f}", f"diff={med - 1:+.6f}",
                  "PASS" if abs(med - 1) <= 0.005 else "LOSE",
                  f"cases={len(q2s)}")

    print("\nP2 |median q2 - 1| pooled n>=24 vs session II |median q - 1| "
          "(must be smaller):")
    for version in ["center", "planted"]:
        for W in WS:
            q2s = [r["q2"] for r in sub(version, W, n_min=24)
                   if r["q2"] is not None]
            d_new = abs(statistics.median(q2s) - 1)
            d_old = abs(SESSION_II_MEDIAN_Q[(version, W)] - 1)
            print(version, W, f"II={d_old:.6f}", f"III={d_new:.6f}",
                  "PASS" if d_new < d_old else "LOSE")

    print("\ng and removals:")
    cases = {(r["W"], r["n"], r["seed"]): r["g"] for r in rows}
    print("cases with g > 1:", sum(1 for g in cases.values() if g > 1),
          "of", len(cases))
    print("rows with S_pred = 0:", sum(1 for r in rows if r["S_pred"] == 0),
          "of", len(rows))
    print("rows with Edgeworth factor <= 0:",
          sum(1 for r in rows if r["edgeworth_factor"] <= 0), "of", len(rows))

    print("\ndelta beside censored_fraction (q2 outside 1 +- 0.10):")
    for version in ["center", "planted", None]:
        cell = sub(version) if version else rows
        retained = [r for r in cell if r["q2"] is not None]
        out = sum(1 for r in retained if abs(r["q2"] - 1) > 0.10)
        removed = len(cell) - len(retained)
        print(version or "all",
              f"delta={out}/{len(retained)}={out / len(retained):.4f}",
              f"| censored_fraction={removed}/{len(cell)}={removed / len(cell):.4f}")
    print("rows", len(rows))


if __name__ == "__main__":
    if "--calibration" in sys.argv:
        calibration()
    else:
        main()
