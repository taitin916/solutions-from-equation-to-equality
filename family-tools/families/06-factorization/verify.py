#!/usr/bin/env python3
"""Witness run for the factorization family. Every number in the report
comes from here. Ground truth is construction, sieve, or brute force --
never the tool's own say-so. Deterministic: reruns are byte-identical.
"""
import csv
import json
import math
import random
import statistics

import factor_tool as ft

SEED = 20261230
rows = []
cells = {}


def record(cell, n, ok, result=None, door=None):
    r = result or {}
    doors = [d["door"] for d in r.get("doors", [])]
    rows.append({
        "cell": cell, "n": n, "ok": int(ok),
        "complete": int(bool(r.get("complete"))),
        "delta": f"{r.get('delta', 0.0):.6f}",
        "censored": int(bool(r.get("censored"))),
        "first_door": door or (doors[0] if doors else ""),
        "doors": "+".join(doors),
        "ops_trial": r.get("ops", {}).get("trial", 0),
        "ops_fermat": r.get("ops", {}).get("fermat", 0),
        "ops_pminus1": r.get("ops", {}).get("pminus1", 0),
        "ops_rho": r.get("ops", {}).get("rho", 0),
    })
    c = cells.setdefault(cell, {"cases": 0, "ok": 0, "complete": 0,
                                "censored": 0, "door_capture": {}})
    c["cases"] += 1
    c["ok"] += int(ok)
    c["complete"] += int(bool(r.get("complete")))
    c["censored"] += int(bool(r.get("censored")))
    for d in set(doors):
        c["door_capture"][d] = c["door_capture"].get(d, 0) + 1
    return ok


def next_prime(x):
    if x <= 2:
        return 2
    x |= 1
    while not ft.is_prime(x):
        x += 2
    return x


def rand_prime(rng, lo, hi):
    return next_prime(rng.randrange(lo, hi))


def rand_prime_bits(rng, bits):
    while True:
        x = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
        p = next_prime(x)
        if p.bit_length() == bits:
            return p


_PRIMES_1M = ft._sieve(10**6)


def brute_factors(n):
    out, m = {}, n
    for d in _PRIMES_1M:
        if d * d > m:
            break
        while m % d == 0:
            out[d] = out.get(d, 0) + 1
            m //= d
    if m > 1:
        out[m] = out.get(m, 0) + 1
    return [[p, e] for p, e in sorted(out.items())]


def check_factor(cell, n, expected=None, **kw):
    r = ft.factor(n, **kw)
    ok = r["complete"] and r["certificate_ok"] and r["delta"] == 0.0
    if expected is not None:
        ok = ok and r["factors"] == expected
    record(cell, n, ok, r)
    return r


# ---------------------------------------------------------- exact cells
rng = random.Random(SEED + 1)
for _ in range(200):  # random small, brute-force truth
    n = rng.randrange(2, 10**12)
    check_factor("random_small", n, brute_factors(n))

rng = random.Random(SEED + 2)
N = 10**6
sieve = bytearray(b"\x01") * N
sieve[0:2] = b"\x00\x00"
for i in range(2, int(N**0.5) + 1):
    if sieve[i]:
        sieve[i * i :: i] = b"\x00" * len(sieve[i * i :: i])
for _ in range(200):  # primality vs sieve truth
    n = rng.randrange(2, N)
    record("primality", n, ft.is_prime(n) == bool(sieve[n]),
           {"complete": True, "delta": 0.0, "censored": False,
            "doors": [{"door": "primality"}], "ops": {}})

TRAPS = [561, 1105, 1729, 2465, 2821, 6601, 8911, 10585, 15841, 29341,
         41041, 46657, 52633, 62745, 63973, 75361,          # Carmichael
         2047, 3277, 4033, 4681, 8321, 42799, 49141, 65281, 74665,
         80581, 85489, 88357, 90751]                        # strong psp base 2
for n in TRAPS:
    r = ft.factor(n)
    record("primality_traps", n,
           not ft.is_prime(n) and r["complete"] and r["certificate_ok"], r)

rng = random.Random(SEED + 3)
for _ in range(200):  # prime powers, base above trial limit
    p = rand_prime(rng, 10007, 10**9)
    k = rng.randrange(2, 7)
    check_factor("prime_powers", p**k, [[p, k]])

rng = random.Random(SEED + 4)
made = 0
while made < 200:  # smooth p-1: p-1 built from small prime powers only
    m = 1
    for p in (2, 3, 5, 7, 11, 13):
        m *= p ** rng.randrange(0, 12)
    if not (10**8 < m < 10**12) or not ft.is_prime(m + 1):
        continue
    p = m + 1
    q = rand_prime(rng, 10**8, 10**9)
    if q == p or abs(q - p) < p // 2:
        continue
    check_factor("smooth_pminus1", p * q, sorted([[p, 1], [q, 1]]))
    made += 1

rng = random.Random(SEED + 5)
for _ in range(200):  # close factors
    p = rand_prime(rng, 10**9, 10**12)
    q = next_prime(p + rng.randrange(2, 200000))
    check_factor("close_factors", p * q, [[p, 1], [q, 1]])

rng = random.Random(SEED + 6)
for _ in range(200):  # unbalanced
    p = rand_prime(rng, 10**5, 10**6)
    q = rand_prime(rng, 10**11, 10**12)
    check_factor("unbalanced", p * q, [[p, 1], [q, 1]])

rng = random.Random(SEED + 7)
small = [p for p in range(2, 1000) if sieve[p]]
for _ in range(200):  # many small factors
    fac = {}
    n = 1
    for _ in range(rng.randrange(8, 16)):
        p = rng.choice(small)
        fac[p] = fac.get(p, 0) + 1
        n *= p
    check_factor("many_small_factors", n,
                 [[p, e] for p, e in sorted(fac.items())])

rng = random.Random(SEED + 8)
# sieve truth below 10^6, independent of the tool: smallest-prime-factor
# table built by marking multiples (descending, so the smallest wins),
# then divisor count / totient / mobius read off that table.
from array import array
_spf = array("I", [0]) * N
for p in range(N - 1, 1, -1):
    if sieve[p]:
        _spf[p::p] = array("I", [p]) * len(_spf[p::p])


def _sieve_factors(n):
    out = {}
    while n > 1:
        p = _spf[n]
        out[p] = out.get(p, 0) + 1
        n //= p
    return out


for _ in range(200):  # downstream divisor functions vs sieve truth
    n = rng.randrange(2, 10**6)
    r = ft.factor(n)
    sf = _sieve_factors(n)
    dc = 1
    phi = n
    for p, e in sf.items():
        dc *= e + 1
        phi = phi // p * (p - 1)
    mu = 0 if any(e > 1 for e in sf.values()) else (-1 if len(sf) % 2 else 1)
    ok = (ft.divisor_count(r) == dc and ft.totient(r) == phi
          and ft.mobius(r) == mu)
    record("downstream", n, ok, r)

rng = random.Random(SEED + 9)
edge_cases = [0, 1, -1, 2, -2]
for _ in range(195):
    kind = rng.randrange(5)
    if kind == 0:
        edge_cases.append(-rand_prime(rng, 3, 10**9))
    elif kind == 1:
        edge_cases.append(2 ** rng.randrange(1, 80))
    elif kind == 2:
        edge_cases.append(-(2 ** rng.randrange(1, 80)))
    elif kind == 3:
        edge_cases.append(rng.randrange(2, 10**6) * 2)
    else:
        edge_cases.append(-rng.randrange(2, 10**12))
for n in edge_cases:
    r = ft.factor(n)
    if n == 0:
        ok = (not r["complete"]) and "no prime factorization" in r["status"]
        record("edge_sign", n, ok,
               {"complete": True, "delta": 0.0, "censored": False,
                "doors": [], "ops": {}})
    elif abs(n) == 1:
        record("edge_sign", n, r["complete"] and r["factors"] == [], r)
    else:
        record("edge_sign", n,
               r["complete"] and r["certificate_ok"]
               and r["sign"] == (-1 if n < 0 else 1), r)

for n in (2**89 - 1, 2**107 - 1, 2**127 - 1):  # large primes, BPSW door
    r = ft.factor(n)
    record("large_primes_bpsw", n,
           r["complete"] and r["factors"] == [[n, 1]]
           and r["prime_test"] == "baillie-psw", r)

# ------------------------------------------------------------- scaling
scaling = {}
rng = random.Random(SEED + 10)
for bits, count in ((32, 30), (48, 30), (64, 30), (80, 10)):
    rho_ops, doors_seen = [], {}
    for _ in range(count):
        p = rand_prime_bits(rng, bits // 2)
        q = rand_prime_bits(rng, bits // 2)
        while q == p:
            q = rand_prime_bits(rng, bits // 2)
        r = check_factor(f"balanced_{bits}bit", p * q,
                         sorted([[p, 1], [q, 1]]))
        split_doors = [d["door"] for d in r["doors"]
                       if d["door"] in ("fermat", "pminus1", "rho")]
        for d in split_doors:
            doors_seen[d] = doors_seen.get(d, 0) + 1
        if "rho" in split_doors:
            rho_ops.append((math.log2(min(p, q)), math.log2(r["ops"]["rho"])))
    scaling[str(bits)] = {
        "cases": count, "split_doors": doors_seen,
        "rho_cases": len(rho_ops),
        "median_rho_ops": (statistics.median(2 ** y for _, y in rho_ops)
                           if rho_ops else None),
        "points": rho_ops,
    }

points = [pt for s in scaling.values() for pt in s["points"]]
mx = statistics.mean(x for x, _ in points)
my = statistics.mean(y for _, y in points)
slope = (sum((x - mx) * (y - my) for x, y in points)
         / sum((x - mx) ** 2 for x, _ in points))

# ------------------------------------------------------------ censoring
rng = random.Random(SEED + 11)
censor_deltas = []
for _ in range(10):
    p = rand_prime_bits(rng, 64)
    q = rand_prime_bits(rng, 64)
    r = ft.factor(p * q, rho_budget=200000)
    censor_deltas.append(r["delta"])
    record("censoring_128bit", p * q,
           (not r["complete"]) and r["censored"] and r["delta"] > 0
           and r["remaining"] == p * q, r)

# -------------------------------------------------------------- controls
base = ft.factor(999999937 * 999999929)
corrupted = [[p + 1, e] for p, e in base["factors"]]
control_certificate = not ft.verify_certificate(base["n"], corrupted)
control_pseudoprime = not ft.is_prime(2047)

# -------------------------------------------------------------- summary
exact_cells = [c for c in cells if c != "censoring_128bit"]
p1 = all(cells[c]["ok"] == cells[c]["cases"] for c in exact_cells)
fermat_rate = (cells["close_factors"]["door_capture"].get("fermat", 0)
               / cells["close_factors"]["cases"])
pminus1_rate = (cells["smooth_pminus1"]["door_capture"].get("pminus1", 0)
                / cells["smooth_pminus1"]["cases"])
summary = {
    "cells": cells,
    "total_cases": sum(c["cases"] for c in cells.values()),
    "exact_cases": sum(cells[c]["cases"] for c in exact_cells),
    "exact_ok": sum(cells[c]["ok"] for c in exact_cells),
    "delta_exact": 0.0 if p1 else None,
    "censored_fraction_exact": 0.0,
    "fermat_capture_rate": fermat_rate,
    "pminus1_capture_rate": pminus1_rate,
    "scaling": {b: {k: v for k, v in s.items() if k != "points"}
                for b, s in scaling.items()},
    "rho_slope": slope,
    "rho_points": len(points),
    "censoring": {"cases": 10, "completed": 0,
                  "deltas": censor_deltas},
    "controls": {"corrupted_certificate_rejected": control_certificate,
                 "strong_pseudoprime_rejected": control_pseudoprime},
    "predictions": {
        "P1_exact_zero_mismatch": p1,
        "P2_door_capture_at_least_90pct": fermat_rate >= 0.9 and pminus1_rate >= 0.9,
        "P3_rho_slope_in_band": 0.35 <= slope <= 0.65,
        "P4_censoring_honest": cells["censoring_128bit"]["ok"] == 10,
        "P5_traps_composite": cells["primality_traps"]["ok"] == len(TRAPS),
    },
}
with open("results.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
with open("summary.json", "w") as f:
    json.dump(summary, f, indent=2, sort_keys=True)
print(json.dumps(summary, indent=2, sort_keys=True))
assert all(summary["predictions"].values()), "a declared prediction lost"
assert control_certificate and control_pseudoprime
print("ALL DECLARED PREDICTIONS HELD")
