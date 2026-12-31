#!/usr/bin/env python3
"""ILP family tool: LP, binary ILP, general integer and MILP, exact.

One tool for the whole family.  It classifies the instance first
(structure decides the route), routes polynomial islands to their
cheap doors (LP simplex, totally-unimodular LP, knapsack DP /
meet-in-the-middle, Hungarian assignment), and solves the rest
exactly by branch-and-bound over exact rational LP relaxations,
with presolve bound-tightening, binary probing, cover cuts and
rounding / feasibility-pump heuristics.  Every answer carries its
certificate: the primal point (re-checkable exactly), the bound
beside it and the gap; LP answers carry duals, LP infeasibility
carries a Farkas ray.

Model format (dict):
    {
      "sense": "min" | "max",            # default "min"
      "c": [objective coefficients],
      "A": [[row], ...], "senses": ["<="|">="|"=", ...], "b": [...],
      "lb": [lower bounds or None for -inf],   # default 0
      "ub": [upper bounds or None for +inf],   # default None
      "integrality": ["continuous"|"integer"|"binary", ...],
    }
Numbers may be int, float (read through its decimal string, so
0.1 means exactly 1/10), str ("3/7", "0.125") or Fraction.  All
verdicts are exact rational arithmetic; there is no tolerance.

Standard library only.
"""
import heapq
from array import array
import itertools
import json
import math
import random
import sys
import time
from fractions import Fraction

F = Fraction


def frac(v):
    if isinstance(v, Fraction):
        return v
    if isinstance(v, bool):
        return F(int(v))
    if isinstance(v, int):
        return F(v)
    if isinstance(v, float):
        return F(str(v))
    if isinstance(v, str):
        return F(v.strip())
    raise TypeError(f"not a number: {v!r}")


def normalize(model):
    c = [frac(v) for v in model["c"]]
    n = len(c)
    A = [[frac(v) for v in row] for row in model.get("A", [])]
    senses = list(model.get("senses", ["<="] * len(A)))
    b = [frac(v) for v in model.get("b", [])]
    if not (len(A) == len(senses) == len(b)):
        raise ValueError("A, senses and b must have the same length")
    for row in A:
        if len(row) != n:
            raise ValueError("every row of A must have len(c) entries")
    if "lb" in model and model["lb"] is not None:
        lb = [None if v is None else frac(v) for v in model["lb"]]
    else:
        lb = [F(0)] * n
    if "ub" in model and model["ub"] is not None:
        ub = [None if v is None else frac(v) for v in model["ub"]]
    else:
        ub = [None] * n
    integ_raw = model.get("integrality") or ["continuous"] * n
    integ = []
    for t in integ_raw:
        t = str(t).lower()
        if t in ("continuous", "c", "real"):
            integ.append("C")
        elif t in ("integer", "i", "int"):
            integ.append("I")
        elif t in ("binary", "b", "bool"):
            integ.append("B")
        else:
            raise ValueError(f"unknown integrality {t!r}")
    for j in range(n):
        if integ[j] == "B":
            lb[j] = F(0) if lb[j] is None else max(lb[j], F(0))
            ub[j] = F(1) if ub[j] is None else min(ub[j], F(1))
        if integ[j] in ("I", "B"):
            if lb[j] is not None:
                lb[j] = F(math.ceil(lb[j]))
            if ub[j] is not None:
                ub[j] = F(math.floor(ub[j]))
    sense = str(model.get("sense", "min")).lower()
    if sense not in ("min", "max"):
        raise ValueError("sense must be 'min' or 'max'")
    return {"sense": sense, "c": c, "A": A, "senses": senses, "b": b,
            "lb": lb, "ub": ub, "integrality": integ, "n": n, "m": len(A)}


def _copy(m, **kw):
    out = dict(m)
    out.update(kw)
    out["n"] = len(out["c"])
    out["m"] = len(out["A"])
    return out


def objective(m, x):
    return sum((m["c"][j] * x[j] for j in range(m["n"])), F(0))


def check_solution(model, x):
    """Exact primal check. Returns (ok, reasons)."""
    m = normalize(model) if "n" not in model else model
    reasons = []
    if len(x) != m["n"]:
        return False, ["wrong length"]
    x = [frac(v) for v in x]
    for j in range(m["n"]):
        if m["lb"][j] is not None and x[j] < m["lb"][j]:
            reasons.append(f"x[{j}] below lower bound")
        if m["ub"][j] is not None and x[j] > m["ub"][j]:
            reasons.append(f"x[{j}] above upper bound")
        if m["integrality"][j] in ("I", "B") and x[j].denominator != 1:
            reasons.append(f"x[{j}] not integer")
    for i in range(m["m"]):
        lhs = sum((m["A"][i][j] * x[j] for j in range(m["n"])), F(0))
        s, bi = m["senses"][i], m["b"][i]
        if s == "<=" and lhs > bi:
            reasons.append(f"row {i} violated: {lhs} > {bi}")
        elif s == ">=" and lhs < bi:
            reasons.append(f"row {i} violated: {lhs} < {bi}")
        elif s == "=" and lhs != bi:
            reasons.append(f"row {i} violated: {lhs} != {bi}")
    return (not reasons), reasons


# ---------------------------------------------------------------- LP core

def standard_form(m):
    """Internal minimization in standard form  min g.y  s.t. M y = d, y >= 0.

    Returns dict with M, d, g, const (internal objective = g.y + const),
    the x-from-y mapping, and row metadata.  Row meta entries are
    (kind, index, alpha): kind 'constraint' or 'bound', alpha = +1/-1
    the sign flip applied to make the right-hand side nonnegative.
    """
    n = m["n"]
    cmin = m["c"] if m["sense"] == "min" else [-v for v in m["c"]]
    shift = [F(0)] * n
    ymap = []          # per x_j: list of (y_index, coeff)
    ny = 0
    for j in range(n):
        lb, ub = m["lb"][j], m["ub"][j]
        if lb is not None:
            shift[j] = lb
            ymap.append([(ny, F(1))])
            ny += 1
        elif ub is not None:
            shift[j] = ub
            ymap.append([(ny, F(-1))])
            ny += 1
        else:
            ymap.append([(ny, F(1)), (ny + 1, F(-1))])
            ny += 2
    g = [F(0)] * ny
    const = F(0)
    for j in range(n):
        const += cmin[j] * shift[j]
        for (yi, cf) in ymap[j]:
            g[yi] += cmin[j] * cf
    rows = []          # (coeffs over y, sense, rhs, kind, index)
    for i in range(m["m"]):
        coeff = [F(0)] * ny
        rhs = m["b"][i]
        for j in range(n):
            a = m["A"][i][j]
            if a:
                rhs -= a * shift[j]
                for (yi, cf) in ymap[j]:
                    coeff[yi] += a * cf
        rows.append((coeff, m["senses"][i], rhs, "constraint", i))
    for j in range(n):
        lb, ub = m["lb"][j], m["ub"][j]
        if lb is not None and ub is not None:
            coeff = [F(0)] * ny
            coeff[ymap[j][0][0]] = F(1)
            rows.append((coeff, "<=", ub - lb, "bound", j))
    M, d, meta, basis0 = [], [], [], []
    nslack = sum(1 for r in rows if r[1] in ("<=", ">="))
    N = ny + nslack
    sidx = ny
    for (coeff, sense, rhs, kind, idx) in rows:
        alpha = F(1)
        if rhs < 0:
            alpha = F(-1)
            coeff = [-v for v in coeff]
            rhs = -rhs
            sense = {"<=": ">=", ">=": "<=", "=": "="}[sense]
        row = coeff + [F(0)] * nslack
        if sense == "<=":
            row[sidx] = F(1)
            basis0.append(sidx)
            sidx += 1
        elif sense == ">=":
            row[sidx] = F(-1)
            basis0.append(None)      # needs an artificial
            sidx += 1
        else:
            basis0.append(None)
        M.append(row)
        d.append(rhs)
        meta.append((kind, idx, alpha))
    return {"M": M, "d": d, "g": g + [F(0)] * nslack, "const": const,
            "shift": shift, "ymap": ymap, "ny": ny, "N": N,
            "meta": meta, "basis0": basis0}


def check_dual(model, x, duals):
    """Algebraic LP optimality certificate check. Returns (ok, reasons).

    duals are shadow prices: d(objective)/d(b_i).  Signs, reduced-cost
    bound signs and complementary slackness together certify optimality
    by weak duality; nothing here trusts the solver.
    """
    m = normalize(model) if "n" not in model else model
    ok, reasons = check_solution(_copy(m, integrality=["C"] * m["n"]), x)
    x = [frac(v) for v in x]
    duals = [frac(v) for v in duals]
    if len(duals) != m["m"]:
        return False, reasons + ["wrong number of duals"]
    sgn = F(1) if m["sense"] == "min" else F(-1)
    for i in range(m["m"]):
        lhs = sum((m["A"][i][j] * x[j] for j in range(m["n"])), F(0))
        if duals[i] * (lhs - m["b"][i]) != 0:
            reasons.append(f"complementary slackness fails on row {i}")
        # min: <= row shadow <= 0, >= row shadow >= 0; max: reversed
        if m["senses"][i] == "<=" and sgn * duals[i] > 0:
            reasons.append(f"dual sign wrong on row {i}")
        if m["senses"][i] == ">=" and sgn * duals[i] < 0:
            reasons.append(f"dual sign wrong on row {i}")
    for j in range(m["n"]):
        rcj = m["c"][j] - sum((duals[i] * m["A"][i][j]
                                for i in range(m["m"])), F(0))
        at_lb = m["lb"][j] is not None and x[j] == m["lb"][j]
        at_ub = m["ub"][j] is not None and x[j] == m["ub"][j]
        if at_lb and at_ub:
            pass
        elif at_lb and sgn * rcj < 0:
            reasons.append(f"reduced cost sign wrong at lower bound x[{j}]")
        elif at_ub and sgn * rcj > 0:
            reasons.append(f"reduced cost sign wrong at upper bound x[{j}]")
        elif not at_lb and not at_ub and rcj != 0:
            reasons.append(f"reduced cost nonzero for interior x[{j}]")
    return (not reasons), reasons


def check_farkas(model, pi):
    """Check a Farkas ray for the standard form: pi.M <= 0, pi.d > 0."""
    m = normalize(model) if "n" not in model else model
    sf = standard_form(m)
    pi = [frac(v) for v in pi]
    if len(pi) != len(sf["M"]):
        return False, ["wrong length"]
    reasons = []
    nz = [i for i in range(len(pi)) if pi[i]]
    for j in range(sf["N"]):
        s = sum((pi[i] * sf["M"][i][j] for i in nz if sf["M"][i][j]), F(0))
        if s > 0:
            reasons.append(f"pi.M[{j}] = {s} > 0")
    pd = sum((pi[i] * sf["d"][i] for i in nz), F(0))
    if pd <= 0:
        reasons.append(f"pi.d = {pd} <= 0")
    return (not reasons), reasons


# ---------------------------------------------------------------- presolve

def _tighten(m, lb, ub, max_iter=200):
    """Bound tightening to a fixed point. Returns (lb, ub, info)."""
    lb, ub = lb[:], ub[:]
    redundant = []
    for _ in range(max_iter):
        changed = False
        for j in range(m["n"]):
            if lb[j] is not None and ub[j] is not None and lb[j] > ub[j]:
                return lb, ub, {"infeasible": True, "redundant": redundant}
        for i in range(m["m"]):
            row, sense, bi = m["A"][i], m["senses"][i], m["b"][i]
            cmin = [None] * m["n"]
            cmax = [None] * m["n"]
            amin = amax = F(0)
            n_amin_inf = n_amax_inf = 0
            for j in range(m["n"]):
                a = row[j]
                if not a:
                    cmin[j] = cmax[j] = F(0)
                    continue
                lo = a * lb[j] if lb[j] is not None else None
                hi = a * ub[j] if ub[j] is not None else None
                cmin[j] = lo if a > 0 else hi
                cmax[j] = hi if a > 0 else lo
                if cmin[j] is None:
                    n_amin_inf += 1
                else:
                    amin += cmin[j]
                if cmax[j] is None:
                    n_amax_inf += 1
                else:
                    amax += cmax[j]
            amin_fin = n_amin_inf == 0
            amax_fin = n_amax_inf == 0
            if sense in ("<=", "=") and amin_fin and amin > bi:
                return lb, ub, {"infeasible": True, "redundant": redundant}
            if sense in (">=", "=") and amax_fin and amax < bi:
                return lb, ub, {"infeasible": True, "redundant": redundant}
            if sense == "<=" and amax_fin and amax <= bi and i not in redundant:
                redundant.append(i)
            if sense == ">=" and amin_fin and amin >= bi and i not in redundant:
                redundant.append(i)
            for j in range(m["n"]):
                a = row[j]
                if not a:
                    continue
                # activity of the others, from the row totals
                omin_fin = n_amin_inf - (1 if cmin[j] is None else 0) == 0
                omax_fin = n_amax_inf - (1 if cmax[j] is None else 0) == 0
                omin = amin - cmin[j] if omin_fin and cmin[j] is not None else amin
                omax = amax - cmax[j] if omax_fin and cmax[j] is not None else amax
                candidates = []     # (new_ub, new_lb)
                if sense in ("<=", "=") and omin_fin:
                    v = (bi - omin) / a
                    candidates.append((v, None) if a > 0 else (None, v))
                if sense in (">=", "=") and omax_fin:
                    v = (bi - omax) / a
                    candidates.append((None, v) if a > 0 else (v, None))
                for (new_ub, new_lb) in candidates:
                    if new_ub is not None:
                        v = new_ub
                        if m["integrality"][j] in ("I", "B"):
                            v = F(math.floor(v))
                        if ub[j] is None or v < ub[j]:
                            ub[j] = v
                            changed = True
                    if new_lb is not None:
                        v = new_lb
                        if m["integrality"][j] in ("I", "B"):
                            v = F(math.ceil(v))
                        if lb[j] is None or v > lb[j]:
                            lb[j] = v
                            changed = True
                if lb[j] is not None and ub[j] is not None and lb[j] > ub[j]:
                    return lb, ub, {"infeasible": True,
                                    "redundant": redundant}
        if not changed:
            break
    return lb, ub, {"infeasible": False, "redundant": redundant}


def presolve(model, probing=True):
    """Bound-tightening (+ binary probing). Returns dict with new
    bounds, infeasible flag, redundant rows, probed fixings, and the
    tightened model.  Tightened bounds contain every feasible point."""
    m = normalize(model) if "n" not in model else model
    lb, ub, info = _tighten(m, m["lb"], m["ub"])
    fixings = {}
    if probing and not info["infeasible"]:
        for _pass in range(3):
            progressed = False
            for j in range(m["n"]):
                if m["integrality"][j] != "B":
                    continue
                if lb[j] is not None and ub[j] is not None and lb[j] == ub[j]:
                    continue
                for val in (F(0), F(1)):
                    lb2, ub2 = lb[:], ub[:]
                    lb2[j] = ub2[j] = val
                    _l, _u, inf2 = _tighten(m, lb2, ub2)
                    if inf2["infeasible"]:
                        fix = F(1) - val
                        lb[j] = ub[j] = fix
                        fixings[j] = fix
                        lb, ub, info = _tighten(m, lb, ub)
                        progressed = True
                        if info["infeasible"]:
                            break
                if info["infeasible"]:
                    break
            if not progressed or info["infeasible"]:
                break
    tightened = sum(1 for j in range(m["n"])
                    if lb[j] != m["lb"][j] or ub[j] != m["ub"][j])
    return {"lb": lb, "ub": ub, "infeasible": info["infeasible"],
            "redundant_rows": info["redundant"], "fixings": fixings,
            "tightened_variables": tightened,
            "model": _copy(m, lb=lb, ub=ub)}


# ---------------------------------------------------------------- structure

def tu_shape(model):
    """Sufficient TU conditions. Returns shape name or None.

    'network': entries in {-1,0,1}, each column at most one +1 and
    one -1.  'interval': 0/1 rows with consecutive ones.
    'bipartite-incidence': 0/1, each column at most two ones, and
    the row-conflict graph (columns with two ones are edges) is
    bipartite.  A TU matrix matching none of these is solved by the
    general engine; the label never claims more than was checked.
    """
    m = normalize(model) if "n" not in model else model
    A, n, rows = m["A"], m["n"], m["m"]
    if rows == 0:
        return "network"
    # network
    ok = True
    for j in range(n):
        pos = sum(1 for i in range(rows) if A[i][j] == 1)
        neg = sum(1 for i in range(rows) if A[i][j] == -1)
        other = any(A[i][j] not in (F(-1), F(0), F(1)) for i in range(rows))
        if other or pos > 1 or neg > 1:
            ok = False
            break
    if ok:
        return "network"
    # interval rows
    ok = True
    for i in range(rows):
        ones = [j for j in range(n) if A[i][j] == 1]
        if any(A[i][j] not in (F(0), F(1)) for j in range(n)):
            ok = False
            break
        if ones and ones != list(range(ones[0], ones[-1] + 1)):
            ok = False
            break
    if ok:
        return "interval"
    # bipartite incidence
    if all(A[i][j] in (F(0), F(1)) for i in range(rows) for j in range(n)):
        adj = {i: set() for i in range(rows)}
        ok = True
        for j in range(n):
            ones = [i for i in range(rows) if A[i][j] == 1]
            if len(ones) > 2:
                ok = False
                break
            if len(ones) == 2:
                adj[ones[0]].add(ones[1])
                adj[ones[1]].add(ones[0])
        if ok:
            colour = {}
            for s in range(rows):
                if s in colour:
                    continue
                colour[s] = 0
                stack = [s]
                while stack:
                    u = stack.pop()
                    for v in adj[u]:
                        if v not in colour:
                            colour[v] = 1 - colour[u]
                            stack.append(v)
                        elif colour[v] == colour[u]:
                            ok = False
            if ok:
                return "bipartite-incidence"
    return None


def _knapsack_shape(m):
    """Single knapsack row over bounded integers, or None."""
    if m["m"] != 1 or m["senses"][0] not in ("<=", "="):
        return None
    if any(t == "C" for t in m["integrality"]):
        return None
    w = m["A"][0]
    if any(v <= 0 or v.denominator != 1 for v in w):
        return None
    if m["b"][0].denominator != 1 or m["b"][0] < 0:
        return None
    if any(m["lb"][j] != 0 or m["ub"][j] is None for j in range(m["n"])):
        return None
    return True


def _knapsack_dp(m):
    cap = int(m["b"][0])
    sense_eq = m["senses"][0] == "="
    vals = [m["c"][j] if m["sense"] == "max" else -m["c"][j]
            for j in range(m["n"])]
    integral_vals = all(v.denominator == 1 for v in vals)
    zero = 0 if integral_vals else F(0)
    neg = None
    dp = [neg] * (cap + 1)
    dp[0] = zero
    groups = []        # (var, count, weight, value)
    for j in range(m["n"]):
        cnt = int(m["ub"][j])
        k = 1
        while cnt > 0:
            take = min(k, cnt)
            groups.append((j, take, take * int(m["A"][0][j]),
                           take * (int(vals[j]) if integral_vals
                                   else vals[j])))
            cnt -= take
            k *= 2
    choices = []
    layers = None
    if integral_vals:
        total_abs = sum(abs(gv) for _j, _t, _gw, gv in groups)
        neg_inf = -(2 * total_abs + 1)
        dp = [neg_inf] * (cap + 1)
        dp[0] = 0
        snapshot = (len(groups) * (cap + 1) <= 8000000
                    and total_abs < 2 ** 52)
        if snapshot:
            layers = [array("l", dp)]
        for (j, take, gw, gv) in groups:
            if gw <= cap:
                cand = list(map(gv.__add__, dp[:cap + 1 - gw]))
                tail = dp[gw:]
                if not snapshot:
                    choices.append(bytes(gw) + bytes(
                        1 if cv > tv else 0
                        for cv, tv in zip(cand, tail)))
                dp = dp[:gw] + list(map(max, cand, tail))
            elif not snapshot:
                choices.append(bytes(cap + 1))
            if snapshot:
                layers.append(array("l", dp))
        dp = [None if v <= neg_inf + total_abs else v for v in dp]
    else:
        for (j, take, gw, gv) in groups:
            ch = bytearray(cap + 1)
            if gw <= cap:
                for c in range(cap, gw - 1, -1):
                    prev = dp[c - gw]
                    if prev is not None:
                        cand = prev + gv
                        if dp[c] is None or cand > dp[c]:
                            dp[c] = cand
                            ch[c] = 1
            choices.append(ch)
    if sense_eq:
        best_c = cap if dp[cap] is not None else None
    else:
        best_c = max((c for c in range(cap + 1) if dp[c] is not None),
                     key=lambda c: dp[c], default=None)
    if best_c is None:
        return {"status": "infeasible", "route": "knapsack-dp"}
    x = [F(0)] * m["n"]
    c = best_c
    for gi in range(len(groups) - 1, -1, -1):
        taken = (layers[gi + 1][c] != layers[gi][c]) if layers \
            else choices[gi][c]
        if taken:
            j, take, gw, _gv = groups[gi]
            x[j] += take
            c -= gw
    return {"status": "optimal", "x": x, "objective": objective(m, x),
            "bound": objective(m, x), "gap": F(0), "route": "knapsack-dp"}


def _knapsack_mitm(m):
    items = []
    for j in range(m["n"]):
        for _ in range(int(m["ub"][j])):
            items.append(j)
    if len(items) > 38:
        return None
    cap = int(m["b"][0])
    sense_eq = m["senses"][0] == "="
    vals = [m["c"][j] if m["sense"] == "max" else -m["c"][j]
            for j in range(m["n"])]

    def subsets(part):
        out = [(0, F(0), 0)]
        for idx, j in enumerate(part):
            w, v = int(m["A"][0][j]), vals[j]
            out += [(sw + w, sv + v, mask | (1 << idx))
                    for (sw, sv, mask) in out]
        return out

    half = len(items) // 2
    left, right = items[:half], items[half:]
    rsubs = [s for s in subsets(right) if s[0] <= cap]
    if sense_eq:
        rbest = {}
        for (w, v, mask) in rsubs:
            if w not in rbest or v > rbest[w][0]:
                rbest[w] = (v, mask)
        best = None
        for (w, v, mask) in subsets(left):
            need = cap - w
            if need in rbest:
                tot = v + rbest[need][0]
                if best is None or tot > best[0]:
                    best = (tot, mask, rbest[need][1])
        if best is None:
            return {"status": "infeasible", "route": "knapsack-mitm"}
        _tot, lmask, rmask = best
    else:
        rsubs.sort(key=lambda s: (s[0], -s[1]))
        pareto = []
        best_v = None
        for (w, v, mask) in rsubs:
            if best_v is None or v > best_v:
                pareto.append((w, v, mask))
                best_v = v
        import bisect
        weights = [p[0] for p in pareto]
        best = None
        for (w, v, mask) in subsets(left):
            if w > cap:
                continue
            k = bisect.bisect_right(weights, cap - w) - 1
            if k < 0:
                continue
            tot = v + pareto[k][1]
            if best is None or tot > best[0]:
                best = (tot, mask, pareto[k][2])
        _tot, lmask, rmask = best
    x = [F(0)] * m["n"]
    for idx, j in enumerate(left):
        if lmask >> idx & 1:
            x[j] += 1
    for idx, j in enumerate(right):
        if rmask >> idx & 1:
            x[j] += 1
    return {"status": "optimal", "x": x, "objective": objective(m, x),
            "bound": objective(m, x), "gap": F(0),
            "route": "knapsack-mitm"}


def _hungarian(cost):
    """Square assignment, min. cost: list of lists of Fraction/int.
    Returns (assignment list row->col, total)."""
    n = len(cost)
    integral = all(frac(cost[i][j]).denominator == 1
                   for i in range(n) for j in range(n))
    if integral:
        a = [[int(frac(cost[i][j])) for j in range(n)] for i in range(n)]
        shift = min((min(row) for row in a), default=0)
        if shift < 0:
            a = [[v - shift for v in row] for row in a]
        zero = 0
    else:
        shift = min((min(frac(v) for v in row) for row in cost),
                    default=F(0))
        if shift > 0:
            shift = F(0)
        a = [[frac(cost[i][j]) - shift for j in range(n)]
             for i in range(n)]
        zero = F(0)
    u = [zero] * (n + 1)
    v = [zero] * (n + 1)
    p = [0] * (n + 1)      # p[j] = row matched to column j (1-based)
    way = [0] * (n + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [None] * (n + 1)
        used = [False] * (n + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta, j1 = None, None
            for j in range(1, n + 1):
                if used[j]:
                    continue
                cur = a[i0 - 1][j - 1] - u[i0] - v[j]
                if minv[j] is None or cur < minv[j]:
                    minv[j] = cur
                    way[j] = j0
                if delta is None or minv[j] < delta:
                    delta, j1 = minv[j], j
            for j in range(n + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                elif minv[j] is not None:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while j0:
            p[j0] = p[way[j0]]
            j0 = way[j0]
    assign = [0] * n
    for j in range(1, n + 1):
        if p[j]:
            assign[p[j] - 1] = j - 1
    total = sum((frac(cost[i][assign[i]]) for i in range(n)), F(0))
    return assign, total


def assignment(cost, sense="min"):
    """Assignment helper: cost matrix -> optimal matching."""
    rows = len(cost)
    cols = len(cost[0]) if rows else 0
    n = max(rows, cols)
    big = [[F(0)] * n for _ in range(n)]
    for i in range(rows):
        for j in range(cols):
            big[i][j] = frac(cost[i][j]) if sense == "min" else -frac(cost[i][j])
    assign, _tot = _hungarian(big)
    pairs = [(i, assign[i]) for i in range(rows) if assign[i] < cols]
    total = sum((frac(cost[i][j]) for (i, j) in pairs), F(0))
    return {"status": "optimal", "pairs": pairs, "objective": total,
            "route": "assignment-hungarian"}


def _assignment_shape(m):
    """Detect n x n assignment in row-major variable order."""
    k = int(math.isqrt(m["n"]))
    if k * k != m["n"] or k == 0 or m["m"] != 2 * k:
        return None
    if any(t != "B" for t in m["integrality"]):
        return None
    if any(s != "=" or b != 1 for s, b in zip(m["senses"], m["b"])):
        return None
    seen_rows = set()
    seen_cols = set()
    for i in range(m["m"]):
        ones = [j for j in range(m["n"]) if m["A"][i][j] == 1]
        if len(ones) != k or any(m["A"][i][j] not in (F(0), F(1))
                                 for j in range(m["n"])):
            return None
        rs = {j // k for j in ones}
        cs = {j % k for j in ones}
        if len(rs) == 1 and cs == set(range(k)):
            seen_rows.add(next(iter(rs)))
        elif len(cs) == 1 and rs == set(range(k)):
            seen_cols.add(next(iter(cs)))
        else:
            return None
    if seen_rows == set(range(k)) and seen_cols == set(range(k)):
        return k
    return None


# ---------------------------------------------------------------- cuts

def generate_cover_cuts(model, x_lp):
    """Minimal-cover cuts violated by x_lp, from knapsack rows over
    binaries.  Each cut: {"coeffs": [...], "sense": "<=", "rhs": ...,
    "cover": [indices], "row": i}.  Valid on every feasible point."""
    m = normalize(model) if "n" not in model else model
    x_lp = [frac(v) for v in x_lp]
    cuts = []
    for i in range(m["m"]):
        row = m["A"][i]
        support = [j for j in range(m["n"]) if row[j] != 0]
        if not support:
            continue
        if any(m["integrality"][j] != "B" or row[j] <= 0 for j in support):
            continue
        forms = []
        if m["senses"][i] in ("<=", "="):
            forms.append(("le", m["b"][i]))
        if m["senses"][i] in (">=", "="):
            forms.append(("ge", m["b"][i]))
        for kind, bi in forms:
            if kind == "le":
                cap, weight, val = bi, {j: row[j] for j in support}, x_lp
            else:
                # sum a x >= b  <=>  sum a (1-x) <= sum a - b
                cap = sum(row[j] for j in support) - bi
                weight = {j: row[j] for j in support}
                val = [F(1) - x_lp[j] for j in range(m["n"])]
            if cap < 0:
                continue
            order = sorted(support, key=lambda j: -val[j])
            cover, total = [], F(0)
            for j in order:
                cover.append(j)
                total += weight[j]
                if total > cap:
                    break
            if total <= cap:
                continue
            # minimise: drop members (smallest LP value first) while
            # the rest still covers
            for j in sorted(cover, key=lambda j: val[j]):
                if total - weight[j] > cap:
                    cover.remove(j)
                    total -= weight[j]
            lhs = sum((val[j] for j in cover), F(0))
            if lhs <= len(cover) - 1:
                continue        # not violated; skip
            coeffs = [F(0)] * m["n"]
            if kind == "le":
                for j in cover:
                    coeffs[j] = F(1)
                cuts.append({"coeffs": coeffs, "sense": "<=",
                             "rhs": F(len(cover) - 1), "cover": cover[:],
                             "row": i})
            else:
                for j in cover:
                    coeffs[j] = F(-1)
                # sum_C (1-x) <= |C|-1  <=>  -sum_C x <= -1
                cuts.append({"coeffs": coeffs, "sense": "<=",
                             "rhs": F(-1), "cover": cover[:],
                             "row": i})
    return cuts


# ---------------------------------------------------------------- heuristics

def _fix_integers(m, values):
    lb, ub = m["lb"][:], m["ub"][:]
    for j, v in values.items():
        lb[j] = ub[j] = v
    return _copy(m, lb=lb, ub=ub)


def _round_value(m, j, v):
    r = F(math.floor(v + F(1, 2)))
    if m["lb"][j] is not None:
        r = max(r, m["lb"][j])
    if m["ub"][j] is not None:
        r = min(r, m["ub"][j])
    return r


def _try_fixed(m, values):
    if all(t in ("I", "B") for t in m["integrality"]):
        x = [values[j] for j in range(m["n"])]
        ok, _ = check_solution(m, x)
        return x if ok else None
    sub = _fix_integers(m, values)
    r = lp_solve(sub)
    if r["status"] != "optimal":
        return None
    ok, _ = check_solution(m, r["x"])
    return r["x"] if ok else None


def heuristic(model, x_lp=None, tries=40, seed=12345):
    """Rounding + randomized rounding + feasibility pump + local flips.
    Returns {"x": incumbent or None, "objective":..., "attempts": k}.
    Feasibility of a returned point is exact; optimality is not claimed
    (the caller pairs it with a bound)."""
    m = normalize(model) if "n" not in model else model
    int_vars = [j for j in range(m["n"]) if m["integrality"][j] in ("I", "B")]
    if x_lp is None:
        r = lp_solve(m)
        if r["status"] != "optimal":
            return {"x": None, "objective": None, "attempts": 0}
        x_lp = r["x"]
    rng = random.Random(seed)
    best, best_obj, attempts = None, None, 0

    def consider(x):
        nonlocal best, best_obj
        if x is None:
            return
        obj = objective(m, x)
        if best is None or (obj < best_obj if m["sense"] == "min"
                            else obj > best_obj):
            best, best_obj = x[:], obj

    # plain rounding
    attempts += 1
    consider(_try_fixed(m, {j: _round_value(m, j, x_lp[j])
                            for j in int_vars}))
    # randomized rounding
    for _ in range(tries):
        values = {}
        for j in int_vars:
            v = x_lp[j]
            lo = F(math.floor(v))
            cand = lo + (1 if rng.random() < float(v - lo) else 0)
            if m["lb"][j] is not None:
                cand = max(cand, m["lb"][j])
            if m["ub"][j] is not None:
                cand = min(cand, m["ub"][j])
            values[j] = cand
        attempts += 1
        consider(_try_fixed(m, values))
    # feasibility pump
    target = {j: _round_value(m, j, x_lp[j]) for j in int_vars}
    seen = set()
    pump_rounds = (25 if m["n"] <= 20 else 8) if best is None else 0
    for _ in range(pump_rounds):
        key = tuple(target[j] for j in int_vars)
        if key in seen:
            break
        seen.add(key)
        # LP: minimise L1 distance of integer vars to target
        k = len(int_vars)
        c = [F(0)] * m["n"] + [F(1)] * (2 * k)
        A = [row[:] + [F(0)] * (2 * k) for row in m["A"]]
        senses, b = m["senses"][:], m["b"][:]
        for t, j in enumerate(int_vars):
            row = [F(0)] * (m["n"] + 2 * k)
            row[j] = F(1)
            row[m["n"] + t] = F(-1)
            row[m["n"] + k + t] = F(1)
            A.append(row)
            senses.append("=")
            b.append(target[j])
        pump = {"sense": "min", "c": c, "A": A, "senses": senses, "b": b,
                "lb": m["lb"][:] + [F(0)] * (2 * k),
                "ub": m["ub"][:] + [None] * (2 * k),
                "integrality": ["C"] * (m["n"] + 2 * k)}
        attempts += 1
        r = lp_solve(pump)
        if r["status"] != "optimal":
            break
        x = r["x"][:m["n"]]
        if all(x[j].denominator == 1 for j in int_vars):
            ok, _ = check_solution(m, x)
            if ok:
                consider(x)
                break
        new_target = {j: _round_value(m, j, x[j]) for j in int_vars}
        if new_target == target:
            # perturb: flip the most fractional binary, else stop
            fracs = [j for j in int_vars
                     if m["integrality"][j] == "B"
                     and x[j].denominator != 1]
            if not fracs:
                break
            j = max(fracs, key=lambda j: min(x[j], 1 - x[j]))
            new_target[j] = F(1) - new_target[j]
        target = new_target
    # local flips on the incumbent (binary variables)
    if best is not None:
        improved = True
        rounds = 0
        while improved and rounds < 10:
            improved = False
            rounds += 1
            for j in int_vars:
                if m["integrality"][j] != "B":
                    continue
                cand = best[:]
                cand[j] = F(1) - cand[j]
                attempts += 1
                ok, _ = check_solution(m, cand)
                if not ok:
                    continue
                obj = objective(m, cand)
                if (obj < best_obj if m["sense"] == "min"
                        else obj > best_obj):
                    best, best_obj = cand, obj
                    improved = True
    return {"x": best, "objective": best_obj, "attempts": attempts}


# ---------------------------------------------------------------- B&B

def _integer_feasible(m, x):
    return all(x[j].denominator == 1 for j in range(m["n"])
               if m["integrality"][j] in ("I", "B"))


def _branch_and_bound(m, incumbent=None, node_limit=100000,
                      time_limit=None, strong_branching=False):
    """Exact B&B over LP relaxations. m is normalized, root LP bounded
    or infeasible (unbounded root is handled by the caller)."""
    start = time.time()
    sgn = F(1) if m["sense"] == "min" else F(-1)
    # work with internal minimisation value v = sgn * objective
    best_x = incumbent
    best_v = sgn * objective(m, incumbent) if incumbent else None
    root = lp_solve(m)
    if root["status"] == "infeasible":
        return {"status": "infeasible", "nodes": 1, "lp_solves": 1,
                "farkas": root.get("farkas"), "root_bound": None}
    if root["status"] == "unbounded":
        return {"status": "lp-unbounded", "nodes": 1, "lp_solves": 1,
                "root_bound": None, "ray": root["ray"], "x": root["x"]}
    root_bound = root["objective"]
    heap = []
    counter = itertools.count()
    heapq.heappush(heap, (sgn * root_bound, 0, next(counter),
                          tuple(zip(m["lb"], m["ub"])), root))
    nodes = 0
    lp_solves = 1
    censored = False
    while heap:
        if nodes >= node_limit or (time_limit is not None
                                   and time.time() - start > time_limit):
            censored = True
            break
        bound_v, neg_depth, _c, bounds, lp = heapq.heappop(heap)
        if best_v is not None and bound_v >= best_v:
            continue
        nodes += 1
        x = lp["x"]
        frac_vars = [j for j in range(m["n"])
                     if m["integrality"][j] in ("I", "B")
                     and x[j].denominator != 1]
        if not frac_vars:
            v = sgn * lp["objective"]
            if best_v is None or v < best_v:
                best_v, best_x = v, x[:]
            continue
        if strong_branching and len(frac_vars) > 1:
            cand = sorted(frac_vars,
                          key=lambda j: -min(x[j] - math.floor(x[j]),
                                             math.ceil(x[j]) - x[j]))[:6]
            best_j, best_score = cand[0], None
            for j in cand:
                gains = []
                for side in ("down", "up"):
                    lb = [b[0] for b in bounds]
                    ub = [b[1] for b in bounds]
                    if side == "down":
                        ub[j] = F(math.floor(x[j]))
                    else:
                        lb[j] = F(math.ceil(x[j]))
                    r = lp_solve(_copy(m, lb=lb, ub=ub))
                    lp_solves += 1
                    if r["status"] == "infeasible":
                        gains.append(F(10 ** 9))
                    elif r["status"] == "optimal":
                        gains.append(max(F(0), sgn * r["objective"]
                                         - bound_v))
                    else:
                        gains.append(F(0))
                score = (gains[0] + F(1, 1000)) * (gains[1] + F(1, 1000))
                if best_score is None or score > best_score:
                    best_score, best_j = score, j
            branch_j = best_j
        else:
            branch_j = max(frac_vars,
                           key=lambda j: (min(x[j] - math.floor(x[j]),
                                              math.ceil(x[j]) - x[j]),
                                          abs(m["c"][j])))
        j = branch_j
        for side in ("down", "up"):
            lb = [b[0] for b in bounds]
            ub = [b[1] for b in bounds]
            if side == "down":
                ub[j] = F(math.floor(x[j])) if ub[j] is None else min(
                    ub[j], F(math.floor(x[j])))
            else:
                lb[j] = F(math.ceil(x[j])) if lb[j] is None else max(
                    lb[j], F(math.ceil(x[j])))
            if lb[j] is not None and ub[j] is not None and lb[j] > ub[j]:
                continue
            child = _copy(m, lb=lb, ub=ub)
            r = lp_solve(child)
            lp_solves += 1
            if r["status"] != "optimal":
                continue
            cv = sgn * r["objective"]
            if best_v is not None and cv >= best_v:
                continue
            heapq.heappush(heap, (cv, neg_depth - 1, next(counter),
                                  tuple(zip(lb, ub)), r))
    if censored:
        open_bound_v = heap[0][0] if heap else best_v
        bound = sgn * open_bound_v if open_bound_v is not None else None
        if best_x is not None and bound is not None:
            gap = abs(best_v - open_bound_v)
        else:
            gap = None
        return {"status": "feasible" if best_x else "unknown",
                "x": best_x,
                "objective": objective(m, best_x) if best_x else None,
                "bound": bound, "gap": gap, "nodes": nodes,
                "lp_solves": lp_solves, "root_bound": root_bound,
                "censored": True}
    if best_x is None:
        return {"status": "infeasible", "nodes": nodes,
                "lp_solves": lp_solves, "root_bound": root_bound,
                "censored": False}
    return {"status": "optimal", "x": best_x,
            "objective": objective(m, best_x),
            "bound": objective(m, best_x), "gap": F(0), "nodes": nodes,
            "lp_solves": lp_solves, "root_bound": root_bound,
            "censored": False}


# ---------------------------------------------------------------- solve

def classify(model):
    """Name the route an instance will take, without solving it."""
    m = normalize(model) if "n" not in model else model
    int_vars = [j for j in range(m["n"]) if m["integrality"][j] in ("I", "B")]
    if not int_vars:
        return {"route": "lp-simplex", "integer_variables": 0}
    k = _assignment_shape(m)
    if k:
        return {"route": "assignment-hungarian", "size": k,
                "integer_variables": len(int_vars)}
    if _knapsack_shape(m):
        cap = int(m["b"][0])
        expanded = sum(int(m["ub"][j]) for j in range(m["n"]))
        if cap <= 200000 and m["n"] * max(cap, 1) <= 30000000:
            route = "knapsack-dp"
        elif expanded <= 38:
            route = "knapsack-mitm"
        else:
            route = "branch-and-bound"
        return {"route": route, "integer_variables": len(int_vars)}
    shape = tu_shape(m)
    integral_data = (all(v.denominator == 1 for v in m["b"]) and
                     all(v is None or v.denominator == 1
                         for v in m["lb"] + m["ub"]))
    if shape and integral_data:
        return {"route": "lp-tu", "tu_shape": shape,
                "integer_variables": len(int_vars)}
    return {"route": "branch-and-bound",
            "integer_variables": len(int_vars)}


def solve(model, node_limit=100000, time_limit=None, cuts=True,
          presolve_on=True, heuristic_on=True, strong_branching=False,
          seed=12345):
    """Solve exactly. Returns status optimal / infeasible / unbounded /
    feasible (budget hit, gap named) / unknown, with x, objective,
    bound, gap, route and certificate fields where they exist."""
    m = normalize(model) if "n" not in model else model
    int_vars = [j for j in range(m["n"]) if m["integrality"][j] in ("I", "B")]
    info = classify(m)
    route = info["route"]

    if route == "lp-simplex":
        r = lp_solve(m)
        r = dict(r)
        if r["status"] == "optimal":
            r["bound"] = r["objective"]
            r["gap"] = F(0)
        r["classification"] = info
        return r

    if route == "assignment-hungarian":
        k = info["size"]
        cost = [[m["c"][i * k + j] for j in range(k)] for i in range(k)]
        res = assignment(cost, sense=m["sense"])
        x = [F(0)] * m["n"]
        for (i, j) in res["pairs"]:
            x[i * k + j] = F(1)
        return {"status": "optimal", "x": x,
                "objective": objective(m, x), "bound": objective(m, x),
                "gap": F(0), "route": route, "classification": info}

    if route in ("knapsack-dp", "knapsack-mitm"):
        r = _knapsack_dp(m) if route == "knapsack-dp" else _knapsack_mitm(m)
        if r is not None:
            r = dict(r)
            r["classification"] = info
            return r
        route = "branch-and-bound"

    if route == "lp-tu":
        r = lp_solve(m)
        if r["status"] == "optimal" and _integer_feasible(m, r["x"]):
            return {"status": "optimal", "x": r["x"],
                    "objective": objective(m, r["x"]),
                    "bound": objective(m, r["x"]), "gap": F(0),
                    "route": "lp-tu", "tu_shape": info.get("tu_shape"),
                    "duals": r["duals"], "classification": info}
        if r["status"] == "infeasible":
            return {"status": "infeasible", "route": "lp-tu",
                    "farkas": r.get("farkas"), "classification": info}
        # unbounded, or a fractional vertex (the TU check is
        # sufficient-only): fall through to the general engine
        route = "branch-and-bound"

    # presolve (valid for the general engine)
    work = m
    presolve_info = None
    if presolve_on:
        p = presolve(m, probing=len(int_vars) <= 120)
        presolve_info = {k2: p[k2] for k2 in
                         ("infeasible", "redundant_rows", "fixings",
                          "tightened_variables")}
        if p["infeasible"]:
            return {"status": "infeasible", "route": "presolve",
                    "presolve": presolve_info, "classification": info}
        work = p["model"]

    # general engine: root LP first (infeasible / unbounded honesty)
    root = lp_solve(work)
    if root["status"] == "infeasible":
        return {"status": "infeasible", "route": "branch-and-bound",
                "farkas": root.get("farkas"), "presolve": presolve_info,
                "classification": info}
    if root["status"] == "unbounded":
        # unbounded iff an integer feasible point exists; the rational
        # ray scaled by a common denominator is an integer step
        feas = _copy(work, c=[F(0)] * m["n"])
        fr = _branch_and_bound(feas, node_limit=node_limit,
                               time_limit=time_limit)
        if fr["status"] != "optimal":
            return {"status": "infeasible" if fr["status"] == "infeasible"
                    else fr["status"], "route": "branch-and-bound",
                    "presolve": presolve_info, "classification": info,
                    "censored": fr.get("censored", False)}
        ray = root["ray"]
        den = 1
        for j in int_vars:
            den = den * ray[j].denominator // math.gcd(
                den, ray[j].denominator)
        step = [ray[j] * den for j in range(m["n"])]
        return {"status": "unbounded", "x": fr["x"], "ray": step,
                "objective": objective(m, fr["x"]),
                "route": "branch-and-bound", "presolve": presolve_info,
                "classification": info}

    root_bound_before_cuts = root["objective"]
    cut_list = []
    if cuts:
        for _round in range(5):
            new_cuts = generate_cover_cuts(work, root["x"])
            fresh = [ct for ct in new_cuts
                     if ct["coeffs"] not in [c2["coeffs"]
                                             for c2 in cut_list]]
            if not fresh or len(cut_list) >= 40:
                break
            cut_list.extend(fresh[:40 - len(cut_list)])
            work = _copy(work,
                         A=work["A"] + [ct["coeffs"] for ct in fresh],
                         senses=work["senses"] + [ct["sense"]
                                                  for ct in fresh],
                         b=work["b"] + [ct["rhs"] for ct in fresh])
            root = lp_solve(work)
            if root["status"] != "optimal":
                break
    incumbent = None
    heuristic_info = None
    if heuristic_on and root["status"] == "optimal":
        if _integer_feasible(m, root["x"]):
            incumbent = root["x"]
        else:
            h = heuristic(work, x_lp=root["x"],
                          tries=16 if m["n"] <= 60 else 6, seed=seed)
            heuristic_info = {"attempts": h["attempts"],
                              "found": h["x"] is not None}
            if h["x"] is not None:
                ok, _ = check_solution(m, h["x"])
                if ok:
                    incumbent = h["x"]
    r = _branch_and_bound(work, incumbent=incumbent,
                          node_limit=node_limit, time_limit=time_limit,
                          strong_branching=strong_branching)
    r = dict(r)
    r["route"] = "branch-and-bound"
    r["classification"] = info
    r["presolve"] = presolve_info
    r["cuts"] = cut_list
    r["root_bound_before_cuts"] = root_bound_before_cuts
    r["root_bound_after_cuts"] = root["objective"] \
        if root["status"] == "optimal" else None
    r["heuristic"] = heuristic_info
    if r["status"] == "optimal":
        ok, reasons = check_solution(m, r["x"])
        if not ok:                      # never ship a broken point
            raise RuntimeError(f"internal: infeasible incumbent {reasons}")
    return r


# ---------------------------------------------------------------- pool etc.

def enumerate_solutions(model, limit=1000, objective_eq=None,
                        node_limit=200000):
    """Enumerate integer assignments (finite bounds required) with
    row-activity pruning (all-integer) or LP-bound pruning (mixed).  With objective_eq, only solutions at that
    objective.  Returns {"solutions": [(objective, x), ...] sorted
    best-first, "censored": bool}.  Continuous variables take their
    LP-optimal values for the assignment (a vertex)."""
    m = normalize(model) if "n" not in model else model
    int_vars = [j for j in range(m["n"]) if m["integrality"][j] in ("I", "B")]
    for j in int_vars:
        if m["lb"][j] is None or m["ub"][j] is None:
            raise ValueError("enumeration needs finite integer bounds")
    work = m
    if objective_eq is not None:
        work = _copy(m, A=m["A"] + [m["c"][:]],
                     senses=m["senses"] + ["="],
                     b=m["b"] + [frac(objective_eq)])
    solutions = []
    nodes = [0]
    censored = [False]

    if len(int_vars) == m["n"]:
        # all-integer: assignment DFS with row-activity pruning,
        # no LP at every node
        k = len(int_vars)
        rows = [(work["A"][i], work["senses"][i], work["b"][i])
                for i in range(work["m"])]
        # suffix min/max row contribution from variables idx..
        suf_min = [[F(0)] * (k + 1) for _ in rows]
        suf_max = [[F(0)] * (k + 1) for _ in rows]
        for ri, (row, _sense, _b) in enumerate(rows):
            for idx in range(k - 1, -1, -1):
                j = int_vars[idx]
                a = row[j]
                lo_c = min(a * m["lb"][j], a * m["ub"][j])
                hi_c = max(a * m["lb"][j], a * m["ub"][j])
                suf_min[ri][idx] = suf_min[ri][idx + 1] + lo_c
                suf_max[ri][idx] = suf_max[ri][idx + 1] + hi_c
        assign = [F(0)] * m["n"]
        partial = [F(0)] * len(rows)

        def dfs_int(idx):
            if censored[0]:
                return
            if len(solutions) >= limit or nodes[0] >= node_limit:
                censored[0] = True
                return
            nodes[0] += 1
            for ri, (_row, sense, bi) in enumerate(rows):
                lo_possible = partial[ri] + suf_min[ri][idx]
                hi_possible = partial[ri] + suf_max[ri][idx]
                if sense == "<=" and lo_possible > bi:
                    return
                if sense == ">=" and hi_possible < bi:
                    return
                if sense == "=" and not lo_possible <= bi <= hi_possible:
                    return
            if idx == k:
                x = assign[:]
                ok, _ = check_solution(m, x)
                if ok and (objective_eq is None
                           or objective(m, x) == frac(objective_eq)):
                    solutions.append((objective(m, x), x))
                return
            j = int_vars[idx]
            values = list(range(int(m["lb"][j]), int(m["ub"][j]) + 1))
            if (m["c"][j] > 0) == (m["sense"] == "min"):
                pass
            else:
                values.reverse()
            for v in values:
                assign[j] = F(v)
                for ri, (row, _sense, _b) in enumerate(rows):
                    partial[ri] += row[j] * v
                dfs_int(idx + 1)
                for ri, (row, _sense, _b) in enumerate(rows):
                    partial[ri] -= row[j] * v
                if censored[0]:
                    return

        dfs_int(0)
        solutions.sort(key=lambda t: t[0] if m["sense"] == "min"
                       else -t[0])
        return {"solutions": solutions, "censored": censored[0],
                "nodes": nodes[0]}

    def dfs(idx, lb, ub):
        if censored[0]:
            return
        if len(solutions) >= limit or nodes[0] >= node_limit:
            censored[0] = True
            return
        nodes[0] += 1
        r = lp_solve(_copy(work, lb=lb, ub=ub))
        if r["status"] != "optimal":
            return
        if idx == len(int_vars):
            x = r["x"]
            ok, _ = check_solution(m, x)
            if ok and (objective_eq is None
                       or objective(m, x) == frac(objective_eq)):
                solutions.append((objective(m, x), x))
            return
        j = int_vars[idx]
        lo, hi = int(lb[j]), int(ub[j])
        centre = r["x"][j]
        values = sorted(range(lo, hi + 1),
                        key=lambda v: abs(F(v) - centre))
        for v in values:
            lb2, ub2 = lb[:], ub[:]
            lb2[j] = ub2[j] = F(v)
            dfs(idx + 1, lb2, ub2)
            if censored[0]:
                return

    dfs(0, m["lb"][:], m["ub"][:])
    solutions.sort(key=lambda t: t[0] if m["sense"] == "min" else -t[0])
    return {"solutions": solutions, "censored": censored[0],
            "nodes": nodes[0]}


def count_optima(model, limit=100000):
    r = solve(model)
    if r["status"] != "optimal":
        return {"status": r["status"], "count": None}
    pool = enumerate_solutions(model, limit=limit,
                               objective_eq=r["objective"])
    return {"status": "optimal", "objective": r["objective"],
            "count": len(pool["solutions"]), "censored": pool["censored"],
            "solutions": pool["solutions"]}


def k_best(model, k):
    pool = enumerate_solutions(model, limit=1000000)
    return {"solutions": pool["solutions"][:k],
            "censored": pool["censored"]}


def lexicographic(model, c2):
    """Optimise c, then c2 among the optima of c."""
    m = normalize(model) if "n" not in model else model
    first = solve(m)
    if first["status"] != "optimal":
        return {"status": first["status"]}
    work = _copy(m, A=m["A"] + [m["c"][:]], senses=m["senses"] + ["="],
                 b=m["b"] + [first["objective"]],
                 c=[frac(v) for v in c2])
    second = solve(work)
    if second["status"] != "optimal":
        return {"status": second["status"],
                "primary_objective": first["objective"]}
    return {"status": "optimal", "x": second["x"],
            "primary_objective": objective(m, second["x"]),
            "secondary_objective": second["objective"]}


def decision(model, cutoff):
    """Feasible point with objective at least as good as cutoff, or
    a proof that none exists."""
    m = normalize(model) if "n" not in model else model
    sense = "<=" if m["sense"] == "min" else ">="
    work = _copy(m, A=m["A"] + [m["c"][:]], senses=m["senses"] + [sense],
                 b=m["b"] + [frac(cutoff)], c=[F(0)] * m["n"])
    r = solve(work)
    if r["status"] in ("optimal", "feasible") and r.get("x") is not None:
        return {"status": "feasible", "x": r["x"],
                "objective": objective(m, r["x"])}
    return {"status": r["status"]}


def alternative_optima(model):
    """True/False/None(unknown): is there a second optimal solution?
    Integer models: pool of 2 at the optimum.  Pure LP: a zero
    reduced cost on a variable that can move."""
    m = normalize(model) if "n" not in model else model
    r = solve(m)
    if r["status"] != "optimal":
        return {"status": r["status"], "alternative": None}
    int_vars = [j for j in range(m["n"]) if m["integrality"][j] in ("I", "B")]
    if int_vars and all(m["lb"][j] is not None and m["ub"][j] is not None
                        for j in int_vars):
        pool = enumerate_solutions(m, limit=2,
                                   objective_eq=r["objective"])
        return {"status": "optimal", "objective": r["objective"],
                "alternative": len(pool["solutions"]) >= 2,
                "solutions": pool["solutions"],
                "censored": pool["censored"]}
    if not int_vars:
        alt = any(r["reduced_costs"][j] == 0 and
                  (m["lb"][j] is None or r["x"][j] > m["lb"][j]) and
                  (m["ub"][j] is None or r["x"][j] < m["ub"][j])
                  for j in range(m["n"]))
        return {"status": "optimal", "objective": r["objective"],
                "alternative": bool(alt)}
    return {"status": "optimal", "objective": r["objective"],
            "alternative": None}


def iis(model):
    """Irreducible infeasible subsystem of the LP relaxation, by
    deletion filter over rows and finite bounds.  Returns
    {"status": ..., "members": [{"kind": "row"/"lb"/"ub", "index": i}]}.
    Removing any member makes the remainder LP-feasible."""
    m = normalize(model) if "n" not in model else model
    if lp_solve(m)["status"] != "infeasible":
        return {"status": "feasible", "members": []}
    members = ([("row", i) for i in range(m["m"])] +
               [("lb", j) for j in range(m["n"]) if m["lb"][j] is not None] +
               [("ub", j) for j in range(m["n"]) if m["ub"][j] is not None])

    def feasible(subset):
        rows = [i for (k, i) in subset if k == "row"]
        lb = [m["lb"][j] if ("lb", j) in subset else None
              for j in range(m["n"])]
        ub = [m["ub"][j] if ("ub", j) in subset else None
              for j in range(m["n"])]
        sub = _copy(m, A=[m["A"][i] for i in rows],
                    senses=[m["senses"][i] for i in rows],
                    b=[m["b"][i] for i in rows], lb=lb, ub=ub,
                    c=[F(0)] * m["n"], integrality=["C"] * m["n"])
        return lp_solve(sub)["status"] != "infeasible"

    current = members[:]
    for member in members:
        trial = [x for x in current if x != member]
        if not feasible(trial):
            current = trial
    return {"status": "infeasible",
            "members": [{"kind": k, "index": i} for (k, i) in current]}



# ---------------------------------------------------------------- LP revised

def _transformed(m):
    """min g.y + const  s.t. rows (coeff, sense, rhs, alpha), 0 <= y <= u.
    alpha is the sign flip applied to a row to make rhs >= 0."""
    n = m["n"]
    cmin = m["c"] if m["sense"] == "min" else [-v for v in m["c"]]
    shift = [F(0)] * n
    ymap = []
    u = []
    ny = 0
    for j in range(n):
        lb, ub = m["lb"][j], m["ub"][j]
        if lb is not None:
            shift[j] = lb
            ymap.append([(ny, F(1))])
            u.append(ub - lb if ub is not None else None)
            ny += 1
        elif ub is not None:
            shift[j] = ub
            ymap.append([(ny, F(-1))])
            u.append(None)
            ny += 1
        else:
            ymap.append([(ny, F(1)), (ny + 1, F(-1))])
            u.extend([None, None])
            ny += 2
    g = [F(0)] * ny
    const = F(0)
    for j in range(n):
        const += cmin[j] * shift[j]
        for (yi, cf) in ymap[j]:
            g[yi] += cmin[j] * cf
    rows = []
    for i in range(m["m"]):
        coeff = [F(0)] * ny
        rhs = m["b"][i]
        for j in range(n):
            a = m["A"][i][j]
            if a:
                rhs -= a * shift[j]
                for (yi, cf) in ymap[j]:
                    coeff[yi] += a * cf
        sense, alpha = m["senses"][i], F(1)
        if rhs < 0:
            alpha = F(-1)
            coeff = [-v for v in coeff]
            rhs = -rhs
            sense = {"<=": ">=", ">=": "<=", "=": "="}[sense]
        rows.append((coeff, sense, rhs, alpha))
    return {"g": g, "const": const, "rows": rows, "u": u, "ny": ny,
            "shift": shift, "ymap": ymap}


def lp_solve(model):
    """Exact LP relaxation by bounded-variable revised simplex
    (Dantzig pricing with Bland fallback on degenerate stalls, rational arithmetic).  Integrality is ignored.

    Returns status optimal/infeasible/unbounded; on optimal, x,
    objective (original sense), duals (shadow prices per row),
    reduced costs, RHS ranges; on infeasible a Farkas ray for the
    standard form (see check_farkas); on unbounded a feasible point
    and an improving ray.
    """
    m = normalize(model) if "n" not in model else model
    tr = _transformed(m)
    ny, rows = tr["ny"], tr["rows"]
    nrows = len(rows)
    # equality system Aeq z = d, 0 <= z <= u ; z = y + slacks
    nslack = sum(1 for r in rows if r[1] in ("<=", ">="))
    N = ny + nslack
    Aeq, d, slack_of_row = [], [], []
    sidx = ny
    for (coeff, sense, rhs, _alpha) in rows:
        row = coeff[:] + [F(0)] * nslack
        if sense == "<=":
            row[sidx] = F(1)
            slack_of_row.append(sidx)
            sidx += 1
        elif sense == ">=":
            row[sidx] = F(-1)
            slack_of_row.append(None)
            sidx += 1
        else:
            slack_of_row.append(None)
        Aeq.append(row)
        d.append(rhs)
    u = tr["u"][:] + [None] * nslack
    g = tr["g"][:] + [F(0)] * nslack

    def x_of(z):
        x = []
        for j in range(m["n"]):
            v = tr["shift"][j]
            for (yi, cf) in tr["ymap"][j]:
                v += cf * z[yi]
            x.append(v)
        return x

    if nrows == 0:
        z = [F(0)] * N
        for j in range(N):
            if g[j] < 0:
                if u[j] is None:
                    ray_z = [F(0)] * N
                    ray_z[j] = F(1)
                    x = x_of(z)
                    ray = []
                    for jj in range(m["n"]):
                        v = F(0)
                        for (yi, cf) in tr["ymap"][jj]:
                            v += cf * ray_z[yi]
                        ray.append(v)
                    return {"status": "unbounded", "x": x, "ray": ray,
                            "objective": objective(m, x),
                            "route": "lp-simplex"}
                z[j] = u[j]
        x = x_of(z)
        duals = []
        reduced = m["c"][:]
        return {"status": "optimal", "x": x,
                "objective": objective(m, x), "duals": duals,
                "bound_duals": {}, "reduced_costs": reduced,
                "rhs_ranges": [], "route": "lp-simplex"}

    # artificials N..N+nrows-1, column sign_i e_i, initial basis
    signs = [F(1) if d[i] >= 0 else F(-1) for i in range(nrows)]
    total = N + nrows
    cols = [[(i, Aeq[i][j]) for i in range(nrows) if Aeq[i][j]]
            for j in range(N)]
    for i in range(nrows):
        cols.append([(i, signs[i])])
    uu = u[:] + [None] * nrows
    basis = []
    for i in range(nrows):
        if slack_of_row[i] is not None:
            basis.append(slack_of_row[i])
            uu[N + i] = F(0)        # artificial not needed on this row
        else:
            basis.append(N + i)
    in_basis = [False] * total
    for bv in basis:
        in_basis[bv] = True
    at_ub = [False] * total
    z = [F(0)] * total
    for i in range(nrows):
        z[basis[i]] = d[i]
    Binv = [[(F(1) if slack_of_row[i] is not None else signs[i])
             if i == k else F(0) for k in range(nrows)]
            for i in range(nrows)]

    def run_phase(cost, allowed_max):
        """allowed_max: entering variables must have index < allowed_max.
        Returns ('optimal', pi) or ('unbounded', (enter, s, w))."""
        bland = False
        stall = 0
        for _iter in range(200000):
            pi = [F(0)] * nrows
            for i in range(nrows):
                cb = cost[basis[i]]
                if cb:
                    Bi = Binv[i]
                    pi = [a + cb * b for a, b in zip(pi, Bi)]
            enter, s, best_score = None, None, None
            for j in range(allowed_max):
                if in_basis[j] or uu[j] == 0:
                    continue
                rcj = cost[j] - sum((pi[i] * v for (i, v) in cols[j]),
                                     F(0))
                if not at_ub[j] and rcj < 0:
                    score, sj = -rcj, F(1)
                elif at_ub[j] and rcj > 0:
                    score, sj = rcj, F(-1)
                else:
                    continue
                if bland:
                    enter, s = j, sj
                    break
                if best_score is None or score > best_score:
                    best_score, enter, s = score, j, sj
            if enter is None:
                return "optimal", pi
            w = [sum((Binv[i][k] * v for (k, v) in cols[enter]), F(0))
                 for i in range(nrows)]
            # step limits
            t_best = None
            blockers = []          # (t, var, row or None for bound flip)
            t_enter = ((uu[enter] - z[enter]) if uu[enter] is not None else None) if s > 0 else z[enter]
            if t_enter is not None:
                blockers.append((t_enter, enter, None))
            for i in range(nrows):
                delta = -s * w[i]
                bv = basis[i]
                if delta > 0 and uu[bv] is not None:
                    blockers.append(((uu[bv] - z[bv]) / delta, bv, i))
                elif delta < 0:
                    blockers.append((z[bv] / (-delta), bv, i))
            if not blockers:
                return "unbounded", (enter, s, w)
            t_best = min(b[0] for b in blockers)
            tied = [b for b in blockers if b[0] == t_best]
            tied.sort(key=lambda b: b[1])       # Bland
            _t, _var, leave_row = tied[0]
            t = t_best
            if t == 0:
                stall += 1
                if stall > 120:
                    bland = True
            else:
                stall = 0
            z[enter] += s * t
            for i in range(nrows):
                z[basis[i]] += -s * w[i] * t
            if leave_row is None:
                at_ub[enter] = s > 0
                continue
            leaving = basis[leave_row]
            delta = -s * w[leave_row]
            at_ub[leaving] = delta > 0 and uu[leaving] is not None
            if uu[leaving] == 0:
                at_ub[leaving] = False
            in_basis[leaving] = False
            in_basis[enter] = True
            at_ub[enter] = False
            basis[leave_row] = enter
            # Binv <- E Binv, E column leave_row from w
            piv = w[leave_row]
            prow = Binv[leave_row][:]
            for i in range(nrows):
                if i == leave_row:
                    Binv[i] = [v / piv for v in prow]
                elif w[i]:
                    f = w[i] / piv
                    Binv[i] = [a - f * b for a, b in zip(Binv[i], prow)]
        raise RuntimeError("simplex iteration limit")

    cost1 = [F(0)] * N + [F(1)] * nrows
    status, pi1 = run_phase(cost1, total)
    phase1_obj = sum((z[N + i] for i in range(nrows)), F(0))
    if phase1_obj > 0:
        # Farkas ray for the full standard form (with bound rows):
        # constraint rows take pi1; a bound row for y_j takes
        # min(0, -(pi1.Aeq)_j), which makes pi.M <= 0 column by
        # column and keeps pi.d > 0 by phase-I duality.
        sf = standard_form(m)
        pi_full = [F(0)] * len(sf["M"])
        # map: standard_form rows are constraints then bound rows,
        # in the same order as _transformed rows then bounded vars
        bound_row_of_y = {}
        ridx = m["m"]
        for j in range(m["n"]):
            if m["lb"][j] is not None and m["ub"][j] is not None:
                bound_row_of_y[tr["ymap"][j][0][0]] = ridx
                ridx += 1
        for i in range(nrows):
            pi_full[i] = pi1[i]
        for j in range(ny):
            if j in bound_row_of_y:
                pa = sum((pi1[i] * Aeq[i][j] for i in range(nrows)), F(0))
                pi_full[bound_row_of_y[j]] = min(F(0), -pa)
        ok, _reasons = check_farkas(m, pi_full)
        if not ok:
            pi_full = [-v for v in pi_full]
        return {"status": "infeasible", "farkas": pi_full,
                "route": "lp-simplex"}
    for i in range(nrows):
        uu[N + i] = F(0)
        z[N + i] = F(0)
    cost = g[:] + [F(0)] * nrows
    status, payload = run_phase(cost, N)
    x = x_of(z[:ny])
    if status == "unbounded":
        enter, s, w = payload
        dz = [F(0)] * N
        dz[enter] = s
        for i in range(nrows):
            if basis[i] < N:
                dz[basis[i]] = -s * w[i]
        ray = []
        for j in range(m["n"]):
            v = F(0)
            for (yi, cf) in tr["ymap"][j]:
                v += cf * dz[yi]
            ray.append(v)
        return {"status": "unbounded", "x": x, "ray": ray,
                "objective": objective(m, x), "route": "lp-simplex"}
    pi = payload
    sign = F(1) if m["sense"] == "min" else F(-1)
    duals = [sign * rows[i][3] * pi[i] for i in range(nrows)]
    reduced = []
    for j in range(m["n"]):
        reduced.append(m["c"][j] - sum((duals[i] * m["A"][i][j]
                                        for i in range(m["m"])), F(0)))
    bound_duals = {}
    for j in range(m["n"]):
        if m["ub"][j] is not None and x[j] == m["ub"][j]:
            bound_duals[j] = reduced[j]
    rhs_ranges = []
    x_B = [z[basis[i]] for i in range(nrows)]
    for r in range(nrows):
        alpha = rows[r][3]
        lo, hi = None, None
        for i in range(nrows):
            coef = alpha * Binv[i][r]
            bv = basis[i]
            if coef > 0:
                cand = m["b"][r] - x_B[i] / coef
                lo = cand if lo is None else max(lo, cand)
                if uu[bv] is not None:
                    cand2 = m["b"][r] + (uu[bv] - x_B[i]) / coef
                    hi = cand2 if hi is None else min(hi, cand2)
            elif coef < 0:
                cand = m["b"][r] - x_B[i] / coef
                hi = cand if hi is None else min(hi, cand)
                if uu[bv] is not None:
                    cand2 = m["b"][r] + (uu[bv] - x_B[i]) / coef
                    lo = cand2 if lo is None else max(lo, cand2)
        rhs_ranges.append((lo, hi))
    return {"status": "optimal", "x": x, "objective": objective(m, x),
            "duals": duals, "bound_duals": bound_duals,
            "reduced_costs": reduced, "rhs_ranges": rhs_ranges,
            "route": "lp-simplex"}



# ---------------------------------------------------------------- CLI

def _jsonable(v):
    if isinstance(v, Fraction):
        return str(v.numerator) if v.denominator == 1 else \
            f"{v.numerator}/{v.denominator}"
    if isinstance(v, dict):
        return {k: _jsonable(x) for k, x in v.items()
                if k not in ("standard_form", "basis", "pi")}
    if isinstance(v, (list, tuple)):
        return [_jsonable(x) for x in v]
    return v


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: ilp.py model.json")
    with open(sys.argv[1], encoding="utf-8") as fh:
        model = json.load(fh)
    print(json.dumps(_jsonable(solve(model)), indent=2))
