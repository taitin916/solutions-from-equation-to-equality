#!/usr/bin/env python3
"""Number partitioning family -- one working tool.

Given positive numbers, split them into two groups whose sums are as
close as possible.  The tool reads the instance first (its closure-map
coordinates), tries a certificate door (Karmarkar-Karp differencing,
greedy, local search, certified against a proved lower bound), and only
opens an exact door when the certificate does not already close the
question at the declared delta_max:

  certificate   KK differencing + LPT greedy + flip/swap local search,
                certified by lower_bound() (congruence / gcd / dominance)
  dp            bitset subset-sum DP, predicted cost n * (total/64)
  mitm          meet in the middle, predicted cost 2^ceil(n/2)
  bnb           branch and bound, largest first, node cap

delta_cert = (difference - lower_bound) / total.  It is zero exactly
when the answer is proved optimal by the bound, and it never understates
the true deficiency (difference - optimum) / total.

The rest of the family is in the same file: exact counting of optimal
partitions, enumeration, k-way partitioning (makespan), preassigned
signs, a trimming FPTAS with an additive guarantee, and a decision form.

Integers and Fractions are exact.  Floats are converted exactly as
binary fractions; scale decimal data to integers before calling if the
denominators would explode.
"""
import argparse
import bisect
import heapq
import json
import math
import random
from fractions import Fraction
from math import gcd


# ---------------------------------------------------------------- input

def _to_integers(numbers):
    """Return (ints, scale) with ints = numbers * scale, exactly."""
    vals = list(numbers)
    if not vals:
        raise ValueError("need at least one number")
    fracs = []
    for v in vals:
        if isinstance(v, bool):
            raise ValueError("booleans are not numbers here")
        if isinstance(v, int):
            fracs.append(Fraction(v))
        elif isinstance(v, Fraction):
            fracs.append(v)
        elif isinstance(v, float):
            fracs.append(Fraction(v))
        else:
            raise ValueError(f"unsupported type {type(v).__name__}")
    if any(f < 0 for f in fracs):
        raise ValueError("partition numbers must be nonnegative; "
                         "take absolute values first if signs are free")
    scale = 1
    for f in fracs:
        scale = scale * f.denominator // gcd(scale, f.denominator)
        if scale.bit_length() > 4096:
            raise ValueError("denominators too large; scale the data "
                             "to integers before calling")
    return [int(f * scale) for f in fracs], scale


def _unscale(x, scale):
    """Exact value of x / scale: int when divisible, else Fraction.
    Never a float, so huge integers keep every digit."""
    if x % scale == 0:
        return x // scale
    return Fraction(x, scale)


# ------------------------------------------------------- map coordinates

def lower_bound(a):
    """Proved lower bound on the optimal difference D for integers a.

    D = total - 2 * subset, subset a multiple of g = gcd(a), so
    D is congruent to total modulo 2g; the smallest nonnegative such
    value bounds D.  Dominance: if the largest number exceeds the sum
    of the rest, D is at least that excess, rounded up to the same
    congruence class.  Both are exact statements, not estimates.
    """
    total = sum(a)
    g = 0
    for x in a:
        g = gcd(g, x)
    if g == 0:
        return 0
    r = total % (2 * g)
    lb = r
    excess = 2 * max(a) - total
    if excess > lb:
        # smallest value >= excess congruent to r modulo 2g
        k = -(-(excess - r) // (2 * g))
        lb = r + k * 2 * g
    return lb


def coordinates(a):
    """Closure-map coordinates of an integer instance."""
    n = len(a)
    total = sum(a)
    mx = max(a) if a else 0
    bits = mx.bit_length()
    # Expected number of perfect sign assignments for uniform numbers
    # of this bit length, local-CLT form; log2 of it.  Near zero is
    # the phase-transition ridge for the uniform family.
    if n > 0 and bits > 0:
        exp_log2 = n - bits + 0.5 * math.log2(12.0 / (math.pi * n))
    else:
        exp_log2 = float(n)
    g = 0
    for x in a:
        g = gcd(g, x)
    return {
        "n": n,
        "total": total,
        "max": mx,
        "bits": bits,
        "kappa_bits_per_number": bits / n if n else 0.0,
        "expected_log2_perfect_uniform": exp_log2,
        "gcd": g,
        "dominance_ratio": (2 * mx - total) / total if total else 0.0,
        "lower_bound": lower_bound(a),
        "dp_predicted_ops": n * (total // 64 + 1),
        "mitm_predicted_ops": 1 << ((n + 1) // 2),
    }


# ------------------------------------------------------------- heuristic

def _kk_signs(a):
    """Karmarkar-Karp differencing; returns signs (+1/-1 per index)."""
    # heap of (residue, tiebreak, tree); tree is an index (leaf) or
    # (left, right) meaning signs(left) - signs(right).
    heap = [(x, i, i) for i, x in enumerate(a)]
    heapq.heapify(heap)
    counter = len(a)
    while len(heap) > 1:
        x, _, tx = heapq.heappop(heap)
        y, _, ty = heapq.heappop(heap)
        # x <= y (heap order); residue y - x, signs ty - tx
        heapq.heappush(heap, (y - x, counter, (ty, tx)))
        counter += 1
    signs = [1] * len(a)
    stack = [(heap[0][2], 1)]
    while stack:
        tree, mult = stack.pop()
        if isinstance(tree, int):
            signs[tree] = mult
        else:
            left, right = tree
            stack.append((left, mult))
            stack.append((right, -mult))
    return signs


def _greedy_signs(a):
    order = sorted(range(len(a)), key=lambda i: -a[i])
    sums = [0, 0]
    signs = [1] * len(a)
    for i in order:
        side = 0 if sums[0] <= sums[1] else 1
        signs[i] = 1 if side == 0 else -1
        sums[side] += a[i]
    return signs


def _local_improve(a, signs, max_rounds=200):
    """Best flip or swap until none improves |signed sum|."""
    signs = list(signs)
    s = sum(sg * x for sg, x in zip(signs, a))
    ops = 0
    for _ in range(max_rounds):
        if s == 0:
            break
        best_s, best_move = s, None
        for i, x in enumerate(a):
            cand = s - 2 * signs[i] * x
            ops += 1
            if abs(cand) < abs(best_s):
                best_s, best_move = cand, (i, None)
        plus = [i for i in range(len(a)) if signs[i] > 0]
        minus = [i for i in range(len(a)) if signs[i] < 0]
        for i in plus:
            for j in minus:
                cand = s - 2 * a[i] + 2 * a[j]
                ops += 1
                if abs(cand) < abs(best_s):
                    best_s, best_move = cand, (i, j)
        if best_move is None:
            break
        i, j = best_move
        signs[i] = -signs[i]
        if j is not None:
            signs[j] = -signs[j]
        s = best_s
    return signs, abs(s), ops


def heuristic(a, seed=0, anneal_iters=0):
    """KK + greedy, each locally improved; optional deterministic
    annealing when the certificate has not closed.  Returns
    (signs, difference, ops)."""
    best = None
    ops = 0
    for start in (_kk_signs(a), _greedy_signs(a)):
        signs, d, o = _local_improve(a, start)
        ops += o + len(a)
        if best is None or d < best[1]:
            best = (signs, d)
    signs, d = best
    if anneal_iters and d > lower_bound(a):
        rng = random.Random(seed)
        cur = list(signs)
        s = sum(sg * x for sg, x in zip(cur, a))
        total = sum(a) or 1
        for it in range(anneal_iters):
            frac = it / anneal_iters
            temp = total * 0.02 * (0.0001 ** frac)
            i = rng.randrange(len(a))
            cand = s - 2 * cur[i] * a[i]
            if abs(cand) <= abs(s) or rng.random() < math.exp(
                    -(abs(cand) - abs(s)) / max(temp, 1e-12)):
                cur[i] = -cur[i]
                s = cand
                if abs(s) < d:
                    signs, d = list(cur), abs(s)
                    if d == lower_bound(a):
                        break
            ops += 1
        signs, d2, o = _local_improve(a, signs)
        ops += o
        d = min(d, d2)
    return signs, d, ops


# ------------------------------------------------------------ exact doors

def dp_exact(a):
    """Bitset subset-sum DP.  Returns (signs, difference, ops)."""
    total = sum(a)
    reachable = 1  # bit s set iff some subset sums to s
    layers = [reachable]
    for x in a:
        reachable |= reachable << x
        layers.append(reachable)
    target = total // 2
    while target > 0 and not (reachable >> target) & 1:
        target -= 1
    signs = [-1] * len(a)
    t = target
    for i in range(len(a) - 1, -1, -1):
        if t >= a[i] and (layers[i] >> (t - a[i])) & 1:
            signs[i] = 1
            t -= a[i]
    return signs, total - 2 * target, len(a) * (total // 64 + 1)


def _subset_sums(a):
    sums, masks = [0], [0]
    for i, x in enumerate(a):
        bit = 1 << i
        sums = sums + [s + x for s in sums]
        masks = masks + [m | bit for m in masks]
    return sums, masks


def _mask_from_index(index, length):
    """Subset mask for an enumeration index built by doubling:
    item i sits at bit i of the index, so the index is the mask."""
    return index


def mitm_exact(a):
    """Meet in the middle.  Returns (signs, difference, ops).

    Uses numpy vectorization when it is available and every subset
    sum fits in int64; otherwise a stdlib path with sum and mask
    packed into one sorted integer key.  Same algorithm, same
    result, either way.
    """
    n = len(a)
    half = n // 2
    left, right = a[:half], a[half:]
    total = sum(a)
    target = total // 2
    best_sum = best_l = best_r = None
    if total < (1 << 62):
        try:
            import numpy as np
        except ImportError:
            np = None
        if np is not None:
            def sums_np(xs):
                s = np.zeros(1, dtype=np.int64)
                for x in xs:
                    s = np.concatenate([s, s + np.int64(x)])
                return s
            l_sums = sums_np(left)
            r_sums = sums_np(right)
            order = np.argsort(r_sums)
            r_sorted = r_sums[order]
            idx = np.searchsorted(r_sorted, target - l_sums,
                                  side="right") - 1
            cand = np.where(idx >= 0,
                            l_sums + r_sorted[np.maximum(idx, 0)], -1)
            bi = int(np.argmax(cand))
            best_sum = int(cand[bi])
            best_l = _mask_from_index(bi, half)
            best_r = _mask_from_index(int(order[idx[bi]]), n - half)
    if best_sum is None:
        r_sums, r_masks = _subset_sums(right)
        r_len = n - half
        keys = sorted((s << r_len) | m for s, m in zip(r_sums, r_masks))
        r_sorted = [k >> r_len for k in keys]
        l_sums, l_masks = _subset_sums(left)
        best_sum, best_l, best_r = -1, 0, 0
        bisect_right = bisect.bisect_right
        mask_bits = (1 << r_len) - 1
        for s, m in zip(l_sums, l_masks):
            want = target - s
            if want < 0:
                continue
            idx = bisect_right(r_sorted, want) - 1
            if idx >= 0 and s + r_sorted[idx] > best_sum:
                best_sum = s + r_sorted[idx]
                best_l, best_r = m, keys[idx] & mask_bits
    signs = [-1] * n
    for i in range(half):
        if (best_l >> i) & 1:
            signs[i] = 1
    for j in range(n - half):
        if (best_r >> j) & 1:
            signs[half + j] = 1
    return signs, total - 2 * best_sum, 1 << ((n + 1) // 2)


def bnb_exact(a, node_cap=300_000, incumbent=None):
    """Branch and bound, largest first, first sign fixed.

    Returns (signs, difference, nodes, completed).  When the node cap
    is hit, completed is False and the difference is the best found
    (the incumbent if nothing better was reached): censored, not exact.
    """
    order = sorted(range(len(a)), key=lambda i: -a[i])
    b = [a[i] for i in order]
    n = len(b)
    suffix = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        suffix[i] = suffix[i + 1] + b[i]
    total = suffix[0]
    g = 0
    for x in b:
        g = gcd(g, x)
    r = total % (2 * g) if g else 0
    if incumbent is None:
        _, best_d, _ = heuristic(a)
        best_signs_b = None
    else:
        best_d, best_signs_b = incumbent
        # incumbent signs are in original order; map to b order
        best_signs_b = [best_signs_b[order[i]] for i in range(n)]
    nodes = 0
    completed = True
    signs_b = [1] * n
    seen = set()

    def dfs(i, d):
        nonlocal best_d, best_signs_b, nodes, completed
        if not completed:
            return
        nodes += 1
        if nodes > node_cap:
            completed = False
            return
        if i == n:
            if abs(d) < best_d:
                best_d = abs(d)
                best_signs_b = list(signs_b)
            return
        # lower bound on final |D| from here, rounded to congruence
        lb = abs(d) - suffix[i]
        if lb < r:
            lb = r
        elif g:
            k = -(-(lb - r) // (2 * g))
            lb = r + k * 2 * g
        if lb >= best_d:
            return
        key = (i, abs(d))
        if key in seen:
            return
        seen.add(key)
        x = b[i]
        # branch that reduces |d| first
        first = 1 if d <= 0 else -1
        for sg in (first, -first):
            signs_b[i] = sg
            dfs(i + 1, d + sg * x)
            if not completed:
                return

    if n:
        signs_b[0] = 1
        dfs(1, b[0])
    if best_signs_b is None:
        signs, d, _ = heuristic(a)
        return signs, d, nodes, completed
    signs = [1] * n
    for i, idx in enumerate(order):
        signs[idx] = best_signs_b[i]
    return signs, best_d, nodes, completed


# ------------------------------------------------------------------ solve

def solve(numbers, delta_max=0.01, budget_ops=5_000_000,
          bnb_node_cap=300_000, exact=False, seed=0):
    """Solve one partition instance; see module docstring for doors."""
    a, scale = _to_integers(numbers)
    coords = coordinates(a)
    total, lb = coords["total"], coords["lower_bound"]
    signs, d, ops = heuristic(a, seed=seed)
    door, proven, censored = "certificate", d == lb, False
    delta_cert = (d - lb) / total if total else 0.0
    if not proven and (exact or delta_cert > delta_max):
        # one annealing pass before paying for an exact door
        s2, d2, o2 = heuristic(a, seed=seed, anneal_iters=20_000)
        ops += o2
        if d2 < d:
            signs, d = s2, d2
            proven = d == lb
            delta_cert = (d - lb) / total if total else 0.0
    if not proven and (exact or delta_cert > delta_max):
        dp_cost = coords["dp_predicted_ops"]
        mitm_cost = coords["mitm_predicted_ops"]
        exact_doors = []
        if dp_cost <= budget_ops:
            exact_doors.append((dp_cost, "dp"))
        if mitm_cost <= budget_ops:
            exact_doors.append((mitm_cost, "mitm"))
        if exact_doors:
            exact_doors.sort()
            door = exact_doors[0][1]
            if door == "dp":
                signs, d, o = dp_exact(a)
            else:
                signs, d, o = mitm_exact(a)
            ops += o
            proven = True
        else:
            door = "bnb"
            s2, d2, nodes, completed = bnb_exact(
                a, node_cap=bnb_node_cap, incumbent=(d, signs))
            ops += nodes
            if d2 <= d:
                signs, d = s2, d2
            proven = completed or d == lb
            censored = not proven
        delta_cert = (d - lb) / total if total else 0.0
        if exact and not proven:
            censored = True
    plus = [i for i, sg in enumerate(signs) if sg > 0]
    minus = [i for i, sg in enumerate(signs) if sg < 0]
    return {
        "signs": signs,
        "plus": plus,
        "minus": minus,
        "sum_plus": _unscale(sum(a[i] for i in plus), scale),
        "sum_minus": _unscale(sum(a[i] for i in minus), scale),
        "difference": _unscale(d, scale),
        "lower_bound": _unscale(lb, scale),
        "delta_cert": delta_cert,
        "exact": proven,
        "censored": censored,
        "door": door,
        "ops": ops,
        "coordinates": coords,
    }


def verify(numbers, result):
    """Independent check of a solve() result.  Returns True/False.

    Recomputes the sums from the signs, and checks the claimed lower
    bound is the proved bound and does not exceed the difference.
    A corrupted bound (raised past the difference) fails here.
    """
    a, scale = _to_integers(numbers)
    signs = result["signs"]
    if len(signs) != len(a) or any(sg not in (1, -1) for sg in signs):
        return False

    def scaled(value):
        v = Fraction(value) * scale
        return int(v) if v.denominator == 1 else None

    d = abs(sum(sg * x for sg, x in zip(signs, a)))
    if d != scaled(result["difference"]):
        return False
    if "sum_plus" in result and "sum_minus" in result:
        plus = sum(x for sg, x in zip(signs, a) if sg > 0)
        minus = sum(x for sg, x in zip(signs, a) if sg < 0)
        if plus != scaled(result["sum_plus"]):
            return False
        if minus != scaled(result["sum_minus"]):
            return False
    lb = lower_bound(a)
    if scaled(result["lower_bound"]) != lb:
        return False
    if lb > d:
        return False
    total = sum(a)
    if total and abs(result["delta_cert"] - (d - lb) / total) > 1e-12:
        return False
    if result.get("exact") and result.get("censored"):
        return False
    return True


# ------------------------------------------- rest of the family, same tool

def count_optimal(numbers, budget_ops=5_000_000):
    """Exact number of unordered optimal partitions.

    Returns None when neither exact door fits the budget (censored
    count, stated as such rather than estimated).
    """
    a, _ = _to_integers(numbers)
    res = solve(a, exact=True, budget_ops=budget_ops)
    if not res["exact"]:
        return None
    total = sum(a)
    d = round(res["difference"])
    low = (total - d) // 2
    coords = coordinates(a)
    zeros = sum(1 for x in a if x == 0)
    nz = [x for x in a if x > 0]
    if coords["dp_predicted_ops"] <= budget_ops:
        counts = [0] * (total + 1)
        counts[0] = 1
        for x in nz:
            for s in range(total - x, -1, -1):
                counts[s + x] += counts[s]
        subsets = counts[low]
    elif coords["mitm_predicted_ops"] <= budget_ops:
        half = len(nz) // 2
        r_sums, _ = _subset_sums(nz[half:])
        r_sums.sort()
        l_sums, _ = _subset_sums(nz[:half])
        subsets = 0
        for s in l_sums:
            want = low - s
            subsets += (bisect.bisect_right(r_sums, want)
                        - bisect.bisect_left(r_sums, want))
    else:
        return None
    if d == 0:
        # complement of a half-sum subset is another half-sum subset;
        # unordered partitions count each pair once.  Zeros are free:
        # each zero doubles assignments but not unordered splits of
        # the nonzero part; count zero placements separately below.
        partitions = subsets // 2 if subsets else 0
        if not nz:
            partitions = 1
        return partitions * (2 ** zeros) if nz else 1
    # subsets summing to `low` are exactly the lighter sides
    return subsets * (2 ** zeros)


def enumerate_optimal(numbers, k=10, budget_ops=5_000_000):
    """Up to k optimal sign assignments, first sign fixed to +1 so
    mirror images are not repeated.  Empty list if exactness is
    censored inside the budget."""
    a, _ = _to_integers(numbers)
    res = solve(a, exact=True, budget_ops=budget_ops)
    if not res["exact"]:
        return []
    d_opt = round(res["difference"])
    order = sorted(range(len(a)), key=lambda i: -a[i])
    b = [a[i] for i in order]
    suffix = [0] * (len(b) + 1)
    for i in range(len(b) - 1, -1, -1):
        suffix[i] = suffix[i + 1] + b[i]
    out, signs_b = [], [1] * len(b)

    def dfs(i, d):
        if len(out) >= k:
            return
        if i == len(b):
            if abs(d) == d_opt:
                signs = [1] * len(b)
                for pos, idx in enumerate(order):
                    signs[idx] = signs_b[pos]
                out.append(signs)
            return
        # final |D| lies in [|d|-suffix, |d|+suffix] with fixed parity
        if abs(d) - suffix[i] > d_opt or abs(d) + suffix[i] < d_opt:
            return
        for sg in (1, -1):
            signs_b[i] = sg
            dfs(i + 1, d + sg * b[i])
            if len(out) >= k:
                return

    if b:
        signs_b[0] = 1
        dfs(1, b[0])
    else:
        out.append([])
    return out


def k_way(numbers, k, node_cap=300_000):
    """Partition into k groups minimizing the largest group sum
    (makespan).  LPT + local search, certified against
    max(largest, ceil(total/k)); exact branch and bound when the
    certificate does not close and the node cap allows."""
    a, scale = _to_integers(numbers)
    if k < 1:
        raise ValueError("k must be at least 1")
    order = sorted(range(len(a)), key=lambda i: -a[i])
    bins = [[] for _ in range(k)]
    loads = [0] * k
    for i in order:
        j = min(range(k), key=lambda t: loads[t])
        bins[j].append(i)
        loads[j] += a[i]
    # local search: move or swap out of the heaviest bin
    improved = True
    while improved:
        improved = False
        heavy = max(range(k), key=lambda t: loads[t])
        best = (max(loads), None)
        for i in list(bins[heavy]):
            for j in range(k):
                if j == heavy:
                    continue
                cand = list(loads)
                cand[heavy] -= a[i]
                cand[j] += a[i]
                if max(cand) < best[0]:
                    best = (max(cand), ("move", i, j))
                for t in bins[j]:
                    cand2 = list(loads)
                    cand2[heavy] += a[t] - a[i]
                    cand2[j] += a[i] - a[t]
                    if max(cand2) < best[0]:
                        best = (max(cand2), ("swap", i, j, t))
        if best[1] is not None:
            move = best[1]
            if move[0] == "move":
                _, i, j = move
                bins[heavy].remove(i)
                bins[j].append(i)
                loads[heavy] -= a[i]
                loads[j] += a[i]
            else:
                _, i, j, t = move
                bins[heavy].remove(i)
                bins[j].remove(t)
                bins[heavy].append(t)
                bins[j].append(i)
                loads[heavy] += a[t] - a[i]
                loads[j] += a[i] - a[t]
            improved = True
    total = sum(a)
    lb = max(max(a) if a else 0, -(-total // k))
    makespan = max(loads) if loads else 0
    proven = makespan == lb
    censored = False
    nodes = 0
    if not proven and k > 1:
        # exact B&B in descending order, empty-bin symmetry broken
        b = [a[i] for i in order]
        best_loads = list(loads)
        best_bins = [list(x) for x in bins]
        cur_loads = [0] * k
        cur_bins = [[] for _ in range(k)]
        state = {"nodes": 0, "completed": True}

        def dfs(i):
            nonlocal makespan, best_loads, best_bins
            if not state["completed"]:
                return
            state["nodes"] += 1
            if state["nodes"] > node_cap:
                state["completed"] = False
                return
            if i == len(b):
                if max(cur_loads) < makespan:
                    makespan = max(cur_loads)
                    best_loads = list(cur_loads)
                    best_bins = [list(x) for x in cur_bins]
                return
            if max(cur_loads) >= makespan:
                return
            tried_loads = set()
            tried_empty = False
            for j in sorted(range(k), key=lambda t: cur_loads[t]):
                if cur_loads[j] == 0:
                    # empty bins are interchangeable with each other,
                    # never with a nonempty bin
                    if tried_empty:
                        continue
                    tried_empty = True
                elif cur_loads[j] in tried_loads:
                    continue
                tried_loads.add(cur_loads[j])
                if cur_loads[j] + b[i] >= makespan and cur_loads[j] > 0:
                    continue
                cur_loads[j] += b[i]
                cur_bins[j].append(order[i])
                dfs(i + 1)
                cur_bins[j].pop()
                cur_loads[j] -= b[i]
                if not state["completed"]:
                    return

        dfs(0)
        nodes = state["nodes"]
        bins, loads = best_bins, best_loads
        proven = state["completed"] or makespan == lb
        censored = not proven
    return {
        "bins": bins,
        "loads": [_unscale(x, scale) for x in loads],
        "makespan": _unscale(makespan, scale),
        "lower_bound": _unscale(lb, scale),
        "delta_cert": (makespan - lb) / lb if lb else 0.0,
        "exact": proven,
        "censored": censored,
        "nodes": nodes,
    }


def preassigned(numbers, fixed, **kw):
    """Partition with some signs fixed: fixed maps index -> +1/-1.

    Reduction: the fixed part contributes an offset; a dummy number
    equal to |offset| carrying the offset's own sign turns the rest
    into an ordinary partition of the augmented instance, whose
    signed sum is exactly offset + signed rest.
    """
    a, scale = _to_integers(numbers)
    fixed = {int(i): (1 if s > 0 else -1) for i, s in fixed.items()}
    offset = sum(fixed[i] * a[i] for i in fixed)
    rest_idx = [i for i in range(len(a)) if i not in fixed]
    if not rest_idx:
        signs = [fixed[i] for i in range(len(a))]
        d = abs(offset)
        return {"signs": signs, "difference": _unscale(d, scale), "exact": True,
                "censored": False, "door": "preassigned-trivial"}
    augmented = [a[i] for i in rest_idx] + [abs(offset)]
    res = solve(augmented, **kw)
    signs_aug = list(res["signs"])
    if offset != 0 and signs_aug[-1] != (1 if offset > 0 else -1):
        signs_aug = [-s for s in signs_aug]
    signs = [0] * len(a)
    for i, s in fixed.items():
        signs[i] = s
    for pos, i in enumerate(rest_idx):
        signs[i] = signs_aug[pos]
    d = abs(sum(s * x for s, x in zip(signs, a)))
    return {"signs": signs, "difference": _unscale(d, scale),
            "exact": res["exact"], "censored": res["censored"],
            "door": "preassigned+" + res["door"]}


def approx_partition(numbers, eps):
    """Trimming FPTAS.  Guarantee: difference at most
    optimum + eps * total (additive), from the subset-sum trimming
    scheme with trim width eps * total / (2n)."""
    a, scale = _to_integers(numbers)
    if eps <= 0:
        raise ValueError("eps must be positive")
    total = sum(a)
    target = total // 2
    width = max(1.0, eps * total / (2 * len(a)))
    # stage dicts: reachable trimmed sum -> (previous sum, index or -1)
    stages = [{0: None}]
    cur = {0: None}
    for i, x in enumerate(a):
        merged = dict(cur)
        for s in cur:
            ns = s + x
            if ns <= target and ns not in merged:
                merged[ns] = (s, i)
        trimmed = {}
        last = None
        for s in sorted(merged):
            if last is None or s - last > width:
                trimmed[s] = merged[s]
                last = s
        # keep the largest sum even if trimmed away above
        top = max(merged)
        if top not in trimmed:
            trimmed[top] = merged[top]
        stages.append(trimmed)
        cur = trimmed
    best = max(cur)
    signs = [-1] * len(a)
    s = best
    for i in range(len(a), 0, -1):
        entry = stages[i].get(s)
        if entry is None:
            # s was carried from the previous stage unchanged
            continue
        prev, idx = entry
        if idx == i - 1:
            signs[idx] = 1
            s = prev
    d = total - 2 * sum(x for x, sg in zip(a, signs) if sg > 0)
    return {"signs": signs, "difference": _unscale(abs(d), scale),
            "eps": eps, "additive_guarantee": eps * total / scale,
            "states": sum(len(st) for st in stages)}


def decision(numbers, max_difference, **kw):
    """Can the difference be brought to at most max_difference?
    Returns (answer or None if censored, result)."""
    res = solve(numbers, exact=True, **kw)
    if res["difference"] <= max_difference:
        return True, res
    if res["lower_bound"] > max_difference:
        return False, res
    if res["exact"]:
        return False, res
    return None, res


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("numbers", nargs="+", type=int)
    ap.add_argument("--exact", action="store_true")
    ap.add_argument("--delta-max", type=float, default=0.01)
    ap.add_argument("--k", type=int, default=None,
                    help="k-way partition instead of two-way")
    ap.add_argument("--count", action="store_true",
                    help="also count optimal partitions exactly")
    args = ap.parse_args()
    if args.k:
        out = k_way(args.numbers, args.k)
    else:
        out = solve(args.numbers, delta_max=args.delta_max,
                    exact=args.exact)
        if args.count:
            out["optimal_partitions"] = count_optimal(args.numbers)
    print(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    main()
