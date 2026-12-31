#!/usr/bin/env python3
"""Scheduling family — one working tool.

Closure-map router for deterministic scheduling (Graham alpha|beta|gamma).
Every cell is routed to its polynomial island, an exact engine, or a
certificate door: a heuristic schedule plus a proven lower bound LB, with
delta_cert = (UB - LB)/UB (Lmax uses a scale denominator).  A certificate
closes the instance at the declared delta_max without search; otherwise
the exact engine runs inside its budget, and if the budget is spent the
best schedule returns with its delta_cert and censored_exact=True.
Nothing is approximated silently.

Jobs are dicts: p (processing), w (weight, default 1), r (release,
default 0), d (due date, default inf), prec (list of predecessor indices).
Shop cells take a matrix p[i][j] = processing of job j on machine i.
Schedules return as segments: {job, machine, start, end}.

Stdlib only.  Ali Sheikh — co-authored Humanity.
"""
import hashlib
import heapq
import itertools
import json
import math
import random
from fractions import Fraction

INF = float("inf")


def _jobs(jobs):
    out = []
    for j in jobs:
        out.append({
            "p": j["p"], "w": j.get("w", 1), "r": j.get("r", 0),
            "d": j.get("d", INF), "prec": list(j.get("prec", [])),
        })
    return out


def _result(cell, door, exact, objective, schedule, lower_bound=None,
            delta_cert=0.0, operations=0, censored_exact=False, **extra):
    r = {"cell": cell, "door": door, "exact": exact, "objective": objective,
         "lower_bound": objective if lower_bound is None else lower_bound,
         "delta_cert": delta_cert, "schedule": schedule,
         "operations": operations, "censored_exact": censored_exact}
    r.update(extra)
    return r


def _segments_from_order(jobs, order, machine=0):
    segs, t = [], 0
    for j in order:
        t = max(t, jobs[j]["r"])
        segs.append({"job": j, "machine": machine, "start": t,
                     "end": t + jobs[j]["p"]})
        t += jobs[j]["p"]
    return segs


def _completion(segs):
    c = {}
    for s in segs:
        c[s["job"]] = max(c.get(s["job"], 0), s["end"])
    return c


def _obj_sum_wC(jobs, segs):
    c = _completion(segs)
    return sum(jobs[j]["w"] * c[j] for j in c)


def _obj_Lmax(jobs, segs):
    c = _completion(segs)
    return max((c[j] - jobs[j]["d"] for j in c), default=0)


# ---------------------------------------------------------------- islands
def _segs_order(ps, rs, order):
    segs, t = [], 0
    append = segs.append
    for j in order:
        if rs[j] > t:
            t = rs[j]
        append({"job": j, "machine": 0, "start": t, "end": t + ps[j]})
        t += ps[j]
    return segs


def spt(jobs):
    ps = [j["p"] for j in jobs]
    rs = [j.get("r", 0) for j in jobs]
    order = sorted(range(len(jobs)), key=ps.__getitem__)
    segs = _segs_order(ps, rs, order)
    return _result("1||sumC", "SPT island", True,
                   sum(s["end"] for s in segs), segs, order=order)


def wspt(jobs):
    ps = [j["p"] for j in jobs]
    ws = [j.get("w", 1) for j in jobs]
    rs = [j.get("r", 0) for j in jobs]
    ratios = [ps[j] / ws[j] for j in range(len(jobs))]
    order = sorted(range(len(jobs)), key=ratios.__getitem__)
    bad = any(ps[order[i]] * ws[order[i + 1]] >
              ps[order[i + 1]] * ws[order[i]]
              for i in range(len(order) - 1))
    if bad:
        order = sorted(range(len(jobs)),
                       key=lambda j: (Fraction(ps[j], ws[j]), j))
    segs = _segs_order(ps, rs, order)
    return _result("1||sum wC", "WSPT island", True,
                   sum(ws[s["job"]] * s["end"] for s in segs), segs,
                   order=order)


def edd(jobs):
    ps = [j["p"] for j in jobs]
    ds = [j.get("d", INF) for j in jobs]
    rs = [j.get("r", 0) for j in jobs]
    order = sorted(range(len(jobs)), key=ds.__getitem__)
    segs = _segs_order(ps, rs, order)
    return _result("1||Lmax", "EDD island", True,
                   max((s["end"] - ds[s["job"]] for s in segs), default=0),
                   segs, order=order)


def moore_hodgson(jobs):
    ps = [j["p"] for j in jobs]
    ds = [j.get("d", INF) for j in jobs]
    rs = [j.get("r", 0) for j in jobs]
    order = sorted(range(len(jobs)), key=ds.__getitem__)
    kept_set, heap, t = set(), [], 0
    for j in order:
        kept_set.add(j)
        heapq.heappush(heap, (-ps[j], j))
        t += ps[j]
        if t > ds[j]:
            negp, drop = heapq.heappop(heap)
            kept_set.discard(drop)
            t += negp
    kept = [j for j in order if j in kept_set]
    late = [j for j in order if j not in kept_set]
    full = kept + late
    segs = _segs_order(ps, rs, full)
    return _result("1||sumU", "Moore-Hodgson island", True,
                   len(late), segs, order=full, on_time=kept)


def lawler_fmax(jobs):
    """1|prec|fmax with f_j(C)=C-d_j (Lmax): schedule backwards.
    Among jobs with no remaining successor, the last job minimises
    t - d_j, i.e. maximises d_j."""
    jobs = _jobs(jobs)
    n = len(jobs)
    succ_count = [0] * n
    for j in range(n):
        for a in jobs[j]["prec"]:
            succ_count[a] += 1
    heap = [(-jobs[j]["d"], j) for j in range(n) if succ_count[j] == 0]
    heapq.heapify(heap)
    order_rev = []
    while heap:
        _, j = heapq.heappop(heap)
        order_rev.append(j)
        for a in jobs[j]["prec"]:
            succ_count[a] -= 1
            if succ_count[a] == 0:
                heapq.heappush(heap, (-jobs[a]["d"], a))
    if len(order_rev) != n:
        raise ValueError("precedence cycle")
    order = order_rev[::-1]
    segs = _segments_from_order(jobs, order)
    return _result("1|prec|Lmax", "Lawler island", True,
                   _obj_Lmax(jobs, segs), segs, order=order)


def _preemptive(jobs, mode):
    """Event simulation of SRPT (mode='srpt') or Horn/EDF (mode='horn')
    on one machine, heap of ready jobs, segments at release events."""
    n = len(jobs)
    ps = [j["p"] for j in jobs]
    rs = [j.get("r", 0) for j in jobs]
    ds = [j.get("d", INF) for j in jobs]
    rem = ps[:]
    rel = sorted(range(n), key=rs.__getitem__)
    segs, t, i, heap = [], 0, 0, []
    push, pop = heapq.heappush, heapq.heappop
    while i < n or heap:
        while i < n and rs[rel[i]] <= t:
            j = rel[i]
            push(heap, (rem[j] if mode == "srpt" else ds[j], j))
            i += 1
        if not heap:
            t = rs[rel[i]]
            continue
        _, j = pop(heap)
        nxt = rs[rel[i]] if i < n else INF
        run = rem[j] if rem[j] < nxt - t else nxt - t
        if run > 0:
            segs.append({"job": j, "machine": 0, "start": t,
                         "end": t + run})
            rem[j] -= run
            t += run
        if rem[j] > 0:
            if run <= 0:
                t = nxt
            push(heap, (rem[j] if mode == "srpt" else ds[j], j))
    return ps, ds, segs


def srpt(jobs):
    ps, ds, segs = _preemptive(jobs, "srpt")
    return _result("1|rj,prmp|sumC", "SRPT island", True,
                   sum(_completion(segs).values()), segs)


def horn_edf(jobs):
    ps, ds, segs = _preemptive(jobs, "horn")
    c = _completion(segs)
    return _result("1|rj,prmp|Lmax", "Horn/EDF island", True,
                   max((c[j] - ds[j] for j in c), default=0), segs)


def weighted_U_dp(jobs):
    """1||sum wU: EDD order + DP over total processing time (pseudo-poly)."""
    jobs = _jobs(jobs)
    order = sorted(range(len(jobs)), key=lambda j: (jobs[j]["d"], j))
    total = sum(j["p"] for j in jobs)
    if not all(float(j["p"]).is_integer() for j in jobs):
        raise ValueError("weighted-U DP needs integer processing times")
    total = int(total)
    NEG = -10**18
    dp = [NEG] * (total + 1)
    dp[0] = 0
    parent = []
    for j in order:
        p, w, d = int(jobs[j]["p"]), jobs[j]["w"], jobs[j]["d"]
        ndp = dp[:]
        take = [False] * (total + 1)
        for t in range(total - p + 1):
            if dp[t] != NEG and t + p <= d and dp[t] + w > ndp[t + p]:
                ndp[t + p] = dp[t] + w
                take[t + p] = True
        parent.append(take)
        dp = ndp
    best_t = max(range(total + 1), key=lambda t: dp[t])
    kept, t = [], best_t
    for idx in range(len(order) - 1, -1, -1):
        if parent[idx][t]:
            kept.append(order[idx])
            t -= int(jobs[order[idx]]["p"])
    kept = kept[::-1]
    late = [j for j in order if j not in set(kept)]
    full = kept + late
    segs = _segments_from_order(jobs, full)
    obj = sum(jobs[j]["w"] for j in late)
    return _result("1||sum wU", "pseudo-polynomial DP", True, obj, segs,
                   order=full, on_time=kept, operations=len(order) * total)


# ------------------------------------------------------- exact subset doors
def _subset_dp(jobs, cost_of_last, allowed=None):
    """Exact sequencing DP over subsets. cost_of_last(j, completion)."""
    n = len(jobs)
    size = 1 << n
    psum = [0] * size
    for mask in range(1, size):
        b = mask & -mask
        j = b.bit_length() - 1
        psum[mask] = psum[mask ^ b] + jobs[j]["p"]
    dp = [INF] * size
    par = [-1] * size
    dp[0] = 0
    ops = 0
    for mask in range(size):
        if dp[mask] == INF:
            continue
        for j in range(n):
            if mask >> j & 1:
                continue
            if allowed is not None and not allowed(j, mask):
                continue
            ops += 1
            nm = mask | (1 << j)
            val = dp[mask] + cost_of_last(j, psum[nm])
            if val < dp[nm]:
                dp[nm] = val
                par[nm] = j
    order, mask = [], size - 1
    while mask:
        j = par[mask]
        if j < 0:
            return None, INF, ops
        order.append(j)
        mask ^= 1 << j
    return order[::-1], dp[size - 1], ops


def weighted_tardiness(jobs, delta_max=0.01, exact_limit=18):
    jobs = _jobs(jobs)
    n = len(jobs)
    lb = max([0] + [jobs[j]["w"] * max(0, jobs[j]["p"] - jobs[j]["d"])
                    for j in range(n)] +
             [min(jobs[j]["w"] * max(0, sum(x["p"] for x in jobs) - jobs[j]["d"])
                  for j in range(n))] if n else [0])
    if n <= exact_limit:
        order, obj, ops = _subset_dp(
            jobs, lambda j, C: jobs[j]["w"] * max(0, C - jobs[j]["d"]))
        segs = _segments_from_order(jobs, order)
        return _result("1||sum wT", "exact subset DP", True, obj, segs,
                       order=order, operations=ops)
    best = None
    pavg = sum(j["p"] for j in jobs) / max(n, 1)
    for k in (0.5, 1, 2, 3, 5, 10):
        rem, t, order = set(range(n)), 0, []
        while rem:
            def idx(j):
                slack = max(jobs[j]["d"] - jobs[j]["p"] - t, 0)
                return -(jobs[j]["w"] / jobs[j]["p"]) * math.exp(
                    -slack / (k * pavg))
            j = min(rem, key=lambda x: (idx(x), x))
            order.append(j); rem.remove(j); t += jobs[j]["p"]
        segs = _segments_from_order(jobs, order)
        c = _completion(segs)
        obj = sum(jobs[j]["w"] * max(0, c[j] - jobs[j]["d"]) for j in c)
        if best is None or obj < best[0]:
            best = (obj, order, segs)
    obj, order, segs = best
    dc = (obj - lb) / obj if obj > 0 else 0.0
    return _result("1||sum wT", "ATC certificate door", obj == lb, obj, segs,
                   lower_bound=lb, delta_cert=dc, order=order,
                   censored_exact=dc > delta_max)


def prec_sumC(jobs, exact_limit=20):
    jobs = _jobs(jobs)
    n = len(jobs)
    pred_mask = [0] * n
    for j in range(n):
        for a in jobs[j]["prec"]:
            pred_mask[j] |= 1 << a
    if n <= exact_limit:
        order, obj, ops = _subset_dp(
            jobs, lambda j, C: C,
            allowed=lambda j, mask: pred_mask[j] & ~mask == 0)
        segs = _segments_from_order(jobs, order)
        return _result("1|prec|sumC", "exact ideal DP", True, obj, segs,
                       order=order, operations=ops)
    succ = [0] * n
    for j in range(n):
        for a in jobs[j]["prec"]:
            succ[a] += 1
    done, order = set(), []
    while len(order) < n:
        avail = [j for j in range(n) if j not in done
                 and all(a in done for a in jobs[j]["prec"])]
        j = min(avail, key=lambda x: (-succ[x], jobs[x]["p"], x))
        order.append(j); done.add(j)
    segs = _segments_from_order(jobs, order)
    obj = sum(s["end"] for s in segs)
    lb = spt(jobs)["objective"]
    return _result("1|prec|sumC", "list heuristic + SPT bound", obj == lb,
                   obj, segs, lower_bound=lb,
                   delta_cert=(obj - lb) / obj if obj else 0.0, order=order,
                   censored_exact=obj != lb)


def _pareto_release(jobs, objective):
    """Exact Pareto DP over subsets for 1|rj|sumC / 1|rj|Lmax."""
    n = len(jobs)
    # state: mask -> list of (time, cost, order tuple), nondominated
    states = {0: [(0, 0 if objective == "sumC" else -10**18, ())]}
    ops = 0
    for mask in range(1 << n):
        if mask not in states:
            continue
        for time, cost, order in states[mask]:
            for j in range(n):
                if mask >> j & 1:
                    continue
                ops += 1
                C = max(time, jobs[j]["r"]) + jobs[j]["p"]
                ncost = cost + C if objective == "sumC" else max(
                    cost, C - jobs[j]["d"])
                nm = mask | (1 << j)
                lst = states.setdefault(nm, [])
                if any(t0 <= C and c0 <= ncost for t0, c0, _ in lst):
                    continue
                lst[:] = [s for s in lst
                          if not (C <= s[0] and ncost <= s[1])]
                lst.append((C, ncost, order + (j,)))
    full = states[(1 << n) - 1]
    time, cost, order = min(full, key=lambda s: s[1])
    return list(order), cost, ops


def _dispatch_release(jobs, rule, idle_factor):
    n = len(jobs)
    by_r = sorted(range(n), key=lambda j: jobs[j]["r"])
    order, t, i = [], 0, 0
    ready = []      # heap by (rule, job)
    ready_p = []    # lazy heap by (p, job)
    gone = set()
    while len(order) < n:
        while i < n and jobs[by_r[i]]["r"] <= t:
            j = by_r[i]
            heapq.heappush(ready, (rule(j), j))
            heapq.heappush(ready_p, (jobs[j]["p"], j))
            i += 1
        if not ready:
            t = jobs[by_r[i]]["r"]
            continue
        if idle_factor > 0 and i < n:
            nxt = jobs[by_r[i]]["r"]
            while ready_p and ready_p[0][1] in gone:
                heapq.heappop(ready_p)
            min_p_ready = ready_p[0][0]
            arriving_min_p = jobs[by_r[i]]["p"]
            k = i
            while k < n and jobs[by_r[k]]["r"] == nxt:
                arriving_min_p = min(arriving_min_p, jobs[by_r[k]]["p"])
                k += 1
            if nxt - t < idle_factor * min_p_ready and \
                    arriving_min_p < min_p_ready:
                t = nxt
                continue
        _, j = heapq.heappop(ready)
        gone.add(j)
        order.append(j)
        t = max(t, jobs[j]["r"]) + jobs[j]["p"]
    return order


def release_cell(jobs, objective="sumC", delta_max=0.01, exact_limit=16):
    jobs = _jobs(jobs)
    n = len(jobs)
    if objective == "sumC":
        lb = srpt(jobs)["objective"]
        cell = "1|rj|sumC"
        rules = [lambda j: jobs[j]["p"], lambda j: jobs[j]["r"] + jobs[j]["p"],
                 lambda j: jobs[j]["p"] / jobs[j]["w"]]
    else:
        lb = horn_edf(jobs)["objective"]
        cell = "1|rj|Lmax"
        rules = [lambda j: jobs[j]["d"], lambda j: jobs[j]["d"] - jobs[j]["p"],
                 lambda j: jobs[j]["p"]]
    orders = []
    for rule in rules:
        for idle in (0, 0.5, 1, 2):
            orders.append(_dispatch_release(jobs, rule, idle))
    # static orders scheduled greedily
    for key in (lambda j: jobs[j]["r"] + jobs[j]["p"],
                lambda j: jobs[j]["p"], lambda j: jobs[j]["d"]):
        orders.append(sorted(range(n), key=lambda j: (key(j), j)))
    best = None
    for order in orders:
        segs = _segments_from_order(jobs, order)
        obj = (sum(_completion(segs).values()) if objective == "sumC"
               else _obj_Lmax(jobs, segs))
        if best is None or obj < best[0]:
            best = (obj, order, segs)
    obj, order, segs = best
    scale = obj if objective == "sumC" and obj > 0 else max(
        1, abs(obj) + sum(j["p"] for j in jobs))
    dc = (obj - lb) / scale if scale else 0.0
    if obj == lb:
        return _result(cell, "certificate door (preemptive bound attained)",
                       True, obj, segs, lower_bound=lb, delta_cert=0.0,
                       order=order)
    if dc <= delta_max:
        return _result(cell, "certificate door", False, obj, segs,
                       lower_bound=lb, delta_cert=dc, order=order)
    if n <= exact_limit:
        order, obj, ops = _pareto_release(jobs, objective)
        segs = _segments_from_order(jobs, order)
        return _result(cell, "exact Pareto subset DP", True, obj, segs,
                       lower_bound=lb, delta_cert=(obj - lb) / scale,
                       order=order, operations=ops)
    return _result(cell, "certificate door", False, obj, segs,
                   lower_bound=lb, delta_cert=dc, order=order,
                   censored_exact=True)


# ------------------------------------------------------------- parallel
def parallel_sumC(jobs, m):
    ps = [j["p"] for j in jobs]
    order = sorted(range(len(jobs)), key=ps.__getitem__)
    heap = [(0, i) for i in range(m)]
    heapq.heapify(heap)
    segs = []
    for j in order:
        t, i = heapq.heappop(heap)
        segs.append({"job": j, "machine": i, "start": t,
                     "end": t + ps[j]})
        heapq.heappush(heap, (t + ps[j], i))
    return _result("P||sumC", "SPT list island", True,
                   sum(s["end"] for s in segs), segs)


def parallel_prmp_Cmax(jobs, m):
    """McNaughton wrap-around, exact rational arithmetic so no epsilon
    segment spills onto an (m+1)-th machine."""
    jobs = _jobs(jobs)
    ps = [Fraction(j["p"]) if isinstance(j["p"], int)
          else Fraction(j["p"]).limit_denominator(10**9)
          for j in jobs]
    total = sum(ps, Fraction(0))
    cmax = max([total / m] + ps) if ps else Fraction(0)

    def num(x):
        return int(x) if x.denominator == 1 else float(x)

    segs, machine, t = [], 0, Fraction(0)
    for j in range(len(jobs)):
        rem = ps[j]
        while rem > 0:
            if t >= cmax:
                machine += 1
                t = Fraction(0)
            take = min(rem, cmax - t)
            segs.append({"job": j, "machine": machine,
                         "start": num(t), "end": num(t + take)})
            rem -= take
            t += take
    return _result("P|prmp|Cmax", "McNaughton island", True, num(cmax),
                   segs)


def _lpt(jobs, m):
    order = sorted(range(len(jobs)), key=lambda j: (-jobs[j]["p"], j))
    loads = [0] * m
    assign = [[] for _ in range(m)]
    for j in order:
        i = min(range(m), key=lambda x: loads[x])
        assign[i].append(j)
        loads[i] += jobs[j]["p"]
    return assign, loads


def _local_search_Cmax(jobs, assign, loads):
    m = len(assign)
    improved = True
    while improved:
        improved = False
        cur = max(loads)
        b = loads.index(cur)
        for j in list(assign[b]):
            for i in range(m):
                if i == b:
                    continue
                nl = loads[:]
                nl[b] -= jobs[j]["p"]; nl[i] += jobs[j]["p"]
                if max(nl) < cur:
                    assign[b].remove(j); assign[i].append(j)
                    loads = nl; improved = True; break
            if improved:
                break
        if improved:
            continue
        for j in list(assign[b]):
            for i in range(m):
                if i == b:
                    continue
                for k in list(assign[i]):
                    nl = loads[:]
                    nl[b] += jobs[k]["p"] - jobs[j]["p"]
                    nl[i] += jobs[j]["p"] - jobs[k]["p"]
                    if max(nl) < cur:
                        assign[b].remove(j); assign[i].remove(k)
                        assign[b].append(k); assign[i].append(j)
                        loads = nl; improved = True; break
                if improved:
                    break
            if improved:
                break
    return assign, loads


def _cmax_lb(jobs, m):
    ps = sorted((j["p"] for j in jobs), reverse=True)
    lb = max(ps[0] if ps else 0, sum(ps) / m)
    if len(ps) > m:
        lb = max(lb, ps[m - 1] + ps[m])
    if all(float(p).is_integer() for p in ps):
        lb = math.ceil(lb - 1e-9)
    return lb


def _cmax_decision(jobs, m, cap, budget):
    """Can jobs pack into m machines with load at most cap? DFS + memo."""
    ps = sorted((j["p"] for j in jobs), reverse=True)
    idx_of = {}
    order = sorted(range(len(jobs)), key=lambda j: (-jobs[j]["p"], j))
    loads = [0] * m
    assign = [[] for _ in range(m)]
    failed = set()
    nodes = [0]

    def dfs(k):
        nodes[0] += 1
        if nodes[0] > budget:
            return None
        if k == len(order):
            return True
        key = (k, tuple(sorted(loads)))
        if key in failed:
            return False
        j = order[k]
        seen = set()
        for i in range(m):
            if loads[i] in seen or loads[i] + jobs[j]["p"] > cap:
                continue
            seen.add(loads[i])
            loads[i] += jobs[j]["p"]; assign[i].append(j)
            r = dfs(k + 1)
            if r:
                return True
            loads[i] -= jobs[j]["p"]; assign[i].pop()
            if r is None:
                return None
            if loads[i] == 0:
                break
        failed.add(key)
        return False

    r = dfs(0)
    return r, assign, nodes[0]


def parallel_Cmax(jobs, m, delta_max=0.01, budget=2000000):
    jobs = _jobs(jobs)
    assign, loads = _lpt(jobs, m)
    assign, loads = _local_search_Cmax(jobs, assign, loads)
    ub, lb = max(loads), _cmax_lb(jobs, m)
    dc = (ub - lb) / ub if ub else 0.0
    exact, censored, ops = ub == lb, False, 0
    door = "LPT + local search certificate door"
    if ub > lb and dc > delta_max:
        # exact: try to pack below ub, down to lb
        cap = ub - 1 if all(float(j["p"]).is_integer() for j in jobs) else None
        while cap is not None and cap >= lb:
            r, asg, nodes = _cmax_decision(jobs, m, cap, budget - ops)
            ops += nodes
            if r is None:
                censored = True
                break
            if not r:
                exact = True
                door = "exact branch-and-bound (packing decision)"
                break
            assign, ub = asg, cap
            loads = [sum(jobs[j]["p"] for j in a) for a in assign]
            cap -= 1
            if ub == lb:
                exact = True
                door = "exact branch-and-bound (bound attained)"
                break
        else:
            if cap is not None and cap < lb:
                exact = True
    segs = []
    for i, a in enumerate(assign):
        t = 0
        for j in a:
            segs.append({"job": j, "machine": i, "start": t,
                         "end": t + jobs[j]["p"]})
            t += jobs[j]["p"]
    dc = (ub - lb) / ub if ub else 0.0
    return _result("P||Cmax", door, exact, ub, segs, lower_bound=lb,
                   delta_cert=dc, operations=ops, censored_exact=censored)


def online_list(p_list, m):
    loads = [0] * m
    assign = [[] for _ in range(m)]
    for j, p in enumerate(p_list):
        i = min(range(m), key=lambda x: loads[x])
        assign[i].append(j)
        loads[i] += p
    return max(loads), assign


def tree_unit_Cmax(jobs, m):
    """P|tree,pj=1|Cmax: Hu (intree) / critical path (outtree by reversal)."""
    jobs = _jobs(jobs)
    n = len(jobs)
    succ = [[] for _ in range(n)]
    for j in range(n):
        for a in jobs[j]["prec"]:
            succ[a].append(j)
    intree = all(len(succ[j]) <= 1 for j in range(n))
    outtree = all(len(jobs[j]["prec"]) <= 1 for j in range(n))
    if not (intree or outtree):
        raise ValueError("precedence is not a tree")
    if outtree and not intree:
        rev = [{"p": 1, "prec": succ[j]} for j in range(n)]
        r = tree_unit_Cmax(rev, m)
        T = r["objective"]
        segs = [{"job": s["job"], "machine": s["machine"],
                 "start": T - 1 - s["start"], "end": T - s["start"]}
                for s in r["schedule"]]
        return _result("P|outtree,pj=1|Cmax", "critical-path island", True,
                       T, segs)
    level = [0] * n

    def lev(j):
        if level[j]:
            return level[j]
        level[j] = 1 + (lev(succ[j][0]) if succ[j] else 0)
        return level[j]

    for j in range(n):
        lev(j)
    indeg = [len(jobs[j]["prec"]) for j in range(n)]
    heap = [(-level[j], j) for j in range(n) if indeg[j] == 0]
    heapq.heapify(heap)
    segs, t, done = [], 0, 0
    while heap:
        take = []
        while heap and len(take) < m:
            take.append(heapq.heappop(heap)[1])
        for i, j in enumerate(take):
            segs.append({"job": j, "machine": i, "start": t, "end": t + 1})
        done += len(take)
        for j in take:
            for k in succ[j]:
                indeg[k] -= 1
                if indeg[k] == 0:
                    heapq.heappush(heap, (-level[k], k))
        t += 1
    return _result("P|intree,pj=1|Cmax", "Hu island", True, t, segs)


def _hungarian(cost):
    """Min-cost assignment, n workers to N slots, n <= N. Returns slot/worker."""
    n = len(cost)
    N = len(cost[0]) if n else 0
    u = [0] * (n + 1)
    v = [0] * (N + 1)
    p = [0] * (N + 1)    # p[slot] = worker (1-based), 0 = free
    way = [0] * (N + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [INF] * (N + 1)
        used = [False] * (N + 1)
        while True:
            used[j0] = True
            i0, delta, j1 = p[j0], INF, -1
            for j in range(1, N + 1):
                if used[j]:
                    continue
                cur = cost[i0 - 1][j - 1] - u[i0] - v[j]
                if cur < minv[j]:
                    minv[j], way[j] = cur, j0
                if minv[j] < delta:
                    delta, j1 = minv[j], j
            for j in range(N + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while j0:
            p[j0] = p[way[j0]]
            j0 = way[j0]
    assign = [-1] * n
    for j in range(1, N + 1):
        if p[j]:
            assign[p[j] - 1] = j - 1
    return assign


def unrelated_sumC(matrix):
    """R||sumC by coefficient matching: slot (machine i, k-th from end)
    costs k * p[i][j]."""
    m = len(matrix)
    n = len(matrix[0]) if m else 0
    slots = [(i, k) for i in range(m) for k in range(1, n + 1)]
    cost = [[k * matrix[i][j] for (i, k) in slots] for j in range(n)]
    assign = _hungarian(cost)
    per_machine = [[] for _ in range(m)]
    for j, s in enumerate(assign):
        i, k = slots[s]
        per_machine[i].append((k, j))
    segs = []
    for i in range(m):
        t = 0
        for k, j in sorted(per_machine[i], reverse=True):
            segs.append({"job": j, "machine": i, "start": t,
                         "end": t + matrix[i][j]})
            t += matrix[i][j]
    return _result("R||sumC", "assignment island", True,
                   sum(s["end"] for s in segs), segs)


# ------------------------------------------------------------------ shops
def _flow_makespan(matrix, order):
    m = len(matrix)
    comp = [0] * m
    for j in order:
        prev = 0
        for i in range(m):
            comp[i] = max(comp[i], prev) + matrix[i][j]
            prev = comp[i]
    return comp[-1] if m else 0


def _flow_segments(matrix, order):
    m = len(matrix)
    comp = [0] * m
    segs = []
    for j in order:
        prev = 0
        for i in range(m):
            start = max(comp[i], prev)
            comp[i] = start + matrix[i][j]
            prev = comp[i]
            segs.append({"job": j, "machine": i, "start": start,
                         "end": comp[i]})
    return segs


def johnson(matrix):
    a, b = matrix[0], matrix[1]
    n = len(a)
    left = sorted([j for j in range(n) if a[j] <= b[j]], key=lambda j: a[j])
    right = sorted([j for j in range(n) if a[j] > b[j]],
                   key=lambda j: -b[j])
    order = left + right
    segs = _flow_segments(matrix, order)
    return _result("F2||Cmax", "Johnson island", True,
                   _flow_makespan(matrix, order), segs, order=order)


def _neh(matrix):
    m, n = len(matrix), len(matrix[0])
    seed = sorted(range(n), key=lambda j: -sum(matrix[i][j] for i in range(m)))
    order = []
    for j in seed:
        best = min(range(len(order) + 1),
                   key=lambda pos: _flow_makespan(
                       matrix, order[:pos] + [j] + order[pos:]))
        order.insert(best, j)
    return order


def flow_prmu(matrix, delta_max=0.01, budget=2000000):
    m, n = len(matrix), len(matrix[0])
    if m == 2:
        return johnson(matrix)
    order = _neh(matrix)
    ub = _flow_makespan(matrix, order)
    lb = 0
    for i in range(m):
        head = min(sum(matrix[k][j] for k in range(i)) for j in range(n))
        tail = min(sum(matrix[k][j] for k in range(i + 1, m))
                   for j in range(n))
        lb = max(lb, head + sum(matrix[i]) + tail)
    dc = (ub - lb) / ub if ub else 0.0
    exact, censored, ops = ub == lb, False, 0
    door = "NEH certificate door"
    if ub > lb and dc > delta_max and n <= 12:
        best = [ub, order[:]]
        seen = {}

        def dfs(prefix, comp, rem):
            nonlocal ops
            ops += 1
            if ops > budget:
                return False
            if not rem:
                if comp[-1] < best[0]:
                    best[0], best[1] = comp[-1], prefix[:]
                return True
            key = frozenset(prefix)
            for old in seen.get(key, []):
                if all(old[i] <= comp[i] for i in range(m)):
                    return True
            seen.setdefault(key, []).append(tuple(comp))
            # lower bound per machine
            for i in range(m):
                tail = min((sum(matrix[k][j] for k in range(i + 1, m))
                            for j in rem), default=0)
                if comp[i] + sum(matrix[i][j] for j in rem) + tail >= best[0]:
                    return True
            for j in sorted(rem, key=lambda x: -sum(matrix[i][x]
                                                    for i in range(m))):
                nc, prev = comp[:], 0
                for i in range(m):
                    nc[i] = max(nc[i], prev) + matrix[i][j]
                    prev = nc[i]
                if nc[-1] < best[0]:
                    if not dfs(prefix + [j], nc, rem - {j}):
                        return False
            return True

        ok = dfs([], [0] * m, set(range(n)))
        ub, order = best
        exact, censored = ok, not ok
        door = "exact permutation branch-and-bound"
        dc = (ub - lb) / ub if ub else 0.0
    segs = _flow_segments(matrix, order)
    return _result("Fm|prmu|Cmax", door, exact, ub, segs,
                   lower_bound=lb, delta_cert=dc, order=order,
                   operations=ops, censored_exact=censored)


def _matching(adj, n_left, n_right):
    match_r = [-1] * n_right

    def try_k(u, seen):
        for v in adj[u]:
            if seen[v]:
                continue
            seen[v] = True
            if match_r[v] < 0 or try_k(match_r[v], seen):
                match_r[v] = u
                return True
        return False

    for u in range(n_left):
        try_k(u, [False] * n_right)
    return match_r


def open_prmp(matrix):
    """O|prmp|Cmax, integer times: regularise the machine-job bipartite
    multigraph and edge-colour it (Gonzalez-Sahni bound attained)."""
    m, n = len(matrix), len(matrix[0])
    if not all(float(matrix[i][j]).is_integer()
               for i in range(m) for j in range(n)):
        raise ValueError("preemptive open shop door needs integer times")
    P = [[int(matrix[i][j]) for j in range(n)] for i in range(m)]
    delta = max([sum(row) for row in P] +
                [sum(P[i][j] for i in range(m)) for j in range(n)] + [0])
    N = m + n
    cnt = [[0] * N for _ in range(N)]
    for i in range(m):
        for j in range(n):
            cnt[i][j] = P[i][j]
    # dummy edges: machine -> dummy job, dummy machine -> job, dummy-dummy
    row_def = [delta - sum(cnt[i]) for i in range(N)]
    col_def = [delta - sum(cnt[i][j] for i in range(N)) for j in range(N)]
    for i in range(m):
        for j in range(n, N):
            take = min(row_def[i], col_def[j])
            cnt[i][j] += take; row_def[i] -= take; col_def[j] -= take
    for i in range(m, N):
        for j in range(n):
            take = min(row_def[i], col_def[j])
            cnt[i][j] += take; row_def[i] -= take; col_def[j] -= take
    for i in range(m, N):
        for j in range(n, N):
            take = min(row_def[i], col_def[j])
            cnt[i][j] += take; row_def[i] -= take; col_def[j] -= take
    segs = []
    for t in range(delta):
        adj = [[j for j in range(N) if cnt[i][j] > 0] for i in range(N)]
        match_r = _matching(adj, N, N)
        for j, i in enumerate(match_r):
            if i < 0:
                raise RuntimeError("edge colouring failed")
            cnt[i][j] -= 1
            if i < m and j < n:
                segs.append({"job": j, "machine": i, "start": t, "end": t + 1})
    segs.sort(key=lambda s: (s["machine"], s["job"], s["start"]))
    merged = []
    for s in segs:
        if merged and merged[-1]["job"] == s["job"] and \
                merged[-1]["machine"] == s["machine"] and \
                merged[-1]["end"] == s["start"]:
            merged[-1]["end"] = s["end"]
        else:
            merged.append(dict(s))
    return _result("O|prmp|Cmax", "edge-colouring island", True, delta,
                   merged)


def _shop_dense(matrix, rule):
    """Dense dispatch for open/job shop: idle machine takes an available
    job by rule. routes[j] = machine order for job j (open: any)."""
    m, n = len(matrix), len(matrix[0])
    remaining = [[matrix[i][j] for j in range(n)] for i in range(m)]
    job_busy_until = [0] * n
    machine_free = [0] * m
    segs = []
    left = sum(1 for i in range(m) for j in range(n) if remaining[i][j] > 0)
    t = 0
    while left:
        progressed = False
        for i in range(m):
            if machine_free[i] > t:
                continue
            cands = [j for j in range(n)
                     if remaining[i][j] > 0 and job_busy_until[j] <= t]
            if not cands:
                continue
            j = min(cands, key=lambda x: rule(i, x, remaining))
            p = remaining[i][j]
            segs.append({"job": j, "machine": i, "start": t, "end": t + p})
            remaining[i][j] = 0
            machine_free[i] = t + p
            job_busy_until[j] = t + p
            left -= 1
            progressed = True
        if not progressed:
            t = min([x for x in machine_free + job_busy_until if x > t],
                    default=t + 1)
    return segs, max((s["end"] for s in segs), default=0)


def open_shop(matrix, delta_max=0.01, budget=2000000):
    m, n = len(matrix), len(matrix[0])
    lb = max([sum(row) for row in matrix] +
             [sum(matrix[i][j] for i in range(m)) for j in range(n)] + [0])
    rules = [lambda i, j, rem: -rem[i][j],
             lambda i, j, rem: -sum(rem[k][j] for k in range(m)),
             lambda i, j, rem: rem[i][j]]
    best = None
    for rule in rules:
        segs, ub = _shop_dense(matrix, rule)
        if best is None or ub < best[0]:
            best = (ub, segs)
    ub, segs = best
    dc = (ub - lb) / ub if ub else 0.0
    if ub == lb:
        return _result("O||Cmax", "dense schedule attains the bound", True,
                       ub, segs, lower_bound=lb, delta_cert=0.0)
    if dc <= delta_max:
        return _result("O||Cmax", "dense certificate door", False, ub, segs,
                       lower_bound=lb, delta_cert=dc)
    if m * n <= 18:
        r = _shop_exact(matrix, routes=None, budget=budget)
        r["cell"] = "O||Cmax"
        r["lower_bound"] = lb
        r["delta_cert"] = (r["objective"] - lb) / r["objective"] \
            if r["objective"] else 0.0
        return r
    return _result("O||Cmax", "dense certificate door", False, ub, segs,
                   lower_bound=lb, delta_cert=dc, censored_exact=True)


def _shop_exact(matrix, routes, budget=2000000):
    """Exact serial schedule generation. routes=None: open shop (any
    machine order per job); routes[j]: fixed machine order (job shop)."""
    m, n = len(matrix), len(matrix[0])
    ops_total = [(i, j) for i in range(m) for j in range(n)
                 if matrix[i][j] > 0]
    # remaining processing per machine / per job for bounds
    best = [INF, None]
    nodes = [0]
    # incumbent: dispatch rules + seeded random serial schedules
    incumbents = []
    if routes is None:
        for rule in (lambda i, j, rem: -rem[i][j],
                     lambda i, j, rem: -sum(rem[k][j] for k in range(m)),
                     lambda i, j, rem: rem[i][j]):
            incumbents.append(_shop_dense(matrix, rule))
    else:
        for rule in ("mwr", "mor", "spt", "lpt"):
            incumbents.append(_job_dispatch(matrix, routes, rule))
    rng = random.Random(12345)
    for _ in range(400):
        incumbents.append(_random_serial(matrix, routes, rng))
    segs, ub = min(incumbents, key=lambda x: x[1])
    best = [ub, segs]
    seen = {}

    def dfs(done, stage, machine_free, job_free, segs, rem_machine, rem_job):
        nodes[0] += 1
        if nodes[0] > budget:
            return False
        if len(done) == len(ops_total):
            ub = max((s["end"] for s in segs), default=0)
            if ub < best[0]:
                best[0], best[1] = ub, list(segs)
            return True
        lb = 0
        for i in range(m):
            lb = max(lb, machine_free[i] + rem_machine[i])
        for j in range(n):
            lb = max(lb, job_free[j] + rem_job[j])
        if lb >= best[0]:
            return True
        # dominance: same progress state reached with no-later free times
        key = done if routes is None else stage
        vec = tuple(machine_free) + tuple(job_free)
        frontier = seen.setdefault(key, [])
        for old in frontier:
            if all(old[k] <= vec[k] for k in range(len(vec))):
                return True
        frontier[:] = [old for old in frontier
                       if not all(vec[k] <= old[k] for k in range(len(vec)))]
        frontier.append(vec)
        if routes is None:
            cands = [(i, j) for (i, j) in ops_total if (i, j) not in done]
        else:
            cands = [(routes[j][stage[j]], j) for j in range(n)
                     if stage[j] < len(routes[j])]
        cands.sort(key=lambda ij: (max(machine_free[ij[0]], job_free[ij[1]]),
                                   -matrix[ij[0]][ij[1]]))
        for i, j in cands:
            start = max(machine_free[i], job_free[j])
            end = start + matrix[i][j]
            mf, jf = machine_free[:], job_free[:]
            mf[i] = end; jf[j] = end
            rm, rj = rem_machine[:], rem_job[:]
            rm[i] -= matrix[i][j]; rj[j] -= matrix[i][j]
            segs.append({"job": j, "machine": i, "start": start, "end": end})
            nstage = stage
            if routes is not None:
                lst = list(stage); lst[j] += 1; nstage = tuple(lst)
            ok = dfs(done | {(i, j)}, nstage, mf, jf, segs, rm, rj)
            segs.pop()
            if not ok:
                return False
        return True

    rem_machine = [sum(matrix[i]) for i in range(m)]
    rem_job = [sum(matrix[i][j] for i in range(m)) for j in range(n)]
    ok = dfs(frozenset(), tuple([0] * n), [0] * m, [0] * n, [],
             rem_machine, rem_job)
    return _result("J||Cmax", "exact serial-schedule search", ok, best[0],
                   best[1], operations=nodes[0], censored_exact=not ok)


def _job_dispatch(matrix, routes, rule="mwr"):
    m, n = len(matrix), len(matrix[0])
    stage = [0] * n
    machine_free = [0] * m
    job_free = [0] * n
    segs = []
    left = sum(len(r) for r in routes)
    while left:
        cands = []
        for j in range(n):
            if stage[j] < len(routes[j]):
                i = routes[j][stage[j]]
                start = max(machine_free[i], job_free[j])
                rem_work = sum(matrix[routes[j][k]][j]
                               for k in range(stage[j], len(routes[j])))
                rem_ops = len(routes[j]) - stage[j]
                if rule == "mwr":
                    key = (start, -rem_work, j)
                elif rule == "mor":
                    key = (start, -rem_ops, j)
                elif rule == "spt":
                    key = (start, matrix[i][j], j)
                else:
                    key = (start, -matrix[i][j], j)
                cands.append((key, j))
        _, j = min(cands)
        i = routes[j][stage[j]]
        start = max(machine_free[i], job_free[j])
        end = start + matrix[i][j]
        segs.append({"job": j, "machine": i, "start": start, "end": end})
        machine_free[i] = end
        job_free[j] = end
        stage[j] += 1
        left -= 1
    return segs, max((s["end"] for s in segs), default=0)


def _random_serial(matrix, routes, rng):
    m, n = len(matrix), len(matrix[0])
    machine_free = [0] * m
    job_free = [0] * n
    segs = []
    if routes is None:
        ops = [(i, j) for i in range(m) for j in range(n) if matrix[i][j] > 0]
        rng.shuffle(ops)
        order = ops
    else:
        stage = [0] * n
        order = []
        left = sum(len(r) for r in routes)
        while left:
            heads = [j for j in range(n) if stage[j] < len(routes[j])]
            j = rng.choice(heads)
            order.append((routes[j][stage[j]], j))
            stage[j] += 1
            left -= 1
    for i, j in order:
        start = max(machine_free[i], job_free[j])
        end = start + matrix[i][j]
        segs.append({"job": j, "machine": i, "start": start, "end": end})
        machine_free[i] = end
        job_free[j] = end
    return segs, max((s["end"] for s in segs), default=0)


def job_shop(matrix, routes, delta_max=0.01, budget=2000000):
    m, n = len(matrix), len(matrix[0])
    lb = max([sum(matrix[i]) for i in range(m)] +
             [sum(matrix[i][j] for i in range(m)) for j in range(n)] + [0])
    segs, ub = _job_dispatch(matrix, routes)
    dc = (ub - lb) / ub if ub else 0.0
    if ub == lb:
        return _result("J||Cmax", "dispatch attains the bound", True, ub,
                       segs, lower_bound=lb, delta_cert=0.0)
    if dc <= delta_max:
        return _result("J||Cmax", "dispatch certificate door", False, ub,
                       segs, lower_bound=lb, delta_cert=dc)
    total_ops = sum(len(r) for r in routes)
    if total_ops <= 24:
        r = _shop_exact(matrix, routes=routes, budget=budget)
        r["lower_bound"] = lb
        r["delta_cert"] = (r["objective"] - lb) / r["objective"] \
            if r["objective"] else 0.0
        return r
    return _result("J||Cmax", "dispatch certificate door", False, ub, segs,
                   lower_bound=lb, delta_cert=dc, censored_exact=True)


# -------------------------------------------------------------- intervals
def weighted_intervals(intervals):
    """Max-weight subset of non-overlapping fixed intervals (start,end,w)."""
    iv = sorted(range(len(intervals)),
                key=lambda j: (intervals[j][1], intervals[j][0]))
    ends = [intervals[j][1] for j in iv]
    import bisect
    dp = [0] * (len(iv) + 1)
    take = [False] * len(iv)
    for k, j in enumerate(iv):
        s, e, w = intervals[j]
        p = bisect.bisect_right(ends, s, 0, k)
        if dp[p] + w > dp[k]:
            dp[k + 1] = dp[p] + w
            take[k] = True
        else:
            dp[k + 1] = dp[k]
    chosen, k = [], len(iv)
    while k > 0:
        j = iv[k - 1]
        s, e, w = intervals[j]
        p = bisect.bisect_right(ends, s, 0, k - 1)
        if take[k - 1] and dp[k] == dp[p] + w:
            chosen.append(j)
            k = p
        else:
            k -= 1
    chosen = chosen[::-1]
    segs = [{"job": j, "machine": 0, "start": intervals[j][0],
             "end": intervals[j][1]} for j in chosen]
    return _result("interval|weighted|max weight", "DP island", True,
                   dp[len(iv)], segs, chosen=chosen)


def interval_partitioning(intervals):
    order = sorted(range(len(intervals)),
                   key=lambda j: (intervals[j][0], intervals[j][1]))
    heap = []  # (end, machine)
    segs = []
    machines = 0
    for j in order:
        s, e = intervals[j][0], intervals[j][1]
        if heap and heap[0][0] <= s:
            _, i = heapq.heappop(heap)
        else:
            i = machines
            machines += 1
        heapq.heappush(heap, (e, i))
        segs.append({"job": j, "machine": i, "start": s, "end": e})
    return _result("interval||min machines", "greedy island", True,
                   machines, segs)


# ------------------------------------------------- classification / archive
MAP = {
    ("1", "", "sumC"): ("polynomial", "SPT"),
    ("1", "", "sum wC"): ("polynomial", "WSPT"),
    ("1", "", "Lmax"): ("polynomial", "EDD"),
    ("1", "", "sumU"): ("polynomial", "Moore-Hodgson"),
    ("1", "", "sum wU"): ("NP-hard ordinary", "pseudo-polynomial DP"),
    ("1", "", "sumT"): ("NP-hard ordinary", "subset DP / Lawler DP"),
    ("1", "", "sum wT"): ("NP-hard strong", "subset DP + ATC certificate"),
    ("1", "prec", "Lmax"): ("polynomial", "Lawler"),
    ("1", "prec", "sumC"): ("NP-hard", "ideal DP + list certificate"),
    ("1", "prec", "sum wC"): ("NP-hard; 2-approx hardness conditional, "
                               "open under P!=NP", "ideal DP + certificate"),
    ("1", "rj,prmp", "sumC"): ("polynomial", "SRPT"),
    ("1", "rj,prmp", "Lmax"): ("polynomial", "Horn/EDF"),
    ("1", "rj", "sumC"): ("NP-hard strong",
                           "SRPT-bound certificate + Pareto DP"),
    ("1", "rj", "Lmax"): ("NP-hard strong",
                           "preemptive-bound certificate + Pareto DP"),
    ("1", "rj", "sum wC"): ("NP-hard strong", "certificate + exact search"),
    ("P", "", "sumC"): ("polynomial", "SPT list"),
    ("P", "prmp", "Cmax"): ("polynomial", "McNaughton"),
    ("P", "", "Cmax"): ("NP-hard strong (m in input); PTAS exists",
                         "LPT certificate + exact packing"),
    ("P", "prec", "Cmax"): ("NP-hard strong; approximation ratio open "
                            "(list 2-1/m is the standing door)",
                            "list certificate + exact search"),
    ("P", "prec,pj=1", "Cmax"): ("NP-hard (m in input); polynomial for "
                                 "fixed m", "list certificate + exact"),
    ("P", "tree,pj=1", "Cmax"): ("polynomial", "Hu / critical path"),
    ("P", "", "sum wC"): ("NP-hard", "certificate + exact search"),
    ("R", "", "sumC"): ("polynomial", "assignment (Hungarian)"),
    ("R", "", "Cmax"): ("NP-hard strong", "certificate + exact search"),
    ("Q", "", "Cmax"): ("NP-hard strong", "certificate + exact search"),
    ("F2", "", "Cmax"): ("polynomial", "Johnson"),
    ("Fm", "prmu", "Cmax"): ("NP-hard strong (m>=3)",
                             "NEH certificate + exact B&B"),
    ("O2", "", "Cmax"): ("polynomial (Gonzalez-Sahni: bound attained)",
                         "dense certificate + exact door"),
    ("O3", "", "Cmax"): ("NP-hard ordinary; strong NP-hardness open",
                         "dense certificate + exact door"),
    ("O", "prmp", "Cmax"): ("polynomial", "edge colouring"),
    ("J2", "", "Cmax"): ("polynomial", "Jackson"),
    ("Jm", "", "Cmax"): ("NP-hard strong (m>=3)",
                         "dispatch certificate + exact search"),
}


def classify(alpha, beta, gamma):
    key = (alpha, beta, gamma)
    if key in MAP:
        status, door = MAP[key]
        return {"cell": f"{alpha}|{beta}|{gamma}", "status": status,
                "door": door, "in_map": True}
    return {"cell": f"{alpha}|{beta}|{gamma}", "status": "not in map",
            "door": "named next step: add the cell with its status",
            "in_map": False}


class Archive:
    """Exact recognition: a solved instance returns under relabelling."""

    def __init__(self):
        self.store = {}

    @staticmethod
    def fingerprint(cell, jobs):
        tuples = sorted((j.get("p"), j.get("w", 1), j.get("r", 0),
                         j.get("d", None)) for j in jobs)
        raw = json.dumps([cell, tuples], default=str, sort_keys=True)
        return hashlib.sha256(raw.encode()).hexdigest()

    def put(self, cell, jobs, result):
        self.store[self.fingerprint(cell, jobs)] = result["objective"]

    def get(self, cell, jobs):
        return self.store.get(self.fingerprint(cell, jobs))


def count_optimal_spt(jobs):
    jobs = _jobs(jobs)
    from collections import Counter
    total = 1
    for c in Counter(j["p"] for j in jobs).values():
        total *= math.factorial(c)
    return total


def count_linear_extensions(jobs):
    jobs = _jobs(jobs)
    n = len(jobs)
    pred = [0] * n
    for j in range(n):
        for a in jobs[j]["prec"]:
            pred[j] |= 1 << a
    dp = [0] * (1 << n)
    dp[0] = 1
    for mask in range(1 << n):
        if not dp[mask]:
            continue
        for j in range(n):
            if not mask >> j & 1 and pred[j] & ~mask == 0:
                dp[mask | (1 << j)] += dp[mask]
    return dp[(1 << n) - 1]


# ------------------------------------------------------------------ router
def solve(cell, instance):
    jobs = instance.get("jobs", [])
    m = instance.get("machines", 1)
    dm = instance.get("delta_max", 0.01)
    budget = instance.get("budget", 2000000)
    matrix = instance.get("matrix")
    if cell == "1||sumC":
        return spt(jobs)
    if cell == "1||sum wC":
        return wspt(jobs)
    if cell == "1||Lmax":
        return edd(jobs)
    if cell == "1||sumU":
        return moore_hodgson(jobs)
    if cell == "1|prec|Lmax":
        return lawler_fmax(jobs)
    if cell == "1|rj,prmp|sumC":
        return srpt(jobs)
    if cell == "1|rj,prmp|Lmax":
        return horn_edf(jobs)
    if cell == "1||sum wU":
        return weighted_U_dp(jobs)
    if cell == "1||sum wT":
        return weighted_tardiness(jobs, dm)
    if cell == "1|rj|sumC":
        return release_cell(jobs, "sumC", dm)
    if cell == "1|rj|Lmax":
        return release_cell(jobs, "Lmax", dm)
    if cell == "1|prec|sumC":
        return prec_sumC(jobs)
    if cell == "P||sumC":
        return parallel_sumC(jobs, m)
    if cell == "P|prmp|Cmax":
        return parallel_prmp_Cmax(jobs, m)
    if cell == "P||Cmax":
        return parallel_Cmax(jobs, m, dm, budget)
    if cell in ("P|intree,pj=1|Cmax", "P|outtree,pj=1|Cmax"):
        return tree_unit_Cmax(jobs, m)
    if cell == "R||sumC":
        return unrelated_sumC(matrix)
    if cell == "F2||Cmax":
        return johnson(matrix)
    if cell == "Fm|prmu|Cmax":
        return flow_prmu(matrix, dm, budget)
    if cell == "O|prmp|Cmax":
        return open_prmp(matrix)
    if cell == "O||Cmax":
        return open_shop(matrix, dm, budget)
    if cell == "J||Cmax":
        return job_shop(matrix, instance["routes"], dm, budget)
    if cell == "interval|weighted":
        return weighted_intervals(instance["intervals"])
    if cell == "interval|partition":
        return interval_partitioning(instance["intervals"])
    raise ValueError(f"cell not in map: {cell}")


if __name__ == "__main__":
    demo = [{"p": 3, "w": 2, "d": 5}, {"p": 2, "w": 1, "d": 4},
            {"p": 4, "w": 3, "d": 9}, {"p": 1, "w": 1, "d": 3}]
    for cell in ("1||sumC", "1||sum wC", "1||Lmax", "1||sumU",
                 "1||sum wT"):
        r = solve(cell, {"jobs": demo})
        print(cell, r["door"], "objective", r["objective"],
              "exact", r["exact"])
    r = solve("P||Cmax", {"jobs": demo, "machines": 2})
    print("P||Cmax", r["door"], "objective", r["objective"],
          "delta_cert", round(r["delta_cert"], 4))
    print(classify("P", "prec", "Cmax"))
