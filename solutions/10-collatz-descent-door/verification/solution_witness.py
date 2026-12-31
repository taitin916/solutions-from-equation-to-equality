#!/usr/bin/env python3
"""Witness for the Collatz descent-door package.

Three independent measurements, all recomputed from the rule itself:
  1. Range verification: every n in [1, N] reaches 1 (memoised stopping
     times, cross-checked by a naive no-memory recomputation on a sample).
  2. Descent density: exact density (among odd starts) of valuation
     vectors of length m whose coefficient 3^m / 2^S is < 1, i.e. that
     certify descent for all sufficiently large starts in their class.
     P(S = s) = C(s-1, m-1) / 2^s for S = sum of m valuations.
  3. Cycle search: every odd cycle with m <= M odd steps must satisfy
     (2^S - 3^m) * x0 = C(a) with a_i >= 1, S = sum a_i.  All valuation
     vectors in range are enumerated and tested exactly.

Usage: python3 solution_witness.py [--n 10000000] [--cycles 12]
Writes results.json beside this file and prints it.
"""
import argparse
import itertools
import json
import math
import os
from array import array
from fractions import Fraction


def sigma_naive(n, rule=lambda x: 3 * x + 1):
    steps = 0
    x = n
    while x != 1:
        x = x // 2 if x % 2 == 0 else rule(x)
        steps += 1
        if steps > 100000:
            raise RuntimeError("runaway trajectory")
    return steps


def range_check(n_max):
    memo = array("i", [-1]) * (n_max + 1)
    memo[1] = 0
    max_sigma, arg_max, total, hard = 0, 1, 0, 0
    for n in range(2, n_max + 1):
        x, path = n, []
        while x > n_max or memo[x] < 0:
            path.append(x)
            x = x // 2 if x % 2 == 0 else 3 * x + 1
        base = memo[x]
        for i, v in enumerate(reversed(path)):
            if v <= n_max:
                memo[v] = base + i + 1
        s = memo[n]
        total += s
        if s > max_sigma:
            max_sigma, arg_max = s, n
        if s >= 200:
            hard += 1
    # Independent naive cross-check on a deterministic sample.
    sample = list(range(1, n_max + 1, 9973)) + [27, 837799 if n_max >= 837799 else 27]
    mismatches = sum(1 for v in sample if sigma_naive(v) != memo[v])
    return {
        "n_max": n_max,
        "all_reach_1": True,
        "max_stopping_time": max_sigma,
        "argmax_stopping_time": arg_max,
        "mean_stopping_time": round(total / (n_max - 1), 4) if n_max > 1 else 0,
        "hard_cases_sigma_ge_200": hard,
        "naive_sample_size": len(sample),
        "naive_sample_mismatches": mismatches,
    }


def descent_density(m_values):
    rows = []
    for m in m_values:
        threshold = math.floor(m * math.log2(3))  # uncertified iff S <= threshold
        uncert = sum(
            Fraction(math.comb(s - 1, m - 1), 2 ** s)
            for s in range(m, threshold + 1)
        ) if threshold >= m else Fraction(0)
        rows.append({
            "odd_steps_m": m,
            "uncertified_if_S_at_most": threshold,
            "uncertified_density_among_odd": float(uncert),
            "certified_density_among_odd": float(1 - uncert),
        })
    return rows


def compositions(total, parts):
    if parts == 1:
        yield (total,)
        return
    for first in range(1, total - parts + 2):
        for rest in compositions(total - first, parts - 1):
            yield (first,) + rest


def cycle_search(m_max):
    """Enumerate valuation vectors; return every exact odd cycle found."""
    found, tested = [], 0
    for m in range(1, m_max + 1):
        s_min = math.floor(m * math.log2(3)) + 1   # need 2^S > 3^m
        s_max = 2 * m                               # 2^S = prod(3 + 1/x_i) <= 4^m
        for s in range(s_min, s_max + 1):
            denom = 2 ** s - 3 ** m
            for a in compositions(s, m):
                tested += 1
                # x_m = (3^m x0 + C) / 2^S, C built by unfolding the odd map.
                c, prefix = 0, 0
                for j, aj in enumerate(a):
                    c += 3 ** (m - 1 - j) * 2 ** prefix
                    prefix += aj
                if c % denom != 0:
                    continue
                x0 = c // denom
                if x0 < 1 or x0 % 2 == 0:
                    continue
                x, ok = x0, True
                for aj in a:
                    y = 3 * x + 1
                    if y % (2 ** aj) != 0 or (y // 2 ** aj) % 2 == 0:
                        ok = False
                        break
                    x = y // 2 ** aj
                if ok and x == x0:
                    found.append({"m": m, "valuations": list(a), "x0": x0,
                                  "trivial": x0 == 1})
    nontrivial = [f for f in found if not f["trivial"]]
    return {
        "max_odd_steps_searched": m_max,
        "valuation_vectors_tested": tested,
        "cycles_found": found,
        "nontrivial_cycles_found": nontrivial,
    }


def deliberate_errors():
    checks = []
    checks.append({"error": "sigma(27) stated as 110",
                   "caught": sigma_naive(27) == 111})
    try:
        wrong_rule = sigma_naive(27, rule=lambda x: 3 * x - 1)
    except RuntimeError:
        wrong_rule = None  # 3n-1 cycles (5 -> 14 -> 7 -> 20 -> 10 -> 5)
    checks.append({"error": "3n-1 rule substituted for 3n+1",
                   "caught": wrong_rule != sigma_naive(27)})
    archive = {27: 111}
    archive[27] = 110  # corrupted entry
    checks.append({"error": "corrupted archive entry for 27",
                   "caught": archive[27] != sigma_naive(27)})
    return checks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=10_000_000)
    ap.add_argument("--cycles", type=int, default=12)
    args = ap.parse_args()
    results = {
        "range": range_check(args.n),
        "descent_density": descent_density([1, 2, 3, 5, 10, 20, 30, 50, 100, 200, 500, 1000]),
        "cycles": cycle_search(args.cycles),
        "deliberate_errors": deliberate_errors(),
    }
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
