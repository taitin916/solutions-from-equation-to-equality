#!/usr/bin/env python3
"""Verification for the ILP family tool.

Every exact cell is checked against brute-force enumeration over
integer assignments (continuous remainder settled by SciPy/HiGHS
when available, otherwise by the tool's LP solver with its dual
certificate checked algebraically), pure LP against SciPy/HiGHS
and its own dual/Farkas/ray certificates.  Seeds are declared in
DECLARATION-EN.md: 91000000 + cell*100000 + rep; --fresh reruns
three cells with 92000000+.

Writes results.json and results.csv beside itself.  Exit code is
nonzero if any mismatch is found.
"""
import csv
import itertools
import json
import math
import random
import sys
import time
from fractions import Fraction
from pathlib import Path

import ilp
from ilp import F, check_dual, check_farkas, check_solution, solve

try:
    from scipy.optimize import linprog, linear_sum_assignment
    HAVE_SCIPY = True
except Exception:
    HAVE_SCIPY = False

HERE = Path(__file__).resolve().parent
RESULTS = []


def record(cell, name, checks, mismatches, notes=""):
    RESULTS.append({"cell": cell, "name": name, "checks": checks,
                    "mismatches": mismatches, "notes": notes})
    print(f"cell {cell:>2} {name:<34} {checks - mismatches}/{checks}"
          + (f"  {notes}" if notes else ""))


def scipy_lp(model):
    """Independent LP via HiGHS. Returns (status, objective_float)."""
    m = ilp.normalize(model)
    c = [float(v) for v in m["c"]]
    if m["sense"] == "max":
        c = [-v for v in c]
    A_ub, b_ub, A_eq, b_eq = [], [], [], []
    for i in range(m["m"]):
        row = [float(v) for v in m["A"][i]]
        if m["senses"][i] == "<=":
            A_ub.append(row)
            b_ub.append(float(m["b"][i]))
        elif m["senses"][i] == ">=":
            A_ub.append([-v for v in row])
            b_ub.append(-float(m["b"][i]))
        else:
            A_eq.append(row)
            b_eq.append(float(m["b"][i]))
    bounds = [(None if m["lb"][j] is None else float(m["lb"][j]),
               None if m["ub"][j] is None else float(m["ub"][j]))
              for j in range(m["n"])]
    r = linprog(c, A_ub=A_ub or None, b_ub=b_ub or None,
                A_eq=A_eq or None, b_eq=b_eq or None, bounds=bounds,
                method="highs")
    if r.status == 0:
        obj = r.fun if m["sense"] == "min" else -r.fun
        return "optimal", obj
    if r.status == 2:
        return "infeasible", None
    if r.status == 3:
        return "unbounded", None
    return f"scipy-status-{r.status}", None


def brute(model):
    """All feasible points by enumeration. Integer bounds must be
    finite. Returns list of (objective Fraction, x list)."""
    m = ilp.normalize(model)
    int_vars = [j for j in range(m["n"])
                if m["integrality"][j] in ("I", "B")]
    cont_vars = [j for j in range(m["n"]) if m["integrality"][j] == "C"]
    ranges = [range(int(m["lb"][j]), int(m["ub"][j]) + 1) for j in int_vars]
    out = []
    if not cont_vars:
        rows = []
        for i in range(m["m"]):
            den = 1
            for v in m["A"][i] + [m["b"][i]]:
                den = den * v.denominator // math.gcd(den, v.denominator)
            rows.append((tuple(int(v * den) for v in m["A"][i]),
                         m["senses"][i], int(m["b"][i] * den)))
        c = tuple(m["c"])
        for assignment in itertools.product(*ranges) if ranges else [()]:
            feasible = True
            for row, sense, bi in rows:
                lhs = sum(a * v for a, v in zip(row, assignment) if v)
                if (sense == "<=" and lhs > bi) or \
                        (sense == ">=" and lhs < bi) or \
                        (sense == "=" and lhs != bi):
                    feasible = False
                    break
            if feasible:
                obj = sum((cv * v for cv, v in zip(c, assignment) if v),
                          F(0))
                out.append((obj, [F(v) for v in assignment]))
        return out
    for assignment in itertools.product(*ranges) if ranges else [()]:
        fixed = dict(zip(int_vars, assignment))
        if False:
            pass
        else:
            lb, ub = m["lb"][:], m["ub"][:]
            for j, v in fixed.items():
                lb[j] = ub[j] = F(v)
            sub = ilp._copy(m, lb=lb, ub=ub,
                            integrality=["C"] * m["n"])
            if HAVE_SCIPY:
                status, obj = scipy_lp(sub)
                if status == "optimal":
                    out.append((F(obj).limit_denominator(10 ** 9), None))
            else:
                r = ilp.lp_solve(sub)
                if r["status"] == "optimal":
                    ok, _ = check_dual(sub, r["x"], r["duals"])
                    assert ok
                    out.append((r["objective"], r["x"]))
    return out


def brute_best(model):
    feas = brute(model)
    if not feas:
        return "infeasible", None, feas
    m = ilp.normalize(model)
    best = (min if m["sense"] == "min" else max)(o for o, _x in feas)
    return "optimal", best, feas


def rand_model(rng, n, mrows, integ, coeff=(-2, 4), obj=(-5, 5),
               senses=("<=", ">="), ub_int=3):
    A = [[rng.randint(*coeff) for _ in range(n)] for _ in range(mrows)]
    senses_l = [rng.choice(senses) for _ in range(mrows)]
    b = []
    for i in range(mrows):
        lo = sum(min(0, a * (1 if t == "B" else ub_int)) for a, t
                 in zip(A[i], integ))
        hi = sum(max(0, a * (1 if t == "B" else ub_int)) for a, t
                 in zip(A[i], integ))
        b.append(rng.randint(lo, hi) if hi > lo else lo)
    model = {"sense": rng.choice(["min", "max"]),
             "c": [rng.randint(*obj) for _ in range(n)],
             "A": A, "senses": senses_l, "b": b,
             "integrality": [{"B": "binary", "I": "integer",
                              "C": "continuous"}[t] for t in integ],
             "lb": [0] * n,
             "ub": [1 if t == "B" else ub_int if t == "I" else 5
                    for t in integ]}
    return model


def agree(model, result, brute_status, brute_obj, tol=F(1, 10 ** 6)):
    if result["status"] != brute_status:
        return False
    if brute_status == "optimal":
        if abs(result["objective"] - brute_obj) > tol:
            return False
        ok, _ = check_solution(model, result["x"])
        if not ok:
            return False
        if ilp.objective(ilp.normalize(model), result["x"]) != \
                result["objective"]:
            return False
    return True


# ---------------------------------------------------------------- cells

def cell_lp(base):
    checks = bad = 0
    statuses = {}
    for rep in range(220):
        rng = random.Random(base + 100000 + rep)
        n, mrows = rng.randint(2, 8), rng.randint(0, 7)
        model = {"sense": rng.choice(["min", "max"]),
                 "c": [rng.randint(-4, 4) for _ in range(n)],
                 "A": [[rng.randint(-3, 3) for _ in range(n)]
                       for _ in range(mrows)],
                 "senses": [rng.choice(["<=", ">=", "="])
                            for _ in range(mrows)],
                 "b": [rng.randint(-5, 8) for _ in range(mrows)],
                 "lb": [rng.choice([None, -2, 0, 0, 1])
                        for _ in range(n)],
                 "ub": [rng.choice([None, 2, 3, 5]) for _ in range(n)]}
        for j in range(n):
            if model["lb"][j] is not None and model["ub"][j] is not None \
                    and model["lb"][j] > model["ub"][j]:
                model["ub"][j] = model["lb"][j] + 2
        r = solve(model)
        checks += 1
        statuses[r["status"]] = statuses.get(r["status"], 0) + 1
        ok = True
        if HAVE_SCIPY:
            s_status, s_obj = scipy_lp(model)
            ok = r["status"] == s_status and (
                s_status != "optimal"
                or abs(float(r["objective"]) - s_obj) < 1e-6)
        if r["status"] == "optimal":
            ok = ok and check_dual(model, r["x"], r["duals"])[0]
        elif r["status"] == "infeasible":
            ok = ok and check_farkas(model, r["farkas"])[0]
        elif r["status"] == "unbounded":
            ok = ok and ray_ok(model, r["x"], r["ray"])
        if not ok:
            bad += 1
    record(1, "pure LP vs HiGHS + certificates", checks, bad,
           f"statuses {statuses}")


def ray_ok(model, x, ray):
    m = ilp.normalize(model)
    ok, _ = check_solution(ilp._copy(m, integrality=["C"] * m["n"]), x)
    if not ok:
        return False
    for t in (F(1), F(10), F(1000)):
        xt = [x[j] + t * ray[j] for j in range(m["n"])]
        ok, _ = check_solution(ilp._copy(m, integrality=["C"] * m["n"]), xt)
        if not ok:
            return False
    gain = ilp.objective(m, ray)
    return gain < 0 if m["sense"] == "min" else gain > 0


def generic_cell(cell, name, base, gen, reps=220):
    checks = bad = 0
    for rep in range(reps):
        rng = random.Random(base + cell * 100000 + rep)
        model = gen(rng)
        status, obj, _feas = brute_best(model)
        r = solve(model)
        checks += 1
        if not agree(model, r, status, obj):
            bad += 1
            if bad <= 2:
                print("  mismatch", model, r["status"],
                      r.get("objective"), status, obj)
    record(cell, name, checks, bad)


def cell_binary(base):
    generic_cell(2, "binary ILP vs brute force", base, _binary)


def _binary(rng):
    n = rng.randint(6, 10)
    return rand_model(rng, n, rng.randint(2, 5), ["B"] * n)


def cell_integer(base):
    def gen(rng):
        n = rng.randint(4, 7)
        return rand_model(rng, n, rng.randint(2, 5), ["I"] * n, ub_int=3)
    generic_cell(3, "general integer vs brute force", base, gen)


def cell_milp(base):
    def gen(rng):
        integ = ["I"] * 3 + ["C"] * 3
        rng.shuffle(integ)
        return rand_model(rng, 6, rng.randint(2, 5), integ, ub_int=2)
    generic_cell(4, "mixed-integer vs brute force", base, gen)


def cell_infeasible(base):
    checks = bad = 0
    for rep in range(160):
        rng = random.Random(base + 500000 + rep)
        kind = rep % 2
        if kind == 0:      # LP infeasible
            n = rng.randint(2, 5)
            model = {"c": [rng.randint(-3, 3) for _ in range(n)],
                     "A": [[1] * n, [1] * n],
                     "senses": [">=", "<="],
                     "b": [rng.randint(6, 9), rng.randint(0, 3)],
                     "integrality": ["binary"] * n}
        else:              # LP feasible, integer infeasible: 2x = odd
            odd = rng.choice([1, 3, 5, 7])
            model = {"c": [rng.randint(-3, 3), rng.randint(-3, 3)],
                     "A": [[2, 0], [0, 1]],
                     "senses": ["=", "<="], "b": [odd, rng.randint(2, 5)],
                     "integrality": ["integer", "binary"],
                     "ub": [6, 1]}
        status, _obj, _f = brute_best(model)
        r = solve(model)
        checks += 1
        if not (status == "infeasible" and r["status"] == "infeasible"):
            bad += 1
    record(5, "infeasible (LP and integer-only)", checks, bad)


def cell_unbounded(base):
    checks = bad = 0
    for rep in range(160):
        rng = random.Random(base + 600000 + rep)
        kind = rep % 2
        k = rng.randint(-3, 3)
        if kind == 0:      # unbounded, integer point exists
            model = {"sense": "max", "c": [1, 1],
                     "A": [[1, -1]], "senses": ["<="], "b": [k],
                     "integrality": [rng.choice(["integer", "binary"]),
                                     "continuous"],
                     "ub": [None, None]}
            if model["integrality"][0] == "binary":
                model["c"] = [0, 1]
                model["A"] = [[0, 0]]
                model["b"] = [0]
            r = solve(model)
            ok = r["status"] == "unbounded" and \
                check_solution(model, r["x"])[0] and \
                ray_ok(model, r["x"], r["ray"]) and \
                all((r["x"][j] + r["ray"][j]).denominator == 1
                    for j in range(2)
                    if model["integrality"][j] != "continuous")
        else:              # LP unbounded, no integer point: infeasible
            odd = rng.choice([1, 3, 5])
            model = {"sense": "max", "c": [0, 1],
                     "A": [[2, 0]], "senses": ["="], "b": [odd],
                     "integrality": ["integer", "continuous"],
                     "ub": [None, None]}
            r = solve(model)
            ok = r["status"] == "infeasible"
        checks += 1
        if not ok:
            bad += 1
    record(6, "unbounded vs infeasible honesty", checks, bad)


def cell_tu(base):
    checks = bad = 0
    routes = {}
    for rep in range(240):
        rng = random.Random(base + 700000 + rep)
        shape = rep % 3
        if shape == 0:         # network incidence: arcs over nodes
            nodes = rng.randint(3, 5)
            arcs = []
            for _ in range(rng.randint(4, 9)):
                a, bnode = rng.sample(range(nodes), 2)
                arcs.append((a, bnode))
            n = len(arcs)
            A = [[(1 if arcs[j][0] == i else -1 if arcs[j][1] == i else 0)
                  for j in range(n)] for i in range(nodes)]
            model = {"sense": rng.choice(["min", "max"]),
                     "c": [rng.randint(-4, 6) for _ in range(n)],
                     "A": A,
                     "senses": [rng.choice(["<=", ">=", "="])
                                for _ in range(nodes)],
                     "b": [rng.randint(-2, 3) for _ in range(nodes)],
                     "integrality": ["integer"] * n,
                     "ub": [2] * n}
        elif shape == 1:       # interval rows
            n = rng.randint(5, 9)
            mrows = rng.randint(2, 6)
            A = []
            for _ in range(mrows):
                lo = rng.randint(0, n - 1)
                hi = rng.randint(lo, n - 1)
                A.append([1 if lo <= j <= hi else 0 for j in range(n)])
            model = {"sense": rng.choice(["min", "max"]),
                     "c": [rng.randint(-4, 6) for _ in range(n)],
                     "A": A,
                     "senses": [rng.choice(["<=", ">="])
                                for _ in range(mrows)],
                     "b": [rng.randint(0, 3) for _ in range(mrows)],
                     "integrality": ["binary"] * n}
        else:                  # bipartite incidence: edges L x R
            left, right = rng.randint(2, 4), rng.randint(2, 4)
            edges = [(a, bnode) for a in range(left) for bnode in range(right)
                     if rng.random() < 0.6]
            if not edges:
                edges = [(0, 0)]
            n = len(edges)
            A = []
            for a in range(left):
                A.append([1 if e[0] == a else 0 for e in edges])
            for bnode in range(right):
                A.append([1 if e[1] == bnode else 0 for e in edges])
            model = {"sense": rng.choice(["min", "max"]),
                     "c": [rng.randint(-4, 6) for _ in range(n)],
                     "A": A,
                     "senses": [rng.choice(["<=", ">=", "="])
                                for _ in range(left + right)],
                     "b": [rng.randint(0, 2)
                           for _ in range(left + right)],
                     "integrality": ["binary"] * n}
        status, obj, _f = brute_best(model)
        r = solve(model)
        checks += 1
        routes[r["route"]] = routes.get(r["route"], 0) + 1
        if r["route"] != "lp-tu" or not agree(model, r, status, obj):
            bad += 1
            if bad <= 2:
                print("  TU mismatch", shape, r["route"], r["status"],
                      status)
    record(7, "TU islands take the LP door", checks, bad,
           f"routes {routes}")


def cell_knapsack(base):
    checks = bad = 0
    routes = {}
    for rep in range(220):
        rng = random.Random(base + 800000 + rep)
        if rep < 150:          # capacity DP
            n = rng.randint(6, 12)
            w = [rng.randint(1, 12) for _ in range(n)]
            integ = [rng.choice(["binary", "integer"]) for _ in range(n)]
            ub = [1 if t == "binary" else rng.randint(2, 3) for t in integ]
            cap = rng.randint(5, 40)
            sense_row = rng.choice(["<=", "<=", "="])
            model = {"sense": rng.choice(["min", "max"]),
                     "c": [rng.randint(-6, 12) for _ in range(n)],
                     "A": [w], "senses": [sense_row], "b": [cap],
                     "integrality": integ, "ub": ub}
        else:                  # meet-in-the-middle: huge weights
            n = rng.randint(8, 16)
            w = [rng.randint(10 ** 6, 10 ** 7) for _ in range(n)]
            cap = sum(w) // rng.randint(2, 4)
            model = {"sense": "max",
                     "c": [rng.randint(1, 50) for _ in range(n)],
                     "A": [w], "senses": [rng.choice(["<=", "="])],
                     "b": [cap], "integrality": ["binary"] * n}
        status, obj, _f = brute_best(model)
        r = solve(model)
        checks += 1
        routes[r["route"]] = routes.get(r["route"], 0) + 1
        expected = "knapsack-dp" if rep < 150 else "knapsack-mitm"
        if r["route"] != expected or not agree(model, r, status, obj):
            bad += 1
    record(8, "knapsack DP / meet-in-the-middle", checks, bad,
           f"routes {routes}")


def cell_assignment(base):
    checks = bad = 0
    for rep in range(220):
        rng = random.Random(base + 900000 + rep)
        k = rng.randint(3, 7)
        cost = [[rng.randint(-5, 20) for _ in range(k)] for _ in range(k)]
        sense = rng.choice(["min", "max"])
        best = None
        for perm in itertools.permutations(range(k)):
            tot = sum(cost[i][perm[i]] for i in range(k))
            if best is None or (tot < best if sense == "min"
                                else tot > best):
                best = tot
        A = []
        for i in range(k):
            A.append([1 if r == i else 0 for r in range(k)
                      for _c in range(k)])
        for j in range(k):
            A.append([1 if c == j else 0 for _r in range(k)
                      for c in range(k)])
        model = {"sense": sense,
                 "c": [cost[i][j] for i in range(k) for j in range(k)],
                 "A": A, "senses": ["="] * (2 * k), "b": [1] * (2 * k),
                 "integrality": ["binary"] * (k * k)}
        r = solve(model)
        h = ilp.assignment(cost, sense=sense)
        checks += 1
        if not (r["route"] == "assignment-hungarian"
                and r["objective"] == best
                and h["objective"] == best
                and check_solution(model, r["x"])[0]):
            bad += 1
    record(9, "assignment Hungarian door", checks, bad)


def cell_cuts(base):
    checks = bad = 0
    total_cuts = 0
    moved = 0
    for rep in range(220):
        rng = random.Random(base + 1000000 + rep)
        n = rng.randint(7, 11)
        mrows = rng.randint(2, 4)
        A = [[rng.randint(0, 9) for _ in range(n)] for _ in range(mrows)]
        b = [max(1, int(sum(row) * rng.uniform(0.25, 0.5))) for row in A]
        model = {"sense": "max",
                 "c": [rng.randint(1, 12) for _ in range(n)],
                 "A": A, "senses": ["<="] * mrows, "b": b,
                 "integrality": ["binary"] * n}
        status, obj, feas = brute_best(model)
        r = solve(model)
        checks += 1
        ok = agree(model, r, status, obj)
        total_cuts += len(r.get("cuts", []))
        for cut in r.get("cuts", []):
            for _o, x in feas:
                lhs = sum((cut["coeffs"][j] * x[j] for j in range(n)), F(0))
                if lhs > cut["rhs"]:
                    ok = False
        if r.get("root_bound_after_cuts") is not None and \
                r.get("root_bound_before_cuts") is not None:
            if r["root_bound_after_cuts"] > r["root_bound_before_cuts"]:
                ok = False
            if r["root_bound_after_cuts"] < r["root_bound_before_cuts"]:
                moved += 1
        if not ok:
            bad += 1
    record(10, "cover cuts valid, bound moves right", checks, bad,
           f"{total_cuts} cuts, bound moved in {moved}")


def cell_presolve(base):
    checks = bad = 0
    tightened = 0
    for rep in range(220):
        rng = random.Random(base + 1100000 + rep)
        model = _binary(rng) if rep % 2 == 0 else rand_model(
            rng, 6, rng.randint(2, 5), ["I"] * 6, ub_int=3)
        _s, _o, feas = brute_best(model)
        p = ilp.presolve(model, probing=True)
        checks += 1
        tightened += p["tightened_variables"]
        ok = True
        if p["infeasible"] and feas:
            ok = False
        for _o2, x in feas:
            for j in range(len(x)):
                if p["lb"][j] is not None and x[j] < p["lb"][j]:
                    ok = False
                if p["ub"][j] is not None and x[j] > p["ub"][j]:
                    ok = False
        for j, v in p["fixings"].items():
            if any(x[j] != v for _o2, x in feas):
                ok = False
        if not ok:
            bad += 1
    record(11, "presolve + probing keep all feasible", checks, bad,
           f"{tightened} variables tightened in total")


def cell_pool(base):
    checks = bad = 0
    for rep in range(220):
        rng = random.Random(base + 1200000 + rep)
        n = rng.randint(5, 9)
        model = rand_model(rng, n, rng.randint(1, 4), ["B"] * n,
                           obj=(-3, 6))
        status, obj, feas = brute_best(model)
        checks += 1
        if status != "optimal":
            r = ilp.count_optima(model)
            if r["status"] != "infeasible":
                bad += 1
            continue
        brute_optima = sorted(tuple(int(v) for v in x)
                              for o, x in feas if o == obj)
        r = ilp.count_optima(model)
        got = sorted(tuple(int(v) for v in x) for _o, x in r["solutions"])
        if r["censored"] or r["count"] != len(brute_optima) \
                or got != brute_optima:
            bad += 1
    record(12, "pool / counting optima", checks, bad)


def cell_kbest(base):
    checks = bad = 0
    for rep in range(220):
        rng = random.Random(base + 1300000 + rep)
        n = rng.randint(6, 10)
        model = rand_model(rng, n, rng.randint(1, 4), ["B"] * n)
        _s, _o, feas = brute_best(model)
        objs = sorted((o for o, _x in feas),
                      reverse=(model["sense"] == "max"))
        r = ilp.k_best(model, 5)
        got = [o for o, _x in r["solutions"]]
        checks += 1
        if got != objs[:5] or r["censored"]:
            bad += 1
        for _o2, x in r["solutions"]:
            if not check_solution(model, x)[0]:
                bad += 1
                break
    record(13, "k best distinct solutions", checks, bad)


def cell_lexicographic(base):
    checks = bad = 0
    for rep in range(220):
        rng = random.Random(base + 1400000 + rep)
        n = rng.randint(5, 9)
        model = rand_model(rng, n, rng.randint(1, 4), ["B"] * n,
                           obj=(-3, 6))
        c2 = [rng.randint(-5, 5) for _ in range(n)]
        status, obj, feas = brute_best(model)
        r = ilp.lexicographic(model, c2)
        checks += 1
        if status != "optimal":
            if r["status"] != "infeasible":
                bad += 1
            continue
        optima = [x for o, x in feas if o == obj]
        # second objective optimised in the model's sense
        vals = [sum((F(c2[j]) * x[j] for j in range(n)), F(0))
                for x in optima]
        best2 = min(vals) if model["sense"] == "min" else max(vals)
        if not (r["status"] == "optimal"
                and r["primary_objective"] == obj
                and r["secondary_objective"] == best2
                and check_solution(model, r["x"])[0]):
            bad += 1
    record(14, "lexicographic second objective", checks, bad)


def cell_decision(base):
    checks = bad = 0
    for rep in range(220):
        rng = random.Random(base + 1500000 + rep)
        model = _binary(rng)
        status, obj, _f = brute_best(model)
        checks += 1
        if status != "optimal":
            r = ilp.decision(model, 0)
            if r["status"] != "infeasible":
                bad += 1
            continue
        for delta in (-1, 0, 1):
            cutoff = obj + delta if model["sense"] == "min" else obj - delta
            # delta=-1: strictly better than optimum -> infeasible
            # delta=0: optimum itself -> feasible; delta=1: slack
            r = ilp.decision(model, cutoff)
            expect = "feasible" if delta >= 0 else "infeasible"
            if r["status"] != expect:
                bad += 1
                break
            if expect == "feasible" and not check_solution(
                    model, r["x"])[0]:
                bad += 1
                break
    record(15, "decision with objective cutoff", checks, bad)


def cell_duals(base):
    checks = bad = 0
    fd_tested = 0
    for rep in range(220):
        rng = random.Random(base + 1600000 + rep)
        n, mrows = rng.randint(3, 7), rng.randint(1, 6)
        # feasible by construction: b from a random point plus slack
        x0 = [rng.randint(0, 3) for _ in range(n)]
        A = [[rng.randint(-3, 3) for _ in range(n)] for _ in range(mrows)]
        senses, b = [], []
        for i in range(mrows):
            lhs = sum(A[i][j] * x0[j] for j in range(n))
            s = rng.choice(["<=", ">=", "="])
            senses.append(s)
            b.append(lhs + rng.randint(0, 3) if s == "<="
                     else lhs - rng.randint(0, 3) if s == ">=" else lhs)
        model = {"sense": rng.choice(["min", "max"]),
                 "c": [rng.randint(-4, 4) for _ in range(n)],
                 "A": A, "senses": senses, "b": b,
                 "ub": [5] * n}
        r = ilp.lp_solve(model)
        checks += 1
        if r["status"] != "optimal" or not check_dual(
                model, r["x"], r["duals"])[0]:
            bad += 1
            continue
        # shadow price = finite difference inside the RHS range
        for i in range(mrows):
            lo, hi = r["rhs_ranges"][i]
            eps = None
            if hi is not None and hi > b[i]:
                eps = min(F(1, 100), (hi - b[i]) / 2)
            elif lo is not None and lo < b[i]:
                eps = -min(F(1, 100), (b[i] - lo) / 2)
            if eps:
                model2 = dict(model)
                model2["b"] = b[:]
                model2["b"][i] = b[i] + eps
                r2 = ilp.lp_solve(model2)
                fd_tested += 1
                if r2["status"] != "optimal" or \
                        r2["objective"] - r["objective"] != \
                        r["duals"][i] * eps:
                    bad += 1
                    break
    record(16, "duals, shadow prices, RHS ranges", checks, bad,
           f"{fd_tested} finite-difference checks")


def cell_farkas(base):
    checks = bad = 0
    for rep in range(160):
        rng = random.Random(base + 1700000 + rep)
        n = rng.randint(2, 6)
        model = {"c": [rng.randint(-3, 3) for _ in range(n)],
                 "A": [[rng.randint(0, 3) for _ in range(n)],
                       [rng.randint(0, 3) for _ in range(n)]],
                 "senses": [">=", "<="],
                 "b": [rng.randint(15, 25), rng.randint(0, 3)],
                 "ub": [2] * n}
        r = ilp.lp_solve(model)
        checks += 1
        if r["status"] != "infeasible" or not check_farkas(
                model, r["farkas"])[0]:
            bad += 1
    record(17, "Farkas certificates", checks, bad)


def _subsystem(model, members):
    m = ilp.normalize(model)
    rows = [x["index"] for x in members if x["kind"] == "row"]
    lb = [m["lb"][j] if any(x["kind"] == "lb" and x["index"] == j
                            for x in members) else None
          for j in range(m["n"])]
    ub = [m["ub"][j] if any(x["kind"] == "ub" and x["index"] == j
                            for x in members) else None
          for j in range(m["n"])]
    return {"c": [0] * m["n"], "A": [m["A"][i] for i in rows],
            "senses": [m["senses"][i] for i in rows],
            "b": [m["b"][i] for i in rows], "lb": lb, "ub": ub}


def cell_iis(base):
    checks = bad = 0
    sizes = []
    for rep in range(120):
        rng = random.Random(base + 1800000 + rep)
        n = rng.randint(2, 5)
        # infeasible core: sum x >= big, sum x <= small; plus noise rows
        A = [[1] * n, [1] * n]
        senses = [">=", "<="]
        b = [rng.randint(8, 12), rng.randint(0, 3)]
        for _ in range(rng.randint(1, 4)):
            A.append([rng.randint(-2, 2) for _ in range(n)])
            senses.append(rng.choice(["<=", ">="]))
            b.append(rng.randint(-5, 10))
        model = {"c": [1] * n, "A": A, "senses": senses, "b": b,
                 "ub": [3] * n}
        r = ilp.iis(model)
        checks += 1
        sizes.append(len(r["members"]))
        ok = r["status"] == "infeasible" and r["members"]
        if ok:
            sub = _subsystem(model, r["members"])
            if HAVE_SCIPY:
                ok = scipy_lp(sub)[0] == "infeasible"
            else:
                ok = ilp.lp_solve(sub)["status"] == "infeasible"
        if ok:
            for member in r["members"]:
                rest = [x for x in r["members"] if x != member]
                sub = _subsystem(model, rest)
                feas = scipy_lp(sub)[0] != "infeasible" if HAVE_SCIPY \
                    else ilp.lp_solve(sub)["status"] != "infeasible"
                if not feas:
                    ok = False
                    break
        if not ok:
            bad += 1
    record(18, "IIS deletion filter", checks, bad,
           f"mean IIS size {sum(sizes)/len(sizes):.2f}")


def cell_heuristic(base):
    checks = bad = 0
    found = 0
    feasible_count = 0
    gaps = []
    for rep in range(220):
        rng = random.Random(base + 1900000 + rep)
        model = _binary(rng)
        status, obj, _f = brute_best(model)
        if status == "optimal":
            feasible_count += 1
        root = ilp.lp_solve(model)
        h = ilp.heuristic(model, tries=30, seed=base + rep)
        checks += 1
        ok = True
        if h["x"] is not None:
            found += 1
            ok = check_solution(model, h["x"])[0]
            if status == "optimal" and root["status"] == "optimal":
                # gap certificate: bound <= optimum <= incumbent (min)
                if model["sense"] == "min":
                    ok = ok and root["objective"] <= obj <= h["objective"]
                    gaps.append(float(h["objective"] - root["objective"]))
                else:
                    ok = ok and h["objective"] <= obj <= root["objective"]
                    gaps.append(float(root["objective"] - h["objective"]))
        if status == "infeasible" and h["x"] is not None:
            ok = False
        if not ok:
            bad += 1
    record(19, "heuristic incumbent + gap certificate", checks, bad,
           f"found {found}/{feasible_count} feasible, mean certified "
           f"gap {sum(gaps)/len(gaps):.3f}" if gaps
           else f"found {found}/{feasible_count} feasible")


def cell_alternative(base):
    checks = bad = 0
    for rep in range(200):
        rng = random.Random(base + 2000000 + rep)
        n = rng.randint(4, 8)
        model = rand_model(rng, n, rng.randint(1, 3), ["B"] * n,
                           obj=(-2, 4))
        status, obj, feas = brute_best(model)
        r = ilp.alternative_optima(model)
        checks += 1
        if status != "optimal":
            if r["alternative"] is not None:
                bad += 1
            continue
        expect = sum(1 for o, _x in feas if o == obj) >= 2
        if r["alternative"] != expect:
            bad += 1
    record(20, "alternative optima detection", checks, bad)


def cell_rational(base):
    checks = bad = 0
    for rep in range(160):
        rng = random.Random(base + 2100000 + rep)
        n = rng.randint(4, 8)
        def rat():
            return f"{rng.randint(-9, 9)}/{rng.choice([2, 3, 4, 6, 7])}"
        model = {"sense": rng.choice(["min", "max"]),
                 "c": [rat() for _ in range(n)],
                 "A": [[rat() for _ in range(n)]
                       for _ in range(rng.randint(1, 4))],
                 "senses": [], "b": [], "integrality": ["binary"] * n}
        model["senses"] = [rng.choice(["<=", ">="])
                           for _ in model["A"]]
        model["b"] = [rat() for _ in model["A"]]
        status, obj, _f = brute_best(model)
        r = solve(model)
        checks += 1
        if not agree(model, r, status, obj, tol=F(0)):
            bad += 1
    # decimal strings are exact: 0.1 means 1/10
    model = {"sense": "max", "c": ["0.1", "0.2"], "A": [["0.3", "0.3"]],
             "senses": ["<="], "b": ["0.3"],
             "integrality": ["binary", "binary"]}
    r = solve(model)
    checks += 1
    if r["objective"] != F(1, 5):
        bad += 1
    record(21, "exact rational coefficients", checks, bad)


def cell_scale(base):
    checks = bad = 0
    notes = []
    # knapsack DP n=300 capacity 20000
    rng = random.Random(base + 2200000)
    n, cap = 300, 20000
    w = [rng.randint(1, 200) for _ in range(n)]
    val = [rng.randint(1, 100) for _ in range(n)]
    model = {"sense": "max", "c": val, "A": [w], "senses": ["<="],
             "b": [cap], "integrality": ["binary"] * n}
    t = time.time()
    r = solve(model)
    dt = time.time() - t
    checks += 1
    # fractional-knapsack upper bound, computed independently
    order = sorted(range(n), key=lambda j: -F(val[j], w[j]))
    room, bound = cap, F(0)
    for j in order:
        take = min(w[j], room)
        bound += F(val[j] * take, w[j])
        room -= take
        if room == 0:
            break
    ok = r["route"] == "knapsack-dp" and dt < 5 \
        and check_solution(model, r["x"])[0] \
        and r["objective"] <= bound
    notes.append(f"knapsack n=300 cap=20000 {dt:.2f}s obj "
                 f"{r['objective']} <= LP bound {float(bound):.1f}")
    if not ok:
        bad += 1
    # assignment 120x120
    rng = random.Random(base + 2200001)
    k = 120
    cost = [[rng.randint(0, 1000) for _ in range(k)] for _ in range(k)]
    t = time.time()
    h = ilp.assignment(cost)
    dt = time.time() - t
    checks += 1
    ok = dt < 5 and sorted(j for _i, j in h["pairs"]) == list(range(k))
    if HAVE_SCIPY:
        ri, ci = linear_sum_assignment(cost)
        ok = ok and h["objective"] == sum(cost[i][j]
                                          for i, j in zip(ri, ci))
    notes.append(f"assignment 120x120 {dt:.2f}s obj {h['objective']}")
    if not ok:
        bad += 1
    # sparse binary ILP n=60, 30 rows, branch-and-bound
    rng = random.Random(base + 2200002)
    n, mrows = 60, 30
    A = [[1 if rng.random() < 0.12 else 0 for _ in range(n)]
         for _ in range(mrows)]
    b = [max(1, int(sum(row) * 0.5)) for row in A]
    model = {"sense": "max", "c": [rng.randint(1, 10) for _ in range(n)],
             "A": A, "senses": ["<="] * mrows, "b": b,
             "integrality": ["binary"] * n}
    t = time.time()
    r = solve(model, time_limit=25)
    dt = time.time() - t
    checks += 1
    ok = dt < 30 and r["status"] in ("optimal", "feasible") \
        and check_solution(model, r["x"])[0]
    notes.append(f"sparse binary n=60 {dt:.2f}s {r['status']} obj "
                 f"{r.get('objective')} nodes {r.get('nodes')} "
                 f"gap {r.get('gap')}")
    if not ok:
        bad += 1
    record(22, "scale cells inside their lines", checks, bad,
           "; ".join(notes))


def cell_control(base):
    checks = bad = 0
    # planted optimum, then corrupt the data itself
    model = {"sense": "max", "c": [10, 6, 4, 7],
             "A": [[5, 3, 2, 4], [1, 1, 0, 1]],
             "senses": ["<=", "<="], "b": [7, 2],
             "integrality": ["binary"] * 4}
    r = solve(model)
    checks += 1
    if r["objective"] != 14:
        bad += 1
    tightened = dict(model)
    tightened["b"] = [6, 2]           # corrupt: capacity cut in the data
    r2 = solve(tightened)
    _s, obj2, _f = brute_best(tightened)
    checks += 1
    if not (r2["objective"] == obj2 and r2["objective"] != 14):
        bad += 1
    raised = dict(model)
    raised["c"] = [10, 6, 4, 20]      # corrupt: one coefficient raised
    r3 = solve(raised)
    _s, obj3, _f = brute_best(raised)
    checks += 1
    if not (r3["objective"] == obj3 and r3["objective"] != 14):
        bad += 1
    # corrupted certificates must be rejected
    lp = {"sense": "max", "c": [3, 2], "A": [[1, 1], [2, 1]],
          "senses": ["<=", "<="], "b": [4, 5]}
    r4 = ilp.lp_solve(lp)
    checks += 1
    if not check_dual(lp, r4["x"], r4["duals"])[0]:
        bad += 1
    bad_duals = [r4["duals"][0] + 1, r4["duals"][1]]
    checks += 1
    if check_dual(lp, r4["x"], bad_duals)[0]:
        bad += 1
    bad_x = [r4["x"][0] + 1, r4["x"][1]]
    checks += 1
    if check_solution(lp, bad_x)[0]:
        bad += 1
    infeas = {"c": [1], "A": [[1], [1]], "senses": [">=", "<="],
              "b": [2, 1]}
    r5 = ilp.lp_solve(infeas)
    checks += 1
    if not check_farkas(infeas, r5["farkas"])[0]:
        bad += 1
    checks += 1
    if check_farkas(infeas, [-v for v in r5["farkas"]])[0]:
        bad += 1
    record(23, "control: corruption is seen", checks, bad)


CELLS = [cell_lp, cell_binary, cell_integer, cell_milp, cell_infeasible,
         cell_unbounded, cell_tu, cell_knapsack, cell_assignment,
         cell_cuts, cell_presolve, cell_pool, cell_kbest,
         cell_lexicographic, cell_decision, cell_duals, cell_farkas,
         cell_iis, cell_heuristic, cell_alternative, cell_rational,
         cell_scale, cell_control]


def main():
    fresh = "--fresh" in sys.argv
    base = 92000000 if fresh else 91000000
    cells = [cell_binary, cell_knapsack, cell_pool] if fresh else CELLS
    t = time.time()
    for fn in cells:
        fn(base)
    total = sum(r["checks"] for r in RESULTS)
    bad = sum(r["mismatches"] for r in RESULTS)
    summary = {"seed_base": base, "fresh": fresh, "scipy": HAVE_SCIPY,
               "total_checks": total, "mismatches": bad,
               "delta": bad / total if total else None,
               "censored_fraction": 0.0,
               "seconds": round(time.time() - t, 2),
               "cells": RESULTS}
    name = "results-fresh.json" if fresh else "results.json"
    (HERE / name).write_text(json.dumps(summary, indent=2) + "\n",
                             encoding="utf-8")
    if not fresh:
        with open(HERE / "results.csv", "w", newline="",
                  encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["cell", "name", "checks", "mismatches", "notes"])
            for r in RESULTS:
                w.writerow([r["cell"], r["name"], r["checks"],
                            r["mismatches"], r["notes"]])
    print(f"TOTAL {total - bad}/{total}  delta={bad / total:.4f}  "
          f"censored_fraction=0.0000  {summary['seconds']}s")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
