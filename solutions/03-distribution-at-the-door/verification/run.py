import random, json, csv, statistics, math, sys
from pathlib import Path
import numpy as np

# Python 3.12.3, numpy 1.26.4; rest standard library.
# Circle 2: Poisson at the door. Declaration frozen in DECLARATION-EN.md /
# FREEZE.lock before the main run. Calibration seeds are separate and do
# not enter the result.
#
# Model: weights uniform 1..W, W = round(c * 2^n / sqrt(n)), planted key
# each element with probability 1/2. S = exact number of subsets summing
# to the planted target (meet-in-the-middle). lambda = circle-1 Edgeworth
# conditional prediction for that case. Prediction: S = 1 + X,
# X ~ Poisson(lambda); i.e. total mean Lambda = 1 + lambda and the key
# share subtracted from Lambda is exactly 1.

HERE = Path(__file__).parent
NS = [20, 24, 28, 32]
CS = [0.03, 0.1, 0.3]
REPS = 500


def W_of(n, c):
    return round(c * (1 << n) / math.sqrt(n))


def subset_sums(w):
    s = np.array([0], dtype=np.int64)
    for x in w:
        s = np.concatenate([s, s + x])
    return s


def count_exact(w, t):
    h = len(w) // 2
    a = subset_sums(w[:h])
    b = np.sort(subset_sums(w[h:]))
    lo = np.searchsorted(b, t - a, side="left")
    hi = np.searchsorted(b, t - a, side="right")
    return int(np.sum(hi - lo))


def lambda_edgeworth(w, t):
    n = len(w)
    g = 0
    for x in w:
        g = math.gcd(g, x)
    mu = sum(w) / 2
    sigma = math.sqrt(sum(x * x for x in w) / 4)
    gamma2 = -2 * sum(x ** 4 for x in w) / (sum(x * x for x in w) ** 2)
    z = (t - mu) / sigma
    factor = 1 + gamma2 / 24 * (z ** 4 - 6 * z * z + 3)
    lam = (g * (1 << n) / (sigma * math.sqrt(2 * math.pi))
           * math.exp(-z * z / 2) * factor)
    return lam, z, factor, g


def make_case(seed, n, c):
    W = W_of(n, c)
    rng = random.Random(seed)
    w = [rng.randint(1, W) for _ in range(n)]
    key = [rng.random() < 0.5 for _ in range(n)]
    if not any(key):
        key[0] = True
    t = sum(x for x, k in zip(w, key) if k)
    return W, w, key, t


def poisson_pmf(k, mu):
    return math.exp(-mu + k * math.log(mu) - math.lgamma(k + 1)) if mu > 0 else float(k == 0)


def predicted_props(lams, max_s):
    """Mixture proportions for S = 1 + Poisson(lambda_i), s = 0..max_s."""
    pred = np.zeros(max_s + 1)
    for lam in lams:
        # recurrence from k=0
        p = math.exp(-lam)
        for k in range(max_s):
            if k > 0:
                p *= lam / k
            pred[k + 1] += p / len(lams)
    return pred


def ks_distance(S, lams):
    max_s = int(max(max(S), max(lams) + 25))
    pred = predicted_props(lams, max_s)
    obs = np.bincount(np.array(S, dtype=int), minlength=max_s + 1) / len(S)
    ks = float(np.abs(np.cumsum(obs) - np.cumsum(pred)).max())
    tv = float(0.5 * np.abs(obs - pred).sum())
    return ks, tv, obs, pred


def calibration():
    # 1. Meet-in-the-middle against brute force, separate seeds.
    rng = random.Random(940000001)
    for _ in range(200):
        n = rng.randint(1, 14)
        W = rng.choice([50, 1000, 100000])
        w = [rng.randint(1, W) for _ in range(n)]
        t = rng.randint(0, sum(w))
        brute = sum(1 for mask in range(1 << n)
                    if sum(w[i] for i in range(n) if mask >> i & 1) == t)
        assert count_exact(w, t) == brute
    print("calibration ok: meet-in-the-middle matches brute force (200 cases, n <= 14)")

    # 2. Edgeworth lambda against hand arithmetic.
    w, t = [1, 2, 3, 4], 5
    lam, z, factor, g = lambda_edgeworth(w, t)
    mu, sigma = 5.0, math.sqrt(30 / 4)
    gamma2 = -2 * 354 / 900
    zz = (t - mu) / sigma
    ff = 1 + gamma2 / 24 * (zz ** 4 - 6 * zz * zz + 3)
    expected = 16 / (sigma * math.sqrt(2 * math.pi)) * math.exp(-zz * zz / 2) * ff
    assert abs(lam - expected) < 1e-12 and abs(z - zz) < 1e-12 and abs(factor - ff) < 1e-12
    print(f"calibration ok: lambda matches hand arithmetic (lambda={lam:.6f})")

    # 3. Separate calibration cases discriminate the key share:
    #    extra mean = lambda (key share 1 from Lambda = 1 + lambda)
    #    against extra mean = lambda - 1. n=24, c=0.3, 300 cases.
    S, lams = [], []
    for rep in range(300):
        seed = 940100000 + rep
        W, w, key, t = make_case(seed, 24, 0.3)
        S.append(count_exact(w, t))
        lams.append(lambda_edgeworth(w, t)[0])
    extra_mean = statistics.mean(s - 1 for s in S)
    lam_mean = statistics.mean(lams)
    ks_lam, _, _, _ = ks_distance(S, lams)
    ks_lam_m1, _, _, _ = ks_distance(S, [max(l - 1, 0.0) for l in lams])
    print(f"calibration key-share: extra mean {extra_mean:.4f}, mean lambda {lam_mean:.4f}, "
          f"mean lambda-1 {lam_mean - 1:.4f}, KS(lambda) {ks_lam:.4f}, KS(lambda-1) {ks_lam_m1:.4f}")
    assert abs(extra_mean - lam_mean) < abs(extra_mean - (lam_mean - 1))
    assert ks_lam < ks_lam_m1
    print("calibration ok: grid discriminates the key share; extra mean tracks lambda")


def main():
    calibration()
    rows = []
    for ci, c in enumerate(CS):
        for n in NS:
            for rep in range(REPS):
                seed = 950000000 + ci * 1000000 + n * 1000 + rep
                W, w, key, t = make_case(seed, n, c)
                S = count_exact(w, t)
                lam, z, factor, g = lambda_edgeworth(w, t)
                removed = "" if lam > 0 else "lambda_nonpositive"
                # 90% predictive interval for S under 1 + Poisson(lambda)
                lo = hi = None
                if lam > 0:
                    cdf, k = 0.0, 0
                    while True:
                        cdf += poisson_pmf(k, lam)
                        if lo is None and cdf >= 0.05:
                            lo = k + 1
                        if cdf >= 0.95:
                            hi = k + 1
                            break
                        k += 1
                rows.append(dict(n=n, c=c, W=W, seed=seed, target=t, S=S,
                                 lam=lam, z=z, edgeworth_factor=factor, g=g,
                                 key_size=sum(key), pred_lo90=lo, pred_hi90=hi,
                                 outside90=(None if lo is None else int(not (lo <= S <= hi))),
                                 removed_reason=removed))
            print("done", c, n, flush=True)

    with open(HERE / "results.json", "w") as f:
        json.dump(rows, f, indent=1)
    with open(HERE / "results.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)

    kept = [r for r in rows if not r["removed_reason"]]
    censored = 1 - len(kept) / len(rows)
    summary = {"cells": {}, "pooled": {}, "censored_fraction": censored,
               "delta_outside90": statistics.mean(r["outside90"] for r in kept)}

    def analyse(label, sub):
        S = [r["S"] for r in sub]
        lams = [r["lam"] for r in sub]
        ks, tv, obs, pred = ks_distance(S, lams)
        ks_alt, _, _, _ = ks_distance(S, [max(l - 1, 0.0) for l in lams])
        extra = [s - 1 for s in S]
        resid = [e - l for e, l in zip(extra, lams)]
        out = dict(cases=len(sub), mean_S=statistics.mean(S),
                   mean_lambda=statistics.mean(lams),
                   mean_extra=statistics.mean(extra),
                   mean_ratio=statistics.mean(extra) / statistics.mean(lams),
                   var_S=statistics.variance(S),
                   dispersion=statistics.variance(resid) / statistics.mean(lams),
                   ks=ks, tv_raw=tv, ks_lambda_minus_1=ks_alt,
                   p1_obs=float(obs[1]), p1_pred=float(pred[1]),
                   delta_outside90=statistics.mean(r["outside90"] for r in sub),
                   props_obs=[float(x) for x in obs[:16]],
                   props_pred=[float(x) for x in pred[:16]])
        print(label, f"cases={out['cases']} meanS={out['mean_S']:.3f} meanlam={out['mean_lambda']:.3f} "
              f"ratio={out['mean_ratio']:.4f} disp={out['dispersion']:.4f} KS={ks:.4f} "
              f"TVraw={tv:.4f} KS_alt={ks_alt:.4f} P1 {out['p1_obs']:.4f}/{out['p1_pred']:.4f} "
              f"delta90={out['delta_outside90']:.4f}")
        return out

    print("\nper cell:")
    for c in CS:
        for n in NS:
            summary["cells"][f"c{c}_n{n}"] = analyse(
                f"c={c} n={n}", [r for r in kept if r["c"] == c and r["n"] == n])
    print("\npooled n>=24 per c:")
    for c in CS:
        summary["pooled"][f"c{c}"] = analyse(
            f"c={c} pooled", [r for r in kept if r["c"] == c and r["n"] >= 24])

    print("\nverdicts:")
    verdicts = {}
    verdicts["P1_pooled_KS_le_0.055"] = all(
        summary["pooled"][f"c{c}"]["ks"] <= 0.055 for c in CS)
    verdicts["P2_cell_KS_le_0.085"] = all(
        v["ks"] <= 0.085 for v in summary["cells"].values())
    verdicts["P3_P1_diff_le_0.025"] = all(
        abs(summary["pooled"][f"c{c}"]["p1_obs"] - summary["pooled"][f"c{c}"]["p1_pred"]) <= 0.025
        for c in CS)
    verdicts["P4_mean_ratio_0.93_1.07"] = all(
        0.93 <= summary["pooled"][f"c{c}"]["mean_ratio"] <= 1.07 for c in CS)
    verdicts["P5_dispersion_0.75_1.30"] = all(
        0.75 <= summary["pooled"][f"c{c}"]["dispersion"] <= 1.30 for c in CS)
    for k, v in verdicts.items():
        print(k, "PASS" if v else "LOSE")
    summary["verdicts"] = verdicts
    print(f"delta_outside90={summary['delta_outside90']:.4f} censored_fraction={censored:.4f}")
    with open(HERE / "summary.json", "w") as f:
        json.dump(summary, f, indent=1)


if __name__ == "__main__":
    if "--calibration-only" in sys.argv:
        calibration()
    else:
        main()
