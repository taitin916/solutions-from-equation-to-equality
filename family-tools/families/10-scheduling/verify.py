#!/usr/bin/env python3
"""Witness for the scheduling family tool.

Every exactness cell is checked against brute force or an independent
reference written here (never importing the tool's algorithms), every
returned schedule is re-checked for feasibility, and its objective is
recomputed from the schedule itself.  Results are deterministic:
results.json / results.csv contain no timings, so a rerun in a clean
copy is byte-identical.  Timings print to stdout only.
"""
import csv
import itertools
import json
import math
import random
import time
from functools import lru_cache

import scheduling_family as sf

ROWS = []
PRED = {}


def row(cell, instances, mismatches, note=""):
    ROWS.append({"cell": cell, "instances": instances,
                 "mismatches": mismatches, "note": note})
    print(f"{cell:28s} n={instances:5d} mismatches={mismatches} {note}",
          flush=True)


def rng_for(cell, rep):
    return random.Random(73000000 + cell * 100000 + rep)


# ------------------------------------------------------------- feasibility
def overlaps(segs):
    segs = sorted(segs, key=lambda s: s["start"])
    return any(segs[i]["start"] < segs[i - 1]["end"] - 1e-9
               for i in range(1, len(segs)))


def check_single(jobs, segs, preemptive=False):
    n = len(jobs)
    by_job = {}
    for s in segs:
        by_job.setdefault(s["job"], []).append(s)
        if s["start"] < jobs[s["job"]].get("r", 0) - 1e-9:
            return False
    if set(by_job) != set(range(n)):
        return False
    for j in range(n):
        if abs(sum(s["end"] - s["start"] for s in by_job[j])
               - jobs[j]["p"]) > 1e-9:
            return False
        if not preemptive and len(by_job[j]) != 1:
            return False
        for a in jobs[j].get("prec", []):
            if max(s["end"] for s in by_job[a]) > \
                    min(s["start"] for s in by_job[j]) + 1e-9:
                return False
    return not overlaps(segs)


def check_parallel(jobs, segs, m, preemptive=False):
    n = len(jobs)
    by_job, by_machine = {}, {}
    for s in segs:
        by_job.setdefault(s["job"], []).append(s)
        by_machine.setdefault(s["machine"], []).append(s)
        if not (0 <= s["machine"] < m):
            return False
    if set(by_job) != set(range(n)):
        return False
    for j in range(n):
        if abs(sum(s["end"] - s["start"] for s in by_job[j])
               - jobs[j]["p"]) > 1e-9:
            return False
        if not preemptive and len(by_job[j]) != 1:
            return False
        if overlaps(by_job[j]):
            return False
    return all(not overlaps(v) for v in by_machine.values())


def check_shop(matrix, segs, routes=None, flow=False, preemptive=False):
    m, n = len(matrix), len(matrix[0])
    by_op, by_machine, by_job = {}, {}, {}
    for s in segs:
        by_op.setdefault((s["machine"], s["job"]), []).append(s)
        by_machine.setdefault(s["machine"], []).append(s)
        by_job.setdefault(s["job"], []).append(s)
    for i in range(m):
        for j in range(n):
            got = sum(s["end"] - s["start"] for s in by_op.get((i, j), []))
            if abs(got - matrix[i][j]) > 1e-9:
                return False
            if not preemptive and matrix[i][j] > 0 and \
                    len(by_op.get((i, j), [])) != 1:
                return False
    if any(overlaps(v) for v in by_machine.values()):
        return False
    if any(overlaps(v) for v in by_job.values()):
        return False
    if routes:
        for j in range(n):
            prev_end = 0
            for i in routes[j]:
                seg = by_op[(i, j)][0]
                if seg["start"] < prev_end - 1e-9:
                    return False
                prev_end = seg["end"]
    if flow:
        orders = []
        for i in range(m):
            orders.append([s["job"] for s in sorted(
                by_machine[i], key=lambda s: s["start"])])
        if any(o != orders[0] for o in orders):
            return False
    return True


def completion(segs):
    c = {}
    for s in segs:
        c[s["job"]] = max(c.get(s["job"], 0), s["end"])
    return c


# -------------------------------------------------------------- references
def ref_seq(jobs, cost_last, allowed=None):
    """Independent subset DP: cost_last(job, completion_time)."""
    n = len(jobs)
    psum = [0] * (1 << n)
    for mask in range(1, 1 << n):
        b = mask & -mask
        psum[mask] = psum[mask ^ b] + jobs[b.bit_length() - 1]["p"]

    @lru_cache(maxsize=None)
    def go(mask):
        if mask == (1 << n) - 1:
            return 0
        best = math.inf
        for j in range(n):
            if mask >> j & 1:
                continue
            if allowed and not allowed(j, mask):
                continue
            nm = mask | (1 << j)
            best = min(best, cost_last(j, psum[nm]) + go(nm))
        return best

    return go(0)


def ref_perm(jobs, objective):
    best = math.inf
    for order in itertools.permutations(range(len(jobs))):
        t, total = 0, 0
        ok = True
        pos = {j: k for k, j in enumerate(order)}
        for j in range(len(jobs)):
            if any(pos[a] > pos[j] for a in jobs[j].get("prec", [])):
                ok = False
                break
        if not ok:
            continue
        for j in order:
            t = max(t, jobs[j].get("r", 0)) + jobs[j]["p"]
            total = objective(jobs, j, t, total)
        best = min(best, total)
    return best


def ref_release(jobs, objective):
    n = len(jobs)

    @lru_cache(maxsize=None)
    def go(mask, t):
        if mask == (1 << n) - 1:
            return 0 if objective == "sumC" else -10**9
        best = math.inf
        for j in range(n):
            if mask >> j & 1:
                continue
            C = max(t, jobs[j].get("r", 0)) + jobs[j]["p"]
            rest = go(mask | (1 << j), C)
            val = C + rest if objective == "sumC" else max(
                C - jobs[j]["d"], rest)
            best = min(best, val)
        return best

    return go(0, 0)


def ref_preemptive(jobs, objective):
    """Unit-slot enumeration of work-conserving preemptive schedules."""
    n = len(jobs)
    p = tuple(j["p"] for j in jobs)
    r = tuple(j.get("r", 0) for j in jobs)
    d = tuple(j.get("d", 10**9) for j in jobs)

    @lru_cache(maxsize=None)
    def go(rem, t):
        if all(x == 0 for x in rem):
            return 0 if objective == "sumC" else -10**9
        ready = [j for j in range(n) if rem[j] > 0 and r[j] <= t]
        if not ready:
            return go(rem, min(r[j] for j in range(n) if rem[j] > 0))
        best = math.inf
        for j in ready:
            nrem = list(rem)
            nrem[j] -= 1
            rest = go(tuple(nrem), t + 1)
            if nrem[j] == 0:
                val = (t + 1) + rest if objective == "sumC" else max(
                    t + 1 - d[j], rest)
            else:
                val = rest
            best = min(best, val)
        return best

    return go(p, 0)


def ref_parallel_Cmax(jobs, m):
    ps = sorted((j["p"] for j in jobs), reverse=True)
    best = [math.inf]
    loads = [0] * m

    def dfs(k):
        if k == len(ps):
            best[0] = min(best[0], max(loads))
            return
        seen = set()
        for i in range(m):
            if loads[i] in seen or loads[i] + ps[k] >= best[0]:
                continue
            seen.add(loads[i])
            loads[i] += ps[k]
            dfs(k + 1)
            loads[i] -= ps[k]

    dfs(0)
    return best[0]


def ref_parallel_sumC(jobs, m):
    n = len(jobs)
    subset_cost = [0] * (1 << n)
    for mask in range(1 << n):
        t = total = 0
        for p in sorted(jobs[j]["p"] for j in range(n) if mask >> j & 1):
            t += p
            total += t
        subset_cost[mask] = total
    dp = [math.inf] * (1 << n)
    dp[0] = 0
    for _ in range(m):
        ndp = [math.inf] * (1 << n)
        for mask in range(1 << n):
            if dp[mask] == math.inf:
                continue
            rest = ((1 << n) - 1) ^ mask
            sub = rest
            while True:
                val = dp[mask] + subset_cost[sub]
                if val < ndp[mask | sub]:
                    ndp[mask | sub] = val
                if sub == 0:
                    break
                sub = (sub - 1) & rest
        dp = ndp
    return dp[(1 << n) - 1]


def ref_tree(jobs, m):
    n = len(jobs)
    pred = [set(jobs[j].get("prec", [])) for j in range(n)]

    @lru_cache(maxsize=None)
    def go(mask):
        if mask == (1 << n) - 1:
            return 0
        done = {j for j in range(n) if mask >> j & 1}
        avail = [j for j in range(n) if j not in done
                 and pred[j] <= done]
        best = math.inf
        for size in range(1, min(m, len(avail)) + 1):
            for take in itertools.combinations(avail, size):
                nm = mask
                for j in take:
                    nm |= 1 << j
                best = min(best, 1 + go(nm))
        return best

    return go(0)


def ref_unrelated_sumC(matrix):
    m, n = len(matrix), len(matrix[0])
    # best sumC of a subset on machine i (SPT order on that machine)
    subset_cost = [[0] * (1 << n) for _ in range(m)]
    for i in range(m):
        for mask in range(1 << n):
            t = total = 0
            for p in sorted(matrix[i][j] for j in range(n)
                            if mask >> j & 1):
                t += p
                total += t
            subset_cost[i][mask] = total
    dp = [math.inf] * (1 << n)
    dp[0] = 0
    for i in range(m):
        ndp = [math.inf] * (1 << n)
        for mask in range(1 << n):
            if dp[mask] == math.inf:
                continue
            rest = ((1 << n) - 1) ^ mask
            sub = rest
            while True:
                ndp[mask | sub] = min(ndp[mask | sub],
                                      dp[mask] + subset_cost[i][sub])
                if sub == 0:
                    break
                sub = (sub - 1) & rest
        dp = ndp
    return dp[(1 << n) - 1]


def ref_flow(matrix):
    """Subset DP with Pareto completion vectors (independent reference)."""
    m, n = len(matrix), len(matrix[0])
    states = {0: [tuple([0] * m)]}
    for mask in range(1 << n):
        for comp in states.get(mask, []):
            for j in range(n):
                if mask >> j & 1:
                    continue
                nc, prev = list(comp), 0
                for i in range(m):
                    nc[i] = max(nc[i], prev) + matrix[i][j]
                    prev = nc[i]
                nc = tuple(nc)
                nm = mask | (1 << j)
                lst = states.setdefault(nm, [])
                if any(all(a <= b for a, b in zip(old, nc)) for old in lst):
                    continue
                lst[:] = [old for old in lst
                          if not all(a <= b for a, b in zip(nc, old))]
                lst.append(nc)
    return min(c[-1] for c in states[(1 << n) - 1])


def ref_flow_perm(matrix):
    m, n = len(matrix), len(matrix[0])
    best = math.inf
    for order in itertools.permutations(range(n)):
        comp = [0] * m
        for j in order:
            prev = 0
            for i in range(m):
                comp[i] = max(comp[i], prev) + matrix[i][j]
                prev = comp[i]
        best = min(best, comp[-1])
    return best


def ref_job(matrix, routes):
    m, n = len(matrix), len(matrix[0])
    # incumbent: greedy serial variants written here
    best = [math.inf]
    for rule in range(3):
        stage, mf, jf = [0] * n, [0] * m, [0] * n
        for _ in range(sum(len(r) for r in routes)):
            cands = []
            for j in range(n):
                if stage[j] < len(routes[j]):
                    i = routes[j][stage[j]]
                    start = max(mf[i], jf[j])
                    rem = sum(matrix[routes[j][k]][j]
                              for k in range(stage[j], len(routes[j])))
                    key = [(start, -rem), (start, matrix[i][j]),
                           (start, -matrix[i][j])][rule]
                    cands.append((key, j))
            _, j = min(cands)
            i = routes[j][stage[j]]
            end = max(mf[i], jf[j]) + matrix[i][j]
            mf[i] = jf[j] = end
            stage[j] += 1
        best[0] = min(best[0], max(mf))
    seen = {}

    def dfs(stage, mf, jf):
        if all(stage[j] == len(routes[j]) for j in range(n)):
            best[0] = min(best[0], max(mf))
            return
        lb = max(mf)
        for j in range(n):
            rem = sum(matrix[routes[j][k]][j]
                      for k in range(stage[j], len(routes[j])))
            lb = max(lb, jf[j] + rem)
        if lb >= best[0]:
            return
        key = tuple(stage)
        vec = tuple(mf) + tuple(jf)
        frontier = seen.setdefault(key, [])
        for old in frontier:
            if all(old[k] <= vec[k] for k in range(len(vec))):
                return
        frontier[:] = [old for old in frontier
                       if not all(vec[k] <= old[k] for k in range(len(vec)))]
        frontier.append(vec)
        cands = []
        for j in range(n):
            if stage[j] < len(routes[j]):
                i = routes[j][stage[j]]
                cands.append((max(mf[i], jf[j]), -matrix[i][j], j))
        for _, _, j in sorted(cands):
            i = routes[j][stage[j]]
            end = max(mf[i], jf[j]) + matrix[i][j]
            ns, nmf, njf = stage[:], mf[:], jf[:]
            ns[j] += 1
            nmf[i] = end
            njf[j] = end
            dfs(ns, nmf, njf)

    dfs([0] * n, [0] * m, [0] * n)
    return best[0]


def ref_Lmax(jobs, prec=False):
    n = len(jobs)
    psum = [0] * (1 << n)
    for mask in range(1, 1 << n):
        b = mask & -mask
        psum[mask] = psum[mask ^ b] + jobs[b.bit_length() - 1]["p"]
    succ = [set() for _ in range(n)]
    for j in range(n):
        for a in jobs[j].get("prec", []):
            succ[a].add(j)

    @lru_cache(maxsize=None)
    def go(mask):
        if mask == 0:
            return -10**9
        vals = []
        for j in range(n):
            if not mask >> j & 1:
                continue
            if prec and succ[j] & {k for k in range(n)
                                    if mask >> k & 1 and k != j}:
                continue
            vals.append(max(go(mask ^ (1 << j)), psum[mask] - jobs[j]["d"]))
        return min(vals)

    return go((1 << n) - 1)


def ref_perm_fast(jobs, kind):
    """Permutation brute force, tight loops, for anchor instances."""
    n = len(jobs)
    p = [j["p"] for j in jobs]
    w = [j.get("w", 1) for j in jobs]
    d = [j.get("d", 10**9) for j in jobs]
    r = [j.get("r", 0) for j in jobs]
    pairs = [(a, j) for j in range(n) for a in jobs[j].get("prec", [])]
    best = math.inf
    for order in itertools.permutations(range(n)):
        if pairs:
            pos = [0] * n
            for k, j in enumerate(order):
                pos[j] = k
            if any(pos[a] > pos[j] for a, j in pairs):
                continue
        t = 0
        total = -10**9 if kind == "Lmax" else 0
        for j in order:
            if r[j] > t:
                t = r[j]
            t += p[j]
            if kind == "sumC":
                total += t
            elif kind == "sumwC":
                total += w[j] * t
            elif kind == "Lmax":
                if t - d[j] > total:
                    total = t - d[j]
            elif kind == "sumU":
                total += t > d[j]
            elif kind == "sumwU":
                total += w[j] if t > d[j] else 0
            elif kind == "sumwT":
                if t > d[j]:
                    total += w[j] * (t - d[j])
        if total < best:
            best = total
    return best


def make_jobs(rng, n, pmax=20, wmax=10, dmax=60, rmax=0, prec_p=0.0):
    jobs = []
    for j in range(n):
        job = {"p": rng.randint(1, pmax), "w": rng.randint(1, wmax),
               "d": rng.randint(1, dmax)}
        if rmax:
            job["r"] = rng.randint(0, rmax)
        jobs.append(job)
    if prec_p:
        order = list(range(n))
        rng.shuffle(order)
        pos = {j: k for k, j in enumerate(order)}
        for a in range(n):
            for b in range(n):
                if pos[a] < pos[b] and rng.random() < prec_p:
                    jobs[b].setdefault("prec", []).append(a)
    return jobs


def eq(a, b):
    return abs(a - b) <= 1e-9


def main():
    t_start = time.time()
    REPS = 220

    # 1 SPT
    mis = 0
    for rep in range(REPS):
        rng = rng_for(1, rep)
        jobs = make_jobs(rng, 9)
        r = sf.solve("1||sumC", {"jobs": jobs})
        ref = ref_seq(jobs, lambda j, C: C)
        obj = sum(completion(r["schedule"]).values())
        mis += not (check_single(jobs, r["schedule"]) and eq(obj, ref)
                    and eq(r["objective"], ref))
    row("cell1-1||sumC", REPS, mis)

    # 2 WSPT
    mis = 0
    for rep in range(REPS):
        rng = rng_for(2, rep)
        jobs = make_jobs(rng, 9)
        r = sf.solve("1||sum wC", {"jobs": jobs})
        ref = ref_seq(jobs, lambda j, C: jobs[j]["w"] * C)
        c = completion(r["schedule"])
        obj = sum(jobs[j]["w"] * c[j] for j in c)
        mis += not (check_single(jobs, r["schedule"]) and eq(obj, ref))
    row("cell2-1||sum wC", REPS, mis)

    # 3 EDD
    mis = 0
    for rep in range(REPS):
        rng = rng_for(3, rep)
        jobs = make_jobs(rng, 9)
        r = sf.solve("1||Lmax", {"jobs": jobs})
        ref = ref_Lmax(jobs)
        c = completion(r["schedule"])
        obj = max(c[j] - jobs[j]["d"] for j in c)
        mis += not (check_single(jobs, r["schedule"]) and eq(obj, ref))
    row("cell3-1||Lmax", REPS, mis)

    # 4 Moore-Hodgson
    mis = 0
    for rep in range(REPS):
        rng = rng_for(4, rep)
        jobs = make_jobs(rng, 9, dmax=45)
        r = sf.solve("1||sumU", {"jobs": jobs})
        ref = ref_seq(jobs, lambda j, C: 1 if C > jobs[j]["d"] else 0)
        c = completion(r["schedule"])
        obj = sum(1 for j in c if c[j] > jobs[j]["d"])
        mis += not (check_single(jobs, r["schedule"]) and eq(obj, ref))
    row("cell4-1||sumU", REPS, mis)

    # 5 Lawler
    mis = 0
    for rep in range(REPS):
        rng = rng_for(5, rep)
        jobs = make_jobs(rng, 9, prec_p=0.25)
        r = sf.solve("1|prec|Lmax", {"jobs": jobs})
        n = len(jobs)
        psum = [0] * (1 << n)
        for mask in range(1, 1 << n):
            b = mask & -mask
            psum[mask] = psum[mask ^ b] + jobs[b.bit_length() - 1]["p"]
        succ = [set() for _ in range(n)]
        for j in range(n):
            for a in jobs[j].get("prec", []):
                succ[a].add(j)

        @lru_cache(maxsize=None)
        def go(mask):
            if mask == 0:
                return -10**9
            return min(max(go(mask ^ (1 << j)), psum[mask] - jobs[j]["d"])
                       for j in range(n)
                       if mask >> j & 1 and not (succ[j] &
                                                 {k for k in range(n)
                                                  if mask >> k & 1 and k != j}))
        ref = go((1 << n) - 1)
        c = completion(r["schedule"])
        obj = max(c[j] - jobs[j]["d"] for j in c)
        mis += not (check_single(jobs, r["schedule"]) and eq(obj, ref))
    row("cell5-1|prec|Lmax", REPS, mis)

    # 6 SRPT
    mis = 0
    for rep in range(REPS):
        rng = rng_for(6, rep)
        jobs = [{"p": rng.randint(1, 4), "r": rng.randint(0, 8)}
                for _ in range(7)]
        r = sf.solve("1|rj,prmp|sumC", {"jobs": jobs})
        ref = ref_preemptive(jobs, "sumC")
        obj = sum(completion(r["schedule"]).values())
        mis += not (check_single(jobs, r["schedule"], preemptive=True)
                    and eq(obj, ref))
    row("cell6-1|rj,prmp|sumC", REPS, mis)

    # 7 Horn/EDF
    mis = 0
    for rep in range(REPS):
        rng = rng_for(7, rep)
        jobs = [{"p": rng.randint(1, 4), "r": rng.randint(0, 8),
                 "d": rng.randint(2, 20)} for _ in range(7)]
        r = sf.solve("1|rj,prmp|Lmax", {"jobs": jobs})
        ref = ref_preemptive(jobs, "Lmax")
        c = completion(r["schedule"])
        obj = max(c[j] - jobs[j]["d"] for j in c)
        mis += not (check_single(jobs, r["schedule"], preemptive=True)
                    and eq(obj, ref))
    row("cell7-1|rj,prmp|Lmax", REPS, mis)

    # 8 weighted U DP
    mis = 0
    for rep in range(REPS):
        rng = rng_for(8, rep)
        jobs = make_jobs(rng, 10, dmax=50)
        r = sf.solve("1||sum wU", {"jobs": jobs})
        ref = ref_seq(jobs, lambda j, C: jobs[j]["w"]
                      if C > jobs[j]["d"] else 0)
        c = completion(r["schedule"])
        obj = sum(jobs[j]["w"] for j in c if c[j] > jobs[j]["d"])
        mis += not (check_single(jobs, r["schedule"]) and eq(obj, ref))
    row("cell8-1||sum wU", REPS, mis)

    # 9 weighted tardiness
    mis = 0
    for rep in range(REPS):
        rng = rng_for(9, rep)
        jobs = make_jobs(rng, 9, dmax=55)
        r = sf.solve("1||sum wT", {"jobs": jobs})
        ref = ref_seq(jobs, lambda j, C: jobs[j]["w"]
                      * max(0, C - jobs[j]["d"]))
        c = completion(r["schedule"])
        obj = sum(jobs[j]["w"] * max(0, c[j] - jobs[j]["d"]) for j in c)
        mis += not (check_single(jobs, r["schedule"]) and eq(obj, ref)
                    and r["exact"])
    row("cell9-1||sum wT", REPS, mis)

    # 10 release sumC, exact forced
    mis = 0
    for rep in range(REPS):
        rng = rng_for(10, rep)
        jobs = make_jobs(rng, 9, rmax=35)
        r = sf.solve("1|rj|sumC", {"jobs": jobs, "delta_max": -1})
        ref = ref_release(jobs, "sumC")
        obj = sum(completion(r["schedule"]).values())
        mis += not (check_single(jobs, r["schedule"]) and eq(obj, ref)
                    and r["exact"])
    row("cell10-1|rj|sumC", REPS, mis)

    # 11 release Lmax, exact forced
    mis = 0
    for rep in range(REPS):
        rng = rng_for(11, rep)
        jobs = make_jobs(rng, 9, rmax=35, dmax=70)
        r = sf.solve("1|rj|Lmax", {"jobs": jobs, "delta_max": -1})
        ref = ref_release(jobs, "Lmax")
        c = completion(r["schedule"])
        obj = max(c[j] - jobs[j]["d"] for j in c)
        mis += not (check_single(jobs, r["schedule"]) and eq(obj, ref)
                    and r["exact"])
    row("cell11-1|rj|Lmax", REPS, mis)

    # 12 prec sumC
    mis = 0
    for rep in range(REPS):
        rng = rng_for(12, rep)
        jobs = make_jobs(rng, 9, prec_p=0.25)
        r = sf.solve("1|prec|sumC", {"jobs": jobs})
        pred = [set(jobs[j].get("prec", [])) for j in range(9)]
        ref = ref_seq(jobs, lambda j, C: C,
                      allowed=lambda j, mask: all(mask >> a & 1
                                                  for a in pred[j]))
        obj = sum(completion(r["schedule"]).values())
        mis += not (check_single(jobs, r["schedule"]) and eq(obj, ref))
    row("cell12-1|prec|sumC", REPS, mis)

    # permutation-brute anchor: 40 instances per sequencing cell, n=7,
    # validating the references themselves against raw enumeration
    mis = 0
    anchor_kinds = [
        ("sumC", lambda jobs: ref_seq(jobs, lambda j, C: C), {}),
        ("sumwC", lambda jobs: ref_seq(jobs, lambda j, C: jobs[j]["w"] * C),
         {}),
        ("Lmax", lambda jobs: ref_Lmax(jobs), {}),
        ("sumU", lambda jobs: ref_seq(
            jobs, lambda j, C: 1 if C > jobs[j]["d"] else 0),
         {"dmax": 45}),
        ("sumwU", lambda jobs: ref_seq(
            jobs, lambda j, C: jobs[j]["w"] if C > jobs[j]["d"] else 0),
         {"dmax": 50}),
        ("sumwT", lambda jobs: ref_seq(
            jobs, lambda j, C: jobs[j]["w"] * max(0, C - jobs[j]["d"])),
         {"dmax": 55}),
        ("sumC", lambda jobs: ref_release(jobs, "sumC"), {"rmax": 35}),
        ("Lmax", lambda jobs: ref_release(jobs, "Lmax"),
         {"rmax": 35, "dmax": 70}),
        ("sumC", lambda jobs: ref_seq(
            jobs, lambda j, C: C,
            allowed=lambda j, mask: all(
                mask >> a & 1 for a in jobs[j].get("prec", []))),
         {"prec_p": 0.25}),
        ("Lmax", lambda jobs: ref_Lmax(jobs, prec=True), {"prec_p": 0.25}),
    ]
    for idx, (kind, ref_fn, kw) in enumerate(anchor_kinds):
        for rep in range(40):
            rng = rng_for(900 + idx, rep)
            jobs = make_jobs(rng, 7, **kw)
            mis += ref_fn(jobs) != ref_perm_fast(jobs, kind)
    for rep in range(40):
        rng = rng_for(920, rep)
        matrix = [[rng.randint(1, 15) for _ in range(7)] for _ in range(4)]
        mis += ref_flow(matrix) != ref_flow_perm(matrix)
    row("anchor-permutation-brute", 440, mis)


    # 13 P sumC
    mis = 0
    for rep in range(REPS):
        rng = rng_for(13, rep)
        jobs = make_jobs(rng, 8)
        r = sf.solve("P||sumC", {"jobs": jobs, "machines": 3})
        ref = ref_parallel_sumC(jobs, 3)
        obj = sum(completion(r["schedule"]).values())
        mis += not (check_parallel(jobs, r["schedule"], 3) and eq(obj, ref))
    row("cell13-P||sumC", REPS, mis)

    # 14 P prmp Cmax: bound attained + feasible
    mis = 0
    for rep in range(REPS):
        rng = rng_for(14, rep)
        jobs = make_jobs(rng, 12)
        r = sf.solve("P|prmp|Cmax", {"jobs": jobs, "machines": 3})
        bound = max(max(j["p"] for j in jobs),
                    sum(j["p"] for j in jobs) / 3)
        obj = max(s["end"] for s in r["schedule"])
        mis += not (check_parallel(jobs, r["schedule"], 3, preemptive=True)
                    and eq(obj, bound))
    row("cell14-P|prmp|Cmax", REPS, mis)

    # 15 P Cmax exact forced
    mis = 0
    for rep in range(REPS):
        rng = rng_for(15, rep)
        jobs = make_jobs(rng, 9, pmax=30)
        r = sf.solve("P||Cmax", {"jobs": jobs, "machines": 3,
                                 "delta_max": -1})
        ref = ref_parallel_Cmax(jobs, 3)
        obj = max(s["end"] for s in r["schedule"])
        mis += not (check_parallel(jobs, r["schedule"], 3) and eq(obj, ref)
                    and r["exact"])
    row("cell15-P||Cmax", REPS, mis)

    # 16 tree unit
    mis = 0
    for rep in range(REPS):
        rng = rng_for(16, rep)
        n = 9
        jobs = [{"p": 1} for _ in range(n)]
        if rep % 2 == 0:  # intree: each job at most one successor
            for j in range(n - 1):
                if rng.random() < 0.8:
                    parent = rng.randint(j + 1, n - 1)
                    jobs[j].setdefault("prec", [])
                    # j before parent; ensure parent succ count: track below
                    jobs[parent].setdefault("prec", []).append(j)
            # repair: a job may gain several preds (fine) but each job
            # must have at most one successor: rebuild cleanly
            jobs = [{"p": 1} for _ in range(n)]
            for j in range(n - 1):
                if rng.random() < 0.85:
                    succ = rng.randint(j + 1, n - 1)
                    jobs[succ].setdefault("prec", []).append(j)
            cell = "P|intree,pj=1|Cmax"
        else:  # outtree: each job at most one predecessor
            for j in range(1, n):
                if rng.random() < 0.85:
                    jobs[j]["prec"] = [rng.randint(0, j - 1)]
            cell = "P|outtree,pj=1|Cmax"
        r = sf.solve(cell, {"jobs": jobs, "machines": 3})
        ref = ref_tree(jobs, 3)
        obj = max(s["end"] for s in r["schedule"])
        mis += not (check_parallel(jobs, r["schedule"], 3) and eq(obj, ref)
                    and all(
                        max(x["end"] for x in r["schedule"] if x["job"] == a)
                        <= min(x["start"] for x in r["schedule"]
                               if x["job"] == j)
                        for j in range(n)
                        for a in jobs[j].get("prec", [])))
    row("cell16-P|tree,pj=1|Cmax", REPS, mis)

    # 17 R sumC
    mis = 0
    for rep in range(REPS):
        rng = rng_for(17, rep)
        matrix = [[rng.randint(1, 20) for _ in range(8)] for _ in range(3)]
        r = sf.solve("R||sumC", {"matrix": matrix})
        ref = ref_unrelated_sumC(matrix)
        obj = sum(completion(r["schedule"]).values())
        jobs = [{"p": 0} for _ in range(8)]
        feas = all(not overlaps([s for s in r["schedule"]
                                 if s["machine"] == i]) for i in range(3))
        feas = feas and all(
            abs(s["end"] - s["start"] - matrix[s["machine"]][s["job"]])
            < 1e-9 for s in r["schedule"]) and len(r["schedule"]) == 8
        mis += not (feas and eq(obj, ref))
    row("cell17-R||sumC", REPS, mis)

    # 18 Johnson
    mis = 0
    for rep in range(REPS):
        rng = rng_for(18, rep)
        matrix = [[rng.randint(1, 20) for _ in range(8)] for _ in range(2)]
        r = sf.solve("F2||Cmax", {"matrix": matrix})
        ref = ref_flow(matrix)
        obj = max(s["end"] for s in r["schedule"])
        mis += not (check_shop(matrix, r["schedule"], flow=True)
                    and eq(obj, ref))
    row("cell18-F2||Cmax", REPS, mis)

    # 19 flow prmu exact forced
    mis = 0
    for rep in range(REPS):
        rng = rng_for(19, rep)
        matrix = [[rng.randint(1, 15) for _ in range(7)] for _ in range(4)]
        r = sf.solve("Fm|prmu|Cmax", {"matrix": matrix, "delta_max": -1})
        ref = ref_flow(matrix)
        obj = max(s["end"] for s in r["schedule"])
        mis += not (check_shop(matrix, r["schedule"], flow=True)
                    and eq(obj, ref) and r["exact"])
    row("cell19-Fm|prmu|Cmax", REPS, mis)

    # 20 open shop: preemptive bound + O2 exact against the bound
    mis = 0
    for rep in range(REPS):
        rng = rng_for(20, rep)
        matrix = [[rng.randint(0, 5) for _ in range(6)] for _ in range(3)]
        r = sf.solve("O|prmp|Cmax", {"matrix": matrix})
        bound = max([sum(row_) for row_ in matrix] +
                    [sum(matrix[i][j] for i in range(3)) for j in range(6)])
        obj = max((s["end"] for s in r["schedule"]), default=0)
        mis += not (check_shop(matrix, r["schedule"], preemptive=True)
                    and eq(obj, bound))
    row("cell20a-O|prmp|Cmax", REPS, mis)
    mis = 0
    for rep in range(REPS):
        rng = rng_for(21, rep)
        matrix = [[rng.randint(1, 9) for _ in range(6)] for _ in range(2)]
        r = sf.solve("O||Cmax", {"matrix": matrix, "delta_max": -1})
        bound = max(sum(matrix[0]), sum(matrix[1]),
                    max(matrix[0][j] + matrix[1][j] for j in range(6)))
        obj = max(s["end"] for s in r["schedule"])
        mis += not (check_shop(matrix, r["schedule"]) and eq(obj, bound)
                    and r["exact"])
    row("cell20b-O2||Cmax", REPS, mis)

    # 21 job shop exact forced
    mis = 0
    for rep in range(REPS):
        rng = rng_for(22, rep)
        n, m = 4, 3
        matrix = [[rng.randint(1, 9) for _ in range(n)] for _ in range(m)]
        routes = [rng.sample(range(m), m) for _ in range(n)]
        r = sf.solve("J||Cmax", {"matrix": matrix, "routes": routes,
                                 "delta_max": -1})
        ref = ref_job(matrix, routes)
        obj = max(s["end"] for s in r["schedule"])
        mis += not (check_shop(matrix, r["schedule"], routes=routes)
                    and eq(obj, ref) and r["exact"])
    row("cell21-J||Cmax", REPS, mis)

    # 22 intervals
    mis = 0
    for rep in range(REPS):
        rng = rng_for(23, rep)
        intervals = []
        for _ in range(12):
            s = rng.randint(0, 30)
            intervals.append((s, s + rng.randint(1, 10), rng.randint(1, 10)))
        r = sf.solve("interval|weighted", {"intervals": intervals})
        conflict = [0] * 12
        for a in range(12):
            for b in range(12):
                if a != b and intervals[a][0] < intervals[b][1] \
                        and intervals[b][0] < intervals[a][1]:
                    conflict[a] |= 1 << b
        feas = [True] * (1 << 12)
        weight = [0] * (1 << 12)
        ref = 0
        for mask in range(1, 1 << 12):
            b = mask & -mask
            j = b.bit_length() - 1
            prev = mask ^ b
            feas[mask] = feas[prev] and not (conflict[j] & prev)
            weight[mask] = weight[prev] + intervals[j][2]
            if feas[mask] and weight[mask] > ref:
                ref = weight[mask]
        obj = sum(intervals[j][2] for j in r["chosen"])
        feas = not overlaps(r["schedule"])
        mis += not (feas and eq(obj, ref))
    row("cell22a-weighted-intervals", REPS, mis)
    mis = 0
    for rep in range(REPS):
        rng = rng_for(24, rep)
        intervals = []
        for _ in range(14):
            s = rng.randint(0, 30)
            intervals.append((s, s + rng.randint(1, 10), 1))
        r = sf.solve("interval|partition", {"intervals": intervals})
        events = []
        for s, e, _ in intervals:
            events.append((s, 1))
            events.append((e, -1))
        depth = cur = 0
        for _, delta in sorted(events, key=lambda x: (x[0], x[1])):
            cur += delta
            depth = max(depth, cur)
        feas = all(not overlaps([x for x in r["schedule"]
                                 if x["machine"] == i])
                   for i in range(r["objective"]))
        mis += not (feas and r["objective"] == depth)
    row("cell22b-interval-partition", REPS, mis)

    # 23 classification router
    mis = 0
    for (alpha, beta, gamma), (status, door) in sf.MAP.items():
        c = sf.classify(alpha, beta, gamma)
        mis += not (c["in_map"] and c["status"] == status
                    and c["door"] == door)
    open_cells = [k for k, (s, _) in sf.MAP.items() if "open" in s]
    unknown = sf.classify("X", "?", "?")
    mis += unknown["in_map"]
    row("cell23-classification", len(sf.MAP), mis,
        f"open_cells={len(open_cells)}")

    # 24 archive + counting
    mis = 0
    for rep in range(REPS):
        rng = rng_for(25, rep)
        jobs = make_jobs(rng, 9)
        r = sf.solve("1||sum wT", {"jobs": jobs})
        arch = sf.Archive()
        arch.put("1||sum wT", jobs, r)
        shuffled = jobs[:]
        rng.shuffle(shuffled)
        got = arch.get("1||sum wT", shuffled)
        mis += got != r["objective"]
    row("cell24a-archive-recognition", REPS, mis)
    mis = 0
    for rep in range(REPS):
        rng = rng_for(26, rep)
        jobs = [{"p": rng.randint(1, 3)} for _ in range(7)]
        ps = [j["p"] for j in jobs]
        totals = []
        for order in itertools.permutations(range(7)):
            t = total = 0
            for j in order:
                t += ps[j]
                total += t
            totals.append(total)
        best = min(totals)
        count = sum(1 for x in totals if x == best)
        if False:
            pass
        for order in []:
            t = total = 0
            for j in order:
                t += jobs[j]["p"]
                total += t
            count += total == best
        mis += sf.count_optimal_spt(jobs) != count
    row("cell24b-count-optimal-SPT", REPS, mis)
    mis = 0
    for rep in range(REPS):
        rng = rng_for(27, rep)
        jobs = make_jobs(rng, 7, prec_p=0.3)
        pairs = [(a, j) for j in range(7)
                 for a in jobs[j].get("prec", [])]
        count = 0
        for order in itertools.permutations(range(7)):
            pos = [0] * 7
            for k, j in enumerate(order):
                pos[j] = k
            count += all(pos[a] < pos[j] for a, j in pairs)
        mis += sf.count_linear_extensions(jobs) != count
    row("cell24c-count-linear-extensions", REPS, mis)

    # 25 online list + LPT bound
    mis = 0
    for m in range(2, 10):
        p_list = [1] * (m * (m - 1)) + [m]
        cmax, _ = sf.online_list(p_list, m)
        mis += not (cmax == 2 * m - 1)
    row("cell25a-online-adversarial", 8, mis, "ratio=2-1/m attained")
    mis = 0
    worst = 0.0
    for rep in range(REPS):
        rng = rng_for(28, rep)
        jobs = make_jobs(rng, 9, pmax=30)
        assign, loads = sf._lpt(jobs, 3)
        opt = ref_parallel_Cmax(jobs, 3)
        ratio = max(loads) / opt
        worst = max(worst, ratio)
        mis += ratio > 4 / 3 - 1 / 9 + 1e-9
    row("cell25b-LPT-bound", REPS, mis, f"worst_ratio={worst:.4f}")

    # 26 certificate sweeps at delta_max = 0.01
    sweep = {}
    for n in (20, 60, 200):
        closed = exact = 0
        dcs = []
        for rep in range(200):
            rng = random.Random(74000000 + n * 100000 + rep)
            jobs = [{"p": rng.randint(1, 100)} for _ in range(n)]
            r = sf.solve("P||Cmax", {"jobs": jobs, "machines": 5})
            closed += r["delta_cert"] <= 0.01
            exact += r["exact"]
            dcs.append(r["delta_cert"])
        dcs.sort()
        sweep[f"P||Cmax n={n}"] = {"closed": closed, "exact": exact,
                                   "median_delta_cert": round(dcs[100], 6),
                                   "max_delta_cert": round(dcs[-1], 6)}
        row(f"sweep-P||Cmax-n{n}", 200, 0,
            f"closed={closed}/200 exact={exact} "
            f"median_dc={dcs[100]:.6f} max_dc={dcs[-1]:.6f}")
    for n in (20, 100):
        closed = exact = censored = 0
        dcs = []
        for rep in range(200):
            rng = random.Random(75000000 + n * 100000 + rep)
            jobs = [{"p": rng.randint(1, 20), "r": rng.randint(0, 10 * n)}
                    for _ in range(n)]
            r = sf.solve("1|rj|sumC", {"jobs": jobs})
            closed += r["delta_cert"] <= 0.01
            exact += r["exact"]
            censored += r["censored_exact"]
            dcs.append(r["delta_cert"])
        dcs.sort()
        sweep[f"1|rj|sumC n={n}"] = {"closed": closed, "exact": exact,
                                     "censored_exact": censored,
                                     "median_delta_cert": round(dcs[100], 6),
                                     "max_delta_cert": round(dcs[-1], 6)}
        row(f"sweep-1|rj|sumC-n{n}", 200, 0,
            f"closed={closed}/200 exact={exact} censored={censored} "
            f"median_dc={dcs[100]:.6f} max_dc={dcs[-1]:.6f}")

    # exact engines at declared sizes
    engines = {}
    engines_seed = {"P||Cmax n=30 m=5": 0, "Fm|prmu|Cmax n=10 m=5": 100000, "J3 n=6": 200000}
    censored_total = 0
    for name, make in [
        ("P||Cmax n=30 m=5", lambda rng: sf.solve(
            "P||Cmax", {"jobs": [{"p": rng.randint(1, 100)}
                                 for _ in range(30)],
                        "machines": 5, "delta_max": -1})),
        ("Fm|prmu|Cmax n=10 m=5", lambda rng: sf.solve(
            "Fm|prmu|Cmax",
            {"matrix": [[rng.randint(1, 20) for _ in range(10)]
                        for _ in range(5)], "delta_max": -1})),
        ("J3 n=6", lambda rng: sf.solve(
            "J||Cmax",
            {"matrix": [[rng.randint(1, 9) for _ in range(6)]
                        for _ in range(3)],
             "routes": [rng.sample(range(3), 3) for _ in range(6)],
             "delta_max": -1})),
    ]:
        exact = censored = nodes = 0
        for rep in range(20):
            rng = random.Random(76000000 + engines_seed[name] + rep)
            r = make(rng)
            exact += r["exact"]
            censored += r["censored_exact"]
            nodes += r["operations"]
        engines[name] = {"exact": exact, "censored": censored,
                         "nodes": nodes}
        censored_total += censored
        row(f"engine-{name}", 20, 20 - exact,
            f"exact={exact}/20 censored={censored} nodes={nodes}")

    # polynomial islands at large n (timings to stdout only)
    rng = random.Random(77000000)
    big = [{"p": rng.randint(1, 100), "w": rng.randint(1, 10),
            "d": rng.randint(1, 100000), "r": rng.randint(0, 50000)}
           for _ in range(100000)]
    islands = [
        ("SPT n=100000", lambda: sf.spt(big)),
        ("WSPT n=100000", lambda: sf.wspt(big)),
        ("EDD n=100000", lambda: sf.edd(big)),
        ("Moore-Hodgson n=100000", lambda: sf.moore_hodgson(big)),
        ("SRPT n=100000", lambda: sf.srpt(big)),
        ("Horn n=100000", lambda: sf.horn_edf(big)),
        ("P||sumC n=100000 m=8", lambda: sf.parallel_sumC(big, 8)),
        ("McNaughton n=100000 m=8",
         lambda: sf.parallel_prmp_Cmax(big, 8)),
        ("Johnson n=100000", lambda: sf.johnson(
            [[j["p"] for j in big], [j["w"] * 7 % 100 + 1 for j in big]])),
        ("Lawler n=20000", lambda: sf.lawler_fmax(
            [{"p": 1, "d": j % 5000,
              "prec": [j - 1] if j and j % 3 else []}
             for j in range(20000)])),
        ("Hu n=20000 m=4", lambda: sf.tree_unit_Cmax(
            [{"p": 1, "prec": [j // 2] if j else []} for j in range(20000)],
            4)),
        ("R||sumC n=60 m=4", lambda: sf.unrelated_sumC(
            [[rng.randint(1, 50) for _ in range(60)] for _ in range(4)])),
        ("weighted intervals n=100000", lambda: sf.weighted_intervals(
            [(j * 2 % 100000, j * 2 % 100000 + 5, j % 7 + 1)
             for j in range(100000)])),
        ("O|prmp|Cmax n=30 m=4", lambda: sf.open_prmp(
            [[rng.randint(0, 5) for _ in range(30)] for _ in range(4)])),
    ]
    island_times = {}
    for name, fn in islands:
        t0 = time.time()
        fn()
        island_times[name] = round(time.time() - t0, 3)
        print(f"island {name}: {island_times[name]}s", flush=True)
    PRED["P2_islands_under_1s"] = all(v < 1 for v in island_times.values())

    # control: corrupted data must change the objective and be seen
    jobs = [{"p": 3, "w": 2, "d": 5}, {"p": 2, "w": 1, "d": 4},
            {"p": 4, "w": 3, "d": 9}, {"p": 1, "w": 1, "d": 3}]
    base = sf.solve("1||sum wT", {"jobs": jobs})["objective"]
    corrupted = [dict(j) for j in jobs]
    corrupted[0]["p"] = 30
    changed = sf.solve("1||sum wT", {"jobs": corrupted})["objective"]
    easy = sf.solve("1||sumC", {"jobs": [{"p": 5}]})["objective"]
    control_ok = changed != base and easy == 5
    row("control", 2, 0 if control_ok else 1,
        f"objective {base} -> {changed} after corrupting p")

    # predictions
    correctness = [r for r in ROWS if r["cell"].startswith("cell")]
    PRED["P1_all_exact_cells_match"] = all(
        r["mismatches"] == 0 for r in correctness)
    PRED["P3_P_certificate"] = (
        sweep["P||Cmax n=200"]["closed"] >= 180
        and sweep["P||Cmax n=200"]["closed"]
        > sweep["P||Cmax n=20"]["closed"])
    PRED["P4_release_certificate"] = sweep["1|rj|sumC n=100"]["closed"] >= 100
    PRED["P5_control"] = control_ok
    PRED["P6_exact_engines"] = censored_total == 0
    total_mis = sum(r["mismatches"] for r in ROWS)
    total_cases = sum(r["instances"] for r in ROWS)
    delta = total_mis / total_cases if total_cases else 0.0
    print(f"TOTAL cases={total_cases} mismatches={total_mis} "
          f"delta={delta:.6f} censored_engines={censored_total}")
    print("PREDICTIONS", json.dumps(PRED, sort_keys=True))
    print(f"elapsed {time.time() - t_start:.1f}s (stdout only)")

    results = {"rows": ROWS, "sweep": sweep, "engines": engines,
               "predictions": {k: v for k, v in PRED.items()
                               if not k.startswith("P2")},
               "total_cases": total_cases, "total_mismatches": total_mis,
               "delta": round(delta, 6)}
    with open("results.json", "w") as f:
        json.dump(results, f, indent=2, sort_keys=True)
        f.write("\n")
    with open("results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["cell", "instances", "mismatches", "note"])
        for r in ROWS:
            w.writerow([r["cell"], r["instances"], r["mismatches"],
                        r["note"]])


if __name__ == "__main__":
    main()
