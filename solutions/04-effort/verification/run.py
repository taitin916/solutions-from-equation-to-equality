# Circle 3: effort (distinct subset sums <= target) transition formula.
# Python 3.12, standard library only.
# Generator as before: weights uniform 1..W, planted key each element
# with probability 1/2, target = key sum. W = c * 2^n / sqrt(n).
# Effort computed exactly by bitset subset-sum (masked to target).
# Prediction from weights and target only, before counting:
#   mu = sum(x)/2, sigma^2 = sum(x^2)/4,
#   gamma2 = -2 sum(x^4) / (sum(x^2))^2   (Edgeworth, circle 1)
#   lambda(s) = 2^n/(sigma sqrt(2pi)) exp(-z^2/2)
#               * (1 + gamma2/24 (z^4 - 6z^2 + 3)), z=(s-mu)/sigma
#   effort_pred = sum_{s=0..T} (1 - exp(-lambda(s)))
# evaluated as sigma * integral_{-8}^{z_T} (1-exp(-lambda(z))) dz
# (Simpson, 2000 intervals). Occupancy/Poisson heuristic per sum.
import random, math, json, csv, statistics, sys
from pathlib import Path
HERE = Path(__file__).parent
CELLS = [(n, c) for n in (20, 24, 28)
         for c in (0.001, 0.01, 0.1, 0.3, 1, 10)
         if not (n == 28 and c == 10)] + [(28, 3)]
REPS = 20
SEED_BASE = 32000000

def effort_exact(w, T):
    bits = 1
    mask = (1 << (T + 1)) - 1
    for wi in w:
        bits = (bits | (bits << wi)) & mask
    return bits.bit_count()

def effort_pred(w, T):
    n = len(w); mu = sum(w) / 2
    s2 = sum(x * x for x in w); sig = math.sqrt(s2 / 4)
    g2 = -2 * sum(x ** 4 for x in w) / (s2 * s2)
    A = (2 ** n) / (sig * math.sqrt(2 * math.pi))
    zT = (T - mu) / sig; lo = -8.0; N = 2000
    h = (zT - lo) / N; tot = 0.0
    for i in range(N + 1):
        z = lo + i * h
        lam = A * math.exp(-z * z / 2) * (1 + g2 / 24 * (z**4 - 6*z*z + 3))
        lam = max(lam, 0.0)
        f = 1 - math.exp(-lam) if lam < 50 else 1.0
        tot += f * ((4 if i % 2 else 2) if 0 < i < N else 1)
    return sig * tot * h / 3

def make_case(n, c, seed):
    W = int(c * 2**n / math.sqrt(n) + 0.5)
    rng = random.Random(seed)
    w = [rng.randint(1, W) for _ in range(n)]
    key = [rng.random() < 0.5 for _ in range(n)]
    if not any(key): key[0] = True
    T = sum(x for x, k in zip(w, key) if k)
    return W, w, T

def calibration():
    # Separate seeds (31000000...), 6 reps/cell; not in main results.
    # 1) bitset vs brute force, n<=14.
    rng = random.Random(7)
    for _ in range(100):
        n = rng.randint(1, 14); w = [rng.randint(1, 60) for _ in range(n)]
        T = rng.randint(0, sum(w))
        brute = len({s for m in range(1 << n)
                     if (s := sum(w[i] for i in range(n) if m >> i & 1)) <= T})
        assert effort_exact(w, T) == brute
    print("calibration: bitset matches brute force 100/100")
    cells = [(n, c) for n in (20, 24, 28) for c in (0.01, 0.1, 1, 10)
             if not (n == 28 and c == 10)] + [(28, 3), (20, 0.001), (24, 0.001),
             (28, 0.001), (20, 0.3), (24, 0.3), (28, 0.3)]
    for n, c in cells:
        ratios, sat = [], []
        for rep in range(6):
            W, w, T = make_case(n, c, 31000000 + n*10000 + int(c*100)*10 + rep)
            e = effort_exact(w, T); ratios.append(e / effort_pred(w, T))
            sat.append(e / (T + 1))
        print(f"calib n={n} c={c} median_ratio={statistics.median(ratios):.4f} "
              f"median_saturation={statistics.median(sat):.3f}", flush=True)

def main():
    if "--calibration" in sys.argv:
        calibration(); return
    rows = []
    for ci, (n, c) in enumerate(CELLS):
        for rep in range(REPS):
            seed = SEED_BASE + ci * 1000 + rep
            W, w, T = make_case(n, c, seed)
            p = effort_pred(w, T); e = effort_exact(w, T)
            rows.append(dict(n=n, c=c, W=W, seed=seed, target=T, effort=e,
                             effort_pred=p, ratio=e / p,
                             saturation=e / (T + 1),
                             sparse_ratio=e / 2**(n - 1)))
            print(n, c, rep, e, round(p, 1), round(e/p, 4), flush=True)
    with open(HERE / "results.json", "w") as f: json.dump(rows, f, indent=1)
    with open(HERE / "results.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader(); wr.writerows(rows)
    for n, c in CELLS:
        sub = [r for r in rows if r["n"] == n and r["c"] == c]
        print(f"cell n={n} c={c} median_ratio={statistics.median(r['ratio'] for r in sub):.4f} "
              f"median_saturation={statistics.median(r['saturation'] for r in sub):.3f} "
              f"median_sparse={statistics.median(r['sparse_ratio'] for r in sub):.3f}")
    print("pooled median_ratio", round(statistics.median(r["ratio"] for r in rows), 4))
    print("delta |ratio-1|>0.05:", round(sum(abs(r["ratio"]-1) > 0.05 for r in rows)/len(rows), 4),
          "censored_fraction: 0.0000")

if __name__ == "__main__":
    main()
