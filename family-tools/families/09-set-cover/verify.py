#!/usr/bin/env python3
"""Verification for the Set Cover family tool.

Every exact cell is checked against brute-force enumeration over all
subfamilies (the denominator pi declared in DECLARATION-EN.md).
Writes results.json / results.csv (verdicts and counts only, so a
rerun reproduces them byte for byte) and timings.json (wall times,
not part of the byte-identical claim). Exit code 0 iff every cell
passes with delta = 0 and censored_fraction = 0.
"""
import csv
import json
import math
import random
import statistics
import time

from set_cover import SetCover, hitting_set

INF = float("inf")
RESULTS = {}
TIMINGS = {}


def record(cell, cases, mismatches, extra=None):
    RESULTS[cell] = {"cases": cases, "mismatches": mismatches,
                     "delta": (mismatches / cases if cases else None),
                     **(extra or {})}
    print(f"{cell}: {cases - mismatches}/{cases} match"
          + (f"  {extra}" if extra else ""))


# ---------- brute force (independent of the tool) ----------
def brute(universe, sets, costs, multicover=False):
    """All subfamily facts in one enumeration (subset DP over the
    subfamily index: union/cost/cardinality of a subfamily from the
    same subfamily minus its lowest set)."""
    n, m = len(universe), len(sets)
    pos = {e: i for i, e in enumerate(universe)}
    masks = []
    for s in sets:
        mask = 0
        for e in s:
            mask |= 1 << pos[e]
        masks.append(mask)
    full = (1 << n) - 1
    size = 1 << m
    union = [0] * size
    cost = [0] * size
    card = [0] * size
    disjoint = [True] * size
    once = [0] * size    # elements covered at least once (multicover)
    twice = [0] * size   # at least twice
    thrice = [0] * size  # at least three times
    out = {"min_cost": INF, "min_card": INF, "count_covers": 0,
           "count_min": 0, "exact_cost": INF,
           "max_cov_by_k": {}, "max_cov_by_budget": {},
           "partial": {}, "multicover": {}}
    ts = (n // 2, max(1, n - 2))
    for sub in range(size):
        if sub:
            lsb = sub & -sub
            j = lsb.bit_length() - 1
            prev = sub ^ lsb
            union[sub] = union[prev] | masks[j]
            cost[sub] = cost[prev] + costs[j]
            card[sub] = card[prev] + 1
            disjoint[sub] = disjoint[prev] and not (union[prev] & masks[j])
            if multicover:
                thrice[sub] = thrice[prev] | (twice[prev] & masks[j])
                twice[sub] = twice[prev] | (once[prev] & masks[j])
                once[sub] = once[prev] | masks[j]
        u, c, cd = union[sub], cost[sub], card[sub]
        covered = bin(u).count("1")
        if u == full:
            out["count_covers"] += 1
            if c < out["min_cost"]:
                out["min_cost"], out["count_min"] = c, 1
            elif c == out["min_cost"]:
                out["count_min"] += 1
            if cd < out["min_card"]:
                out["min_card"] = cd
            if disjoint[sub] and c < out["exact_cost"]:
                out["exact_cost"] = c
        for k in (1, 2, 3):
            if cd <= k and covered > out["max_cov_by_k"].get(k, -1):
                out["max_cov_by_k"][k] = covered
        for b in (5, 10, 20):
            if c <= b and covered > out["max_cov_by_budget"].get(b, -1):
                out["max_cov_by_budget"][b] = covered
        for t in ts:
            if covered >= t and c < out["partial"].get(t, INF):
                out["partial"][t] = c
    if multicover:
        for sub in range(size):
            if twice[sub] == full and cost[sub] < out["multicover"].get(2, INF):
                out["multicover"][2] = cost[sub]
            if thrice[sub] == full and cost[sub] < out["multicover"].get(3, INF):
                out["multicover"][3] = cost[sub]
    return out


def valid_cover(sc, cover):
    u = 0
    for j in cover:
        u |= sc.masks[j]
    return u == sc.full


# ---------- generators ----------
def rand_instance(rng, n=None, m=None, weighted=True, p=0.35):
    n = n or rng.randint(6, 12)
    m = m or rng.randint(8, 15)
    sets = []
    for _ in range(m):
        s = [i for i in range(n) if rng.random() < p]
        sets.append(s)
    # usually feasible: plant coverage, sometimes leave a hole
    if rng.random() < 0.9:
        for i in range(n):
            if not any(i in s for s in sets):
                sets[rng.randrange(m)].append(i)
    costs = [rng.randint(1, 9) for _ in range(m)] if weighted else [1] * m
    return list(range(n)), sets, costs


def interval_instance(rng, n=None, m=None):
    n = n or rng.randint(8, 12)
    m = m or rng.randint(8, 12)
    sets = []
    for _ in range(m):
        a = rng.randrange(n)
        b = rng.randrange(a, n)
        sets.append(list(range(a, b + 1)))
    for i in range(n):
        if not any(i in s for s in sets):
            sets.append([i])
    costs = [rng.randint(1, 9) for _ in sets]
    return list(range(n)), sets, costs


def laminar_instance(rng, n=None):
    n = n or rng.randint(8, 12)
    sets = []

    def split(lo, hi):
        sets.append(list(range(lo, hi)))
        if hi - lo > 1 and len(sets) < 13 and rng.random() < 0.85:
            mid = rng.randint(lo + 1, hi - 1)
            split(lo, mid)
            split(mid, hi)

    split(0, n)
    # shuffle element labels so the family is laminar but not interval
    perm = list(range(n))
    rng.shuffle(perm)
    sets = [[perm[i] for i in s] for s in sets]
    costs = [rng.randint(1, 9) for _ in sets]
    return list(range(n)), sets, costs


# ---------- cells ----------
def cell_min_cost(cell_no, weighted, reps=220, seed_base=81000000):
    bad = 0
    for rep in range(reps):
        rng = random.Random(seed_base + cell_no * 100000 + rep)
        U, S, C = rand_instance(rng, weighted=weighted)
        sc = SetCover(U, S, C)
        b = brute(U, S, C)
        res = sc.min_cost()
        if b["min_cost"] == INF:
            ok = not res["feasible"]
        else:
            ok = (res["feasible"] and res["cost"] == b["min_cost"]
                  and valid_cover(sc, res["cover"])
                  and sum(C[j] for j in res["cover"]) == res["cost"])
        bad += not ok
    record(f"cell{cell_no:02d}-{'weighted' if weighted else 'unweighted'}-min",
           reps, bad)


def cell_decision(reps=220):
    bad = 0
    for rep in range(reps):
        rng = random.Random(81000000 + 3 * 100000 + rep)
        U, S, C = rand_instance(rng)
        sc = SetCover(U, S, C)
        b = brute(U, S, C)
        for k in (1, 2, 3, 4):
            res = sc.decision(k=k)
            expect = b["min_card"] <= k
            ok = res["feasible"] == expect and (
                not expect or (valid_cover(sc, res["cover"])
                               and len(res["cover"]) <= k))
            bad += not ok
        for budget in (5, 10, 20):
            res = sc.decision(budget=budget)
            expect = b["min_cost"] <= budget
            ok = res["feasible"] == expect and (
                not expect or (valid_cover(sc, res["cover"])
                               and sum(C[j] for j in res["cover"]) <= budget))
            bad += not ok
        res = sc.decision(k=3, budget=12)
        expect = False
        for sub in range(1 << len(S)):
            chosen = [j for j in range(len(S)) if sub >> j & 1]
            if len(chosen) <= 3 and sum(C[j] for j in chosen) <= 12:
                u = set()
                for j in chosen:
                    u |= set(S[j])
                if u == set(U):
                    expect = True
                    break
        ok = res["feasible"] == expect and (
            not expect or (valid_cover(sc, res["cover"])
                           and len(res["cover"]) <= 3
                           and sum(C[j] for j in res["cover"]) <= 12))
        bad += not ok
    record("cell03-decision", reps * 8, bad)


def cell_exact(reps=220):
    bad = 0
    for rep in range(reps):
        rng = random.Random(81000000 + 4 * 100000 + rep)
        U, S, C = rand_instance(rng, p=0.3)
        sc = SetCover(U, S, C)
        b = brute(U, S, C)
        res = sc.exact_cover()
        if b["exact_cost"] == INF:
            ok = not res["feasible"]
        else:
            seen = [e for j in res["cover"] for e in S[j]]
            ok = (res["feasible"] and res["cost"] == b["exact_cost"]
                  and sorted(seen) == sorted(U))
        bad += not ok
    record("cell04-exact-cover", reps, bad)


def cell_hitting(reps=220):
    bad = 0
    for rep in range(reps):
        rng = random.Random(81000000 + 5 * 100000 + rep)
        n = rng.randint(5, 10)
        m = rng.randint(5, 12)
        sets_to_hit = [[i for i in range(n) if rng.random() < 0.4]
                       for _ in range(m)]
        ecosts = {i: rng.randint(1, 9) for i in range(n)}
        res = hitting_set(sets_to_hit, ecosts)
        # brute over element subsets
        best = INF
        for sub in range(1 << n):
            chosen = {i for i in range(n) if sub >> i & 1}
            if all(chosen & set(s) for s in sets_to_hit):
                best = min(best, sum(ecosts[i] for i in chosen))
        if best == INF:
            ok = not res["feasible"]
        else:
            ok = (res["feasible"] and res["cost"] == best
                  and all(set(res["elements"]) & set(s) for s in sets_to_hit))
        bad += not ok
    record("cell05-hitting-set", reps, bad)


def cell_max_coverage(reps=220):
    bad = 0
    for rep in range(reps):
        rng = random.Random(81000000 + 6 * 100000 + rep)
        U, S, C = rand_instance(rng)
        sc = SetCover(U, S, C)
        b = brute(U, S, C)
        for k in (1, 2, 3):
            res = sc.max_coverage(k=k)
            u = 0
            for j in res["cover"]:
                u |= sc.masks[j]
            ok = (res["covered"] == b["max_cov_by_k"][k]
                  and bin(u).count("1") == res["covered"]
                  and len(res["cover"]) <= k)
            bad += not ok
        for budget in (5, 10, 20):
            res = sc.max_coverage(budget=budget)
            ok = (res["covered"] == b["max_cov_by_budget"][budget]
                  and sum(C[j] for j in res["cover"]) <= budget)
            bad += not ok
    record("cell06-max-coverage", reps * 6, bad)


def cell_partial(reps=220):
    bad = 0
    for rep in range(reps):
        rng = random.Random(81000000 + 7 * 100000 + rep)
        U, S, C = rand_instance(rng)
        sc = SetCover(U, S, C)
        b = brute(U, S, C)
        for t in (len(U) // 2, max(1, len(U) - 2)):
            res = sc.partial(t)
            expect = b["partial"].get(t, INF)
            if expect == INF:
                ok = not res["feasible"]
            else:
                ok = (res["feasible"] and res["cost"] == expect
                      and res["covered"] >= t)
            bad += not ok
    record("cell07-partial-cover", reps * 2, bad)


def cell_multicover(reps=220):
    bad = 0
    for rep in range(reps):
        rng = random.Random(81000000 + 8 * 100000 + rep)
        U, S, C = rand_instance(rng, p=0.45)
        sc = SetCover(U, S, C)
        b = brute(U, S, C, multicover=True)
        for r in (2, 3):
            res = sc.multicover(r)
            expect = b["multicover"].get(r, INF)
            if expect == INF:
                ok = not res["feasible"]
            else:
                counts = [0] * len(U)
                for j in res["cover"]:
                    for e in S[j]:
                        counts[e] += 1
                ok = (res["feasible"] and res["cost"] == expect
                      and all(x >= r for x in counts))
            bad += not ok
    record("cell08-multicover", reps * 2, bad)


def cell_counting(reps=220, seed_base=81000000):
    bad = 0
    for rep in range(reps):
        rng = random.Random(seed_base + 9 * 100000 + rep)
        U, S, C = rand_instance(rng, m=rng.randint(6, 14))
        sc = SetCover(U, S, C)
        b = brute(U, S, C)
        ok = sc.count_covers() == b["count_covers"]
        cm = sc.count_min_covers()
        if b["min_cost"] == INF:
            ok = ok and cm["count"] == 0
        else:
            ok = ok and cm["count"] == b["count_min"] \
                and cm["cost"] == b["min_cost"]
        bad += not ok
    record("cell09-counting", reps, bad)


def cell_greedy_certificate(reps=220):
    bad = 0
    worst_ratio = 0.0
    for rep in range(reps):
        rng = random.Random(81000000 + 10 * 100000 + rep)
        U, S, C = rand_instance(rng)
        sc = SetCover(U, S, C)
        b = brute(U, S, C)
        g = sc.greedy()
        if b["min_cost"] == INF:
            bad += g["feasible"]
            continue
        h_n = sum(1.0 / t for t in range(1, len(U) + 1))
        ok = (valid_cover(sc, g["cover"])
              and g["lower_bound"] <= b["min_cost"] + 1e-9
              and b["min_cost"] <= g["cost"]
              and g["cost"] <= h_n * b["min_cost"] + 1e-9)
        worst_ratio = max(worst_ratio, g["cost"] / b["min_cost"])
        bad += not ok
        # maximum-coverage greedy against its theorem
        for k in (1, 2, 3):
            mg = sc.max_coverage_greedy(k)
            opt = b["max_cov_by_k"][k]
            ok = mg["covered"] >= (1 - 1 / math.e) * opt - 1e-9
            bad += not ok
    record("cell10-greedy-certificate", reps * 4, bad,
           {"worst_greedy_ratio": round(worst_ratio, 4)})


def cell_island(cell_no, name, gen, route, reps=220):
    bad = 0
    routes = {}
    for rep in range(reps):
        rng = random.Random(81000000 + cell_no * 100000 + rep)
        U, S, C = gen(rng)
        sc = SetCover(U, S, C)
        b = brute(U, S, C)
        res = sc.min_cost()
        routes[res["route"]] = routes.get(res["route"], 0) + 1
        # the named island DP itself must match brute force; the
        # routed answer may use the other island when the instance
        # is both interval and laminar, but never search
        direct = sc._interval_dp() if route == "interval-dp" \
            else sc._laminar_dp()
        ok = (res["route"] in ("interval-dp", "laminar-dp")
              and res["feasible"]
              and res["cost"] == b["min_cost"]
              and valid_cover(sc, res["cover"])
              and direct is not None and direct[0] == b["min_cost"]
              and valid_cover(sc, direct[1]))
        bad += not ok
    record(f"cell{cell_no:02d}-{name}", reps, bad, {"routes": routes})


def cell_bounded(cell_no, name, gen, reps=220):
    bad = 0
    for rep in range(reps):
        rng = random.Random(81000000 + cell_no * 100000 + rep)
        U, S, C = gen(rng)
        sc = SetCover(U, S, C)
        b = brute(U, S, C)
        res = sc.min_cost()
        if b["min_cost"] == INF:
            ok = not res["feasible"]
        else:
            ok = res["cost"] == b["min_cost"] and valid_cover(sc, res["cover"])
        bad += not ok
    record(f"cell{cell_no:02d}-{name}", reps, bad)


def gen_size_le2(rng):
    n = rng.randint(6, 12)
    m = rng.randint(8, 12)
    sets = [sorted(rng.sample(range(n), rng.randint(1, 2))) for _ in range(m)]
    for i in range(n):
        if not any(i in s for s in sets):
            sets.append([i])
    return list(range(n)), sets, [rng.randint(1, 9) for _ in sets]


def gen_freq_le2(rng):
    # each element in at most 2 sets: vertex cover in disguise
    n = rng.randint(6, 12)
    m = rng.randint(6, 12)
    sets = [[] for _ in range(m)]
    for i in range(n):
        for j in rng.sample(range(m), rng.randint(1, 2)):
            sets[j].append(i)
    return list(range(n)), sets, [rng.randint(1, 9) for _ in sets]


def gen_freq1(rng):
    n = rng.randint(6, 12)
    m = rng.randint(3, 8)
    sets = [[] for _ in range(m)]
    for i in range(n):
        sets[rng.randrange(m)].append(i)
    return list(range(n)), sets, [rng.randint(1, 9) for _ in sets]


def cell_subset_dp(reps=220):
    bad = 0
    for rep in range(reps):
        rng = random.Random(81000000 + 15 * 100000 + rep)
        U, S, C = rand_instance(rng, n=rng.randint(10, 13))
        sc = SetCover(U, S, C)
        b = brute(U, S, C)
        got = sc._subset_dp()
        if b["min_cost"] == INF:
            ok = got is None
        else:
            ok = got[0] == b["min_cost"] and valid_cover(sc, got[1])
        # and the branch-and-bound engine agrees with subset DP
        if b["min_cost"] != INF:
            bb = sc._branch_and_bound()
            ok = ok and bb[0] == b["min_cost"]
        bad += not ok
    record("cell15-subset-dp-and-engine-agree", reps, bad)


def cell_reductions(reps=220):
    bad = 0
    for rep in range(reps):
        rng = random.Random(81000000 + 16 * 100000 + rep)
        U, S, C = rand_instance(rng, m=rng.randint(8, 12))
        # inject duplicates, dominated, empty, zero-cost sets
        S = S + [list(S[0]), [], [U[0]], list(U)]
        C = C + [C[0] + 3, 5, 0, 10 ** 6]
        sc = SetCover(U, S, C)
        b = brute(U, S, C)
        res = sc.min_cost()
        if b["min_cost"] == INF:
            ok = not res["feasible"]
        else:
            ok = res["cost"] == b["min_cost"] and valid_cover(sc, res["cover"])
        info = sc.classify()
        ok = ok and info["empty_sets"] >= 1 and info["zero_cost_sets"] >= 1 \
            and info["duplicates"] >= 1
        bad += not ok
    # uncoverable element must be named, never covered
    sc = SetCover([0, 1, 2], [[0], [1]], [1, 1])
    res = sc.min_cost()
    ok = not res["feasible"] and res["uncoverable"] == [2]
    record("cell16-reductions", reps + 1, bad + (not ok))


def cell_parameterized(reps=220):
    bad = 0
    for rep in range(reps):
        rng = random.Random(81000000 + 17 * 100000 + rep)
        U, S, C = rand_instance(rng, weighted=False)
        sc = SetCover(U, S, C)
        b = brute(U, S, C)
        for k in range(0, 6):
            res = sc.decision(k=k)
            ok = res["feasible"] == (b["min_card"] <= k)
            bad += not ok
    record("cell17-parameterized-decision", reps * 6, bad)


def cell_control():
    U = list(range(6))
    S = [[0, 1, 2], [3, 4, 5], [0, 3], [1, 4], [2, 5]]
    C = [4, 4, 3, 3, 3]
    base = SetCover(U, S, C).min_cost()["cost"]
    # corrupt the data itself: empty one planted set
    S2 = [list(s) for s in S]
    S2[0] = []
    corrupted = SetCover(U, S2, C).min_cost()["cost"]
    # raise one cost in the data itself
    C3 = list(C)
    C3[0] = 100
    raised = SetCover(U, S, C3).min_cost()["cost"]
    brute_base = brute(U, S, C)["min_cost"]
    brute_corr = brute(U, S2, C)["min_cost"]
    brute_raised = brute(U, S, C3)["min_cost"]
    ok = (base == brute_base and corrupted == brute_corr
          and raised == brute_raised
          and corrupted != base and raised != base)
    record("control-corruption", 3, 0 if ok else 1,
           {"base": base, "emptied_set": corrupted, "raised_cost": raised})


def cell_scale():
    # interval island at scale
    rng = random.Random(81000000 + 18 * 100000)
    n, m = 2000, 2000
    sets = []
    for i in range(m):
        length = rng.randint(20, 200)
        sets.append(list(range(i, min(n, i + length))))
    costs = [rng.randint(1, 50) for _ in sets]
    sc = SetCover(list(range(n)), sets, costs)
    t0 = time.perf_counter()
    res = sc.min_cost()
    dt = time.perf_counter() - t0
    TIMINGS["interval_n2000_s"] = round(dt, 3)
    ok_interval = res["route"] == "interval-dp" and valid_cover(sc, res["cover"]) \
        and dt < 2.0

    # laminar island at scale (labels shuffled: laminar, not interval)
    rng = random.Random(81000000 + 18 * 100000 + 1)
    n = 2000
    sets = []

    def split(lo, hi):
        sets.append(list(range(lo, hi)))
        if hi - lo > 1:
            mid = (lo + hi) // 2
            split(lo, mid)
            split(mid, hi)

    split(0, n)
    perm = list(range(n))
    rng.shuffle(perm)
    sets = [[perm[i] for i in s] for s in sets]
    costs = [rng.randint(1, 50) for _ in sets]
    sc = SetCover(list(range(n)), sets, costs)
    t0 = time.perf_counter()
    res = sc.min_cost()
    dt = time.perf_counter() - t0
    TIMINGS["laminar_n2000_s"] = round(dt, 3)
    ok_laminar = res["route"] == "laminar-dp" and valid_cover(sc, res["cover"]) \
        and dt < 2.0

    # greedy at scale
    rng = random.Random(81000000 + 18 * 100000 + 2)
    n, m = 5000, 5000
    sets = [sorted(rng.sample(range(n), 20)) for _ in range(m)]
    covered = set().union(*[set(s) for s in sets])
    for i in range(n):
        if i not in covered:
            sets[rng.randrange(m)].append(i)
    costs = [rng.randint(1, 50) for _ in sets]
    sc = SetCover(list(range(n)), sets, costs)
    t0 = time.perf_counter()
    g = sc.greedy()
    dt = time.perf_counter() - t0
    TIMINGS["greedy_n5000_s"] = round(dt, 3)
    ok_greedy = valid_cover(sc, g["cover"]) and dt < 2.0 \
        and g["lower_bound"] <= g["cost"]

    record("cell18-scale-islands", 3,
           (not ok_interval) + (not ok_laminar) + (not ok_greedy),
           {"greedy_ratio_bound": round(g["ratio_bound"], 4)})


def cell_general_engine():
    times, gaps, bad = [], [], 0
    for rep in range(20):
        rng = random.Random(81000000 + 19 * 100000 + rep)
        n, m = 40, 80
        sets = [sorted(rng.sample(range(n), rng.randint(5, 8)))
                for _ in range(m)]
        for i in range(n):
            if not any(i in s for s in sets):
                sets[rng.randrange(m)].append(i)
        costs = [rng.randint(1, 20) for _ in sets]
        sc = SetCover(list(range(n)), sets, costs)
        t0 = time.perf_counter()
        cost, cover, nodes = sc._branch_and_bound()
        dt = time.perf_counter() - t0
        times.append(dt)
        lb = sc.lower_bound()
        gaps.append(cost / lb if lb > 0 else 1.0)
        ok = valid_cover(sc, cover) and dt < 10.0 and lb <= cost + 1e-9
        bad += not ok
    TIMINGS["engine_n40_median_s"] = round(statistics.median(times), 3)
    TIMINGS["engine_n40_max_s"] = round(max(times), 3)
    record("cell18-general-engine-n40", 20, bad,
           {"median_certificate_gap": round(statistics.median(gaps), 4),
            "max_certificate_gap": round(max(gaps), 4)})


def main():
    cell_min_cost(1, weighted=True)
    cell_min_cost(2, weighted=False)
    cell_decision()
    cell_exact()
    cell_hitting()
    cell_max_coverage()
    cell_partial()
    cell_multicover()
    cell_counting()
    cell_greedy_certificate()
    cell_island(11, "interval-dp", interval_instance, "interval-dp")
    cell_island(12, "laminar-dp", laminar_instance, "laminar-dp")
    cell_bounded(13, "set-size-le2", gen_size_le2)
    cell_bounded(14, "frequency-le2", gen_freq_le2)
    cell_bounded(14, "frequency-1", gen_freq1)
    # rename the second frequency cell so both survive in results
    RESULTS["cell14b-frequency-1"] = RESULTS.pop("cell14-frequency-1")
    cell_subset_dp()
    cell_reductions()
    cell_parameterized()
    cell_control()
    cell_scale()
    cell_general_engine()
    # fresh seeds, three cells again
    cell_min_cost(1, weighted=True, seed_base=82000000)
    RESULTS["fresh-weighted-min"] = RESULTS.pop("cell01-weighted-min")
    cell_counting(seed_base=82000000)
    RESULTS["fresh-counting"] = RESULTS.pop("cell09-counting")

    total_cases = sum(v["cases"] for v in RESULTS.values())
    total_bad = sum(v["mismatches"] for v in RESULTS.values())
    summary = {"cells": len(RESULTS), "total_cases": total_cases,
               "total_mismatches": total_bad,
               "delta": total_bad / total_cases,
               "censored_fraction": 0.0}
    print(json.dumps(summary, indent=2))
    with open("results.json", "w", encoding="utf-8") as fh:
        json.dump({"summary": summary, "cells": RESULTS}, fh,
                  indent=2, sort_keys=True)
        fh.write("\n")
    with open("results.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["cell", "cases", "mismatches", "delta"])
        for name in sorted(RESULTS):
            v = RESULTS[name]
            w.writerow([name, v["cases"], v["mismatches"], v["delta"]])
    with open("timings.json", "w", encoding="utf-8") as fh:
        json.dump(TIMINGS, fh, indent=2, sort_keys=True)
        fh.write("\n")
    print("timings:", json.dumps(TIMINGS, sort_keys=True))
    return 0 if total_bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
