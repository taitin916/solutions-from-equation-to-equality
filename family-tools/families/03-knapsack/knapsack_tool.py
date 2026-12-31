#!/usr/bin/env python3
"""One working tool for the 0/1 knapsack family: any weights, values, capacity.

Returns a chosen set, its value, a guaranteed upper bound, the certified
deficiency delta_cert = (UB - achieved) / UB, the door used, the operation
count, and the closure-map coordinates of the instance.

Doors, cheapest certificate first:
  1. certificate -- greedy in density order + best single + 1-swap, certified
     by the LP (fractional knapsack) upper bound. If delta_cert <= delta_max
     the instance is already closed; no exact door is opened.
  2. DP by capacity   predicted cost n*(C+1)   cell updates
  3. DP by value      predicted cost n*(V+1)   cell updates
  4. meet-in-the-middle, 2^ceil(n/2) generated subsets
  5. branch-and-bound in density order with LP bound, predicted nodes
     2^(core/2) (heuristic, measured in the witness grid), node budget.

If no exact door fits the operation budget, branch-and-bound runs to the
budget to tighten the upper bound; the result is marked censored when the
final delta_cert still exceeds delta_max. The certificate never lies:
achieved <= OPT <= UB always (LP relaxation / open-node bounds).

Stdlib only. Items are (weight, value) positive integers; capacity >= 0.
"""
import bisect
import json
import math
import sys


def _validate(items, capacity):
    if capacity < 0:
        raise ValueError("capacity must be >= 0")
    out = []
    for i, (w, v) in enumerate(items):
        if int(w) != w or int(v) != v or w <= 0 or v <= 0:
            raise ValueError(f"item {i}: weight and value must be positive integers")
        out.append((i, int(w), int(v)))
    return out


def _density_order(items):
    """items: list of (orig_index, w, v). Density desc, value desc on ties."""
    return sorted(items, key=lambda t: (-t[2] / t[1], -t[2], t[0]))


def _lp(order, capacity):
    """Fractional-knapsack upper bound. Returns (bound, break_position)."""
    cap, bound = capacity, 0.0
    for pos, (_, w, v) in enumerate(order):
        if w <= cap:
            cap -= w
            bound += v
        else:
            bound += v * cap / w
            return bound, pos
    return bound, len(order)


def _greedy(order, capacity):
    """Density greedy + best single + 1-swap improvement.
    Returns (value, chosen_orig_indices_set, ops)."""
    chosen, cap, val, ops = set(), capacity, 0, 0
    for idx, w, v in order:
        ops += 1
        if w <= cap:
            chosen.add(idx)
            cap -= w
            val += v
    feasible = [(v, idx) for idx, w, v in order if w <= capacity]
    if feasible:
        bv, bidx = max(feasible)
        if bv > val:
            chosen, val = {bidx}, bv
            cap = capacity - dict((i, w) for i, w, v in order)[bidx]
    if len(order) <= 2000:  # 1-swap passes; skipped for very large n
        by_idx = {i: (w, v) for i, w, v in order}
        improved = True
        passes = 0
        while improved and passes < 20:
            improved, passes = False, passes + 1
            for idx, w, v in order:  # add anything that now fits
                ops += 1
                if idx not in chosen and w <= cap:
                    chosen.add(idx)
                    cap -= w
                    val += v
                    improved = True
            for idx, w, v in order:  # best 1-for-1 swap
                if idx in chosen:
                    continue
                for cidx in list(chosen):
                    ops += 1
                    cw, cv = by_idx[cidx]
                    if v > cv and w - cw <= cap:
                        chosen.discard(cidx)
                        chosen.add(idx)
                        cap += cw - w
                        val += v - cv
                        improved = True
                        break
    return val, chosen, ops


def _core_size(order, capacity, lp_bound, incumbent):
    """Items that could still flip: |v - d_break*w| <= LP gap.
    Outside the core, the LP bound argument fixes the item's status."""
    bound, bpos = _lp(order, capacity)
    if bpos >= len(order):
        return 0
    _, bw, bv = order[bpos]
    d_break = bv / bw
    gap = lp_bound - incumbent
    return sum(1 for _, w, v in order if abs(v - d_break * w) <= gap)


def _dp_capacity(items, capacity):
    """Exact DP by capacity with reconstruction. Returns (value, chosen, ops)."""
    dp = [0] * (capacity + 1)
    take = []
    ops = 0
    for _, w, v in items:
        row = bytearray(capacity + 1)
        if w <= capacity:
            ops += capacity - w + 1
            for c in range(capacity, w - 1, -1):
                nv = dp[c - w] + v
                if nv > dp[c]:
                    dp[c] = nv
                    row[c] = 1
        take.append(row)
    chosen, c = set(), capacity
    for i in range(len(items) - 1, -1, -1):
        if take[i][c]:
            chosen.add(items[i][0])
            c -= items[i][1]
    return dp[capacity], chosen, ops


def _dp_value(items, capacity):
    """Exact DP by value (min weight per value). Returns (value, chosen, ops)."""
    total_v = sum(v for _, _, v in items)
    INF = capacity + sum(w for _, w, _ in items) + 1
    dp = [INF] * (total_v + 1)
    dp[0] = 0
    take = []
    ops = 0
    for _, w, v in items:
        row = bytearray(total_v + 1)
        ops += total_v - v + 1
        for x in range(total_v, v - 1, -1):
            nw = dp[x - v] + w
            if nw < dp[x]:
                dp[x] = nw
                row[x] = 1
        take.append(row)
    best = max(x for x in range(total_v + 1) if dp[x] <= capacity)
    chosen, x = set(), best
    for i in range(len(items) - 1, -1, -1):
        if take[i][x]:
            chosen.add(items[i][0])
            x -= items[i][2]
    return best, chosen, ops


def _mitm(items, capacity):
    """Exact meet-in-the-middle with Pareto pruning. (value, chosen, ops)."""
    n1 = len(items) // 2
    left, right = items[:n1], items[n1:]

    def subsets(part):
        out = [(0, 0, 0)]
        for j, (_, w, v) in enumerate(part):
            out += [(sw + w, sv + v, m | (1 << j)) for sw, sv, m in out]
        return out

    subs_r = [(w, v, m) for w, v, m in subsets(right) if w <= capacity]
    subs_r.sort(key=lambda t: (t[0], -t[1]))
    pareto, best_v = [], -1
    for w, v, m in subs_r:
        if v > best_v:
            pareto.append((w, v, m))
            best_v = v
    weights = [w for w, _, _ in pareto]
    best = (0, 0, 0)  # value, left mask, right mask
    subs_l = subsets(left)
    for w, v, m in subs_l:
        if w > capacity:
            continue
        k = bisect.bisect_right(weights, capacity - w) - 1
        if k >= 0 and v + pareto[k][1] > best[0]:
            best = (v + pareto[k][1], m, pareto[k][2])
    chosen = set()
    for j, (idx, _, _) in enumerate(left):
        if best[1] >> j & 1:
            chosen.add(idx)
    for j, (idx, _, _) in enumerate(right):
        if best[2] >> j & 1:
            chosen.add(idx)
    return best[0], chosen, len(subs_l) + 2 ** len(right)


def _bnb(order, capacity, incumbent, incumbent_chosen, node_budget):
    """Branch-and-bound in density order, LP bound, iterative DFS.
    Returns (value, chosen, nodes, upper_bound, finished)."""
    n = len(order)
    ws = [w for _, w, _ in order]
    vs = [v for _, _, v in order]
    pw, pv = [0] * (n + 1), [0] * (n + 1)
    for i in range(n):
        pw[i + 1] = pw[i] + ws[i]
        pv[i + 1] = pv[i] + vs[i]

    def bound(i, cap, val):
        # fractional fill from i with cap remaining, via prefix sums
        target = pw[i] + cap
        j = bisect.bisect_right(pw, target, i, n + 1) - 1
        b = val + (pv[j] - pv[i])
        if j < n:
            rem = cap - (pw[j] - pw[i])
            b += vs[j] * rem / ws[j]
        return b

    best, best_dec = incumbent, None
    decision = [0] * n
    nodes = 0
    stack = [(0, capacity, 0, 0)]  # i, cap_left, value, phase
    finished = True
    while stack:
        i, cap, val, phase = stack.pop()
        if phase == 1:  # exclude branch of item i
            decision[i] = 0
            stack.append((i + 1, cap, val, 0))
            continue
        nodes += 1
        if nodes > node_budget:
            finished = False
            stack.append((i, cap, val, 0))
            break
        if math.floor(bound(i, cap, val) + 1e-9) <= best:
            continue
        if i == n or pw[n] - pw[i] <= cap:
            total = val + (pv[n] - pv[i]) if i < n else val
            if total > best:
                best = total
                best_dec = decision[:i] + [1] * (n - i)
            continue
        stack.append((i, cap, val, 1))
        if ws[i] <= cap:
            decision[i] = 1
            stack.append((i + 1, cap - ws[i], val + vs[i], 0))
    if finished:
        ub = float(best)
    else:
        ub = float(best)
        for i, cap, val, phase in stack:
            b = bound(i, cap, val) if phase == 0 else bound(i + 1, cap, val)
            ub = max(ub, b)
    if best_dec is None:
        chosen = set(incumbent_chosen)
    else:
        chosen = {order[i][0] for i in range(n) if best_dec[i]}
    return best, chosen, nodes, ub, finished


def _corr(items):
    n = len(items)
    if n < 2:
        return 0.0
    mw = sum(w for _, w, _ in items) / n
    mv = sum(v for _, _, v in items) / n
    cov = sum((w - mw) * (v - mv) for _, w, v in items)
    sw = math.sqrt(sum((w - mw) ** 2 for _, w, _ in items))
    sv = math.sqrt(sum((v - mv) ** 2 for _, _, v in items))
    return cov / (sw * sv) if sw and sv else 0.0


def solve(items, capacity, delta_max=0.01, budget=5_000_000):
    """Solve one knapsack instance. items: [(weight, value), ...]."""
    all_items = _validate(items, capacity)
    usable = [t for t in all_items if t[1] <= capacity]
    order = _density_order(usable)
    n = len(usable)
    total_w = sum(w for _, w, _ in usable)
    total_v = sum(v for _, _, v in usable)
    lp_bound, _ = _lp(order, capacity)
    greedy_val, greedy_chosen, ops = _greedy(order, capacity)
    core = _core_size(order, capacity, lp_bound, greedy_val)
    predicted = {
        "dp_capacity": n * (capacity + 1),
        "dp_value": n * (total_v + 1),
        "mitm": 2 ** ((n + 1) // 2),
        "bnb": min(2 ** (core / 2), 1e18),
    }
    coords = {
        "n": n,
        "capacity": capacity,
        "total_weight": total_w,
        "total_value": total_v,
        "capacity_fraction": capacity / total_w if total_w else 0.0,
        "weight_value_corr": _corr(usable),
        "core_size": core,
        "lp_bound": lp_bound,
        "lp_gap_rel": (lp_bound - greedy_val) / lp_bound if lp_bound else 0.0,
        "predicted_costs": {k: float(v) for k, v in predicted.items()},
    }

    def result(value, chosen, ub, door, exact, spent):
        delta_cert = (ub - value) / ub if ub > 0 else 0.0
        return {
            "value": value,
            "chosen": sorted(chosen),
            "chosen_weight": sum(dict((i, w) for i, w, v in all_items)[i]
                                 for i in chosen),
            "upper_bound": ub,
            "delta_cert": delta_cert,
            "delta_max": delta_max,
            "door": door,
            "exact": exact,
            "censored": delta_cert > delta_max,
            "ops": spent,
            "budget": budget,
            "coordinates": coords,
        }

    if lp_bound == 0 or (lp_bound - greedy_val) / lp_bound <= delta_max:
        exact = greedy_val >= math.floor(lp_bound + 1e-9)
        return result(greedy_val, greedy_chosen,
                      float(greedy_val) if exact else lp_bound,
                      "certificate", exact, ops)

    spent = ops
    best_val, best_chosen, ub = greedy_val, greedy_chosen, lp_bound
    tried_bnb = False
    for door in sorted(predicted, key=lambda d: predicted[d]):
        if predicted[door] > budget - spent:
            continue
        if door == "dp_capacity":
            val, chosen, used = _dp_capacity(usable, capacity)
        elif door == "dp_value":
            val, chosen, used = _dp_value(usable, capacity)
        elif door == "mitm":
            val, chosen, used = _mitm(usable, capacity)
        else:
            tried_bnb = True
            val, chosen, used, bnb_ub, finished = _bnb(
                order, capacity, best_val, best_chosen, budget - spent)
            spent += used
            if val > best_val:
                best_val, best_chosen = val, chosen
            ub = min(ub, bnb_ub)
            if finished:
                return result(best_val, best_chosen, float(best_val),
                              "bnb", True, spent)
            continue
        spent += used
        return result(val, chosen, float(val), door, True, spent)

    if not tried_bnb and budget - spent > 0:
        val, chosen, used, bnb_ub, finished = _bnb(
            order, capacity, best_val, best_chosen, budget - spent)
        spent += used
        if val > best_val:
            best_val, best_chosen = val, chosen
        ub = min(ub, bnb_ub)
        if finished:
            return result(best_val, best_chosen, float(best_val),
                          "bnb", True, spent)
    return result(best_val, best_chosen, ub, "bnb-censored", False, spent)


def analyze(items, capacity, delta_max=0.01, budget=5_000_000):
    return solve(items, capacity, delta_max=delta_max, budget=budget)


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--capacity", type=int, required=True)
    p.add_argument("--items", required=True,
                   help="comma-separated weight:value pairs, e.g. 3:4,5:7,2:3")
    p.add_argument("--delta-max", type=float, default=0.01)
    p.add_argument("--budget", type=int, default=5_000_000)
    a = p.parse_args()
    parsed = [tuple(int(x) for x in pair.split(":")) for pair in a.items.split(",")]
    print(json.dumps(solve(parsed, a.capacity, a.delta_max, a.budget), indent=1))
