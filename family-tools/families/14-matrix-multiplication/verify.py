#!/usr/bin/env python3
"""Verify the matrix-multiplication tool against independent references.

Every number in REPORT-AR.md comes from this file. References are written
separately from the tool: a plain triple loop, brute-force
parenthesizations, exact Fraction arithmetic, and direct definitions.
Writes results.json and results.csv beside itself.
"""
import csv
import json
import random
import statistics
import time
from fractions import Fraction
from pathlib import Path

import matrix_mult as mm

HERE = Path(__file__).resolve().parent
cells = []


def record(name, checked, mismatches, note=""):
    cells.append({"cell": name, "checked": checked,
                  "mismatches": mismatches,
                  "delta": mismatches / checked if checked else 0.0,
                  "censored_fraction": 0.0, "note": note})
    print(f"{name}: {checked - mismatches}/{checked} ok {note}")


# ------------------------------------------------------- independent refs
def ref_mul(A, B):
    m, k, n = len(A), len(B), len(B[0])
    return [[sum(A[i][t] * B[t][j] for t in range(k))
             for j in range(n)] for i in range(m)]


def ref_matvec(A, x):
    return [sum(a * b for a, b in zip(row, x)) for row in A]


def rand_mat(rng, m, n, lo=-9, hi=9, density=1.0):
    return [[rng.randint(lo, hi) if rng.random() < density else 0
             for _ in range(n)] for _ in range(m)]


def median_time(fn, reps=5):
    times = []
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


# ------------------------------------------------------------ cell 1 router
def cell_router():
    checked = bad = 0
    doors = {}
    for rep in range(240):
        rng = random.Random(75000000 + 100000 + rep)
        kind = rep % 6
        n = rng.randint(3, 10)
        B = rand_mat(rng, n, rng.randint(2, 8))
        if kind == 0:
            A = [[0] * n for _ in range(rng.randint(2, 8))]
            B = rand_mat(rng, n, len(B[0]))
        elif kind == 1:
            A = mm.identity(n)
        elif kind == 2:
            A = [[rng.randint(-9, 9) if i == j else 0 for j in range(n)]
                 for i in range(n)]
        elif kind == 3:
            perm = list(range(n)); rng.shuffle(perm)
            A = [[1 if perm[i] == j else 0 for j in range(n)]
                 for i in range(n)]
        elif kind == 4:
            A = rand_mat(rng, rng.randint(2, 9), n, density=0.05)
            B = rand_mat(rng, n, len(B[0]), density=0.05)
        else:
            A = rand_mat(rng, rng.randint(2, 9), n)
        info = mm.classify(A, B)
        doors[info["door"]] = doors.get(info["door"], 0) + 1
        checked += 1
        if mm.multiply(A, B) != ref_mul(A, B):
            bad += 1
    record("1-router", checked, bad, f"doors={doors}")
    return doors


# ------------------------------------------------------- cell 2 certificate
def cell_certificate():
    checked = bad = caught = 0
    for rep in range(200):
        rng = random.Random(75000000 + 200000 + rep)
        m, k, n = (rng.randint(2, 12) for _ in range(3))
        A, B = rand_mat(rng, m, k), rand_mat(rng, k, n)
        C = ref_mul(A, B)
        checked += 1
        v = mm.verify_product(A, B, C, trials=20, seed=rep)
        if not (v["verified"] and v["exact_residual"] == 0):
            bad += 1
        D = [row[:] for row in C]
        D[rng.randrange(m)][rng.randrange(n)] += rng.choice([-3, -1, 1, 4])
        if not mm.freivalds(A, B, D, trials=20, seed=10000 + rep) \
                and mm.exact_residual(A, B, D) > 0:
            caught += 1
    record("2-certificate", checked, bad,
           f"corrupted caught {caught}/200 at k=20")
    return caught


# ------------------------------------------------------------- cell 3 chain
def ref_chain_cost(dims, i, j):
    if i == j:
        return 0
    return min(ref_chain_cost(dims, i, s) + ref_chain_cost(dims, s + 1, j)
               + dims[i] * dims[s + 1] * dims[j + 1]
               for s in range(i, j))


def cell_chain():
    checked = bad = 0
    for rep in range(220):
        rng = random.Random(75000000 + 300000 + rep)
        count = rng.randint(2, 7)
        dims = [rng.randint(1, 12) for _ in range(count + 1)]
        mats = [rand_mat(rng, dims[i], dims[i + 1], -5, 5)
                for i in range(count)]
        cost, _ = mm.chain_order(dims)
        product, cost2 = mm.chain_multiply(mats)
        seq = mats[0]
        for M in mats[1:]:
            seq = ref_mul(seq, M)
        left = sum(dims[0] * dims[i] * dims[i + 1]
                   for i in range(1, count)) if count > 1 else 0
        # left-to-right cost, computed honestly step by step
        rows, left = dims[0], 0
        for i in range(1, count):
            left += rows * dims[i] * dims[i + 1]
        checked += 1
        if cost != ref_chain_cost(dims, 0, count - 1) or cost2 != cost \
                or product != seq or cost > left:
            bad += 1
    record("3-chain", checked, bad)


# ------------------------------------------------------------ cell 4 sparse
def cell_sparse():
    checked = bad = 0
    for rep in range(220):
        rng = random.Random(75000000 + 400000 + rep)
        m, k, n = (rng.randint(2, 14) for _ in range(3))
        A = rand_mat(rng, m, k, density=rng.choice([0.05, 0.2, 0.5]))
        B = rand_mat(rng, k, n, density=rng.choice([0.05, 0.2, 0.5]))
        x = [rng.randint(-9, 9) for _ in range(k)]
        checked += 1
        if mm.csr_matvec(mm.to_csr(A), x) != ref_matvec(A, x) \
                or mm.csr_to_dense(mm.csr_matmat(mm.to_csr(A), mm.to_csr(B))) != ref_mul(A, B) \
                or mm.csr_dense(mm.to_csr(A), B) != ref_mul(A, B) \
                or mm.csr_to_dense(mm.to_csr(A)) != A:
            bad += 1
    record("4-sparse", checked, bad)


# -------------------------------------------------------- cell 5 structured
def cell_structured():
    checked = bad = 0
    for rep in range(220):
        rng = random.Random(75000000 + 500000 + rep)
        n = rng.randint(2, 12)
        B = rand_mat(rng, n, rng.randint(2, 9))
        S = rand_mat(rng, n, n)
        d = [rng.randint(-9, 9) for _ in range(n)]
        diag = [[d[i] if i == j else 0 for j in range(n)] for i in range(n)]
        perm = list(range(n)); rng.shuffle(perm)
        P = [[1 if perm[i] == j else 0 for j in range(n)] for i in range(n)]
        A = rand_mat(rng, rng.randint(2, 10), n)
        bw = rng.randint(0, 3)
        band = [[rng.randint(-9, 9) if abs(i - j) <= bw else 0
                 for j in range(n)] for i in range(n)]
        x = [rng.randint(-9, 9) for _ in range(n)]
        checked += 1
        if mm.diagonal_multiply(d, B, "left") != ref_mul(diag, B) \
                or mm.diagonal_multiply(d, S, "right") != ref_mul(S, diag) \
                or mm.permutation_multiply(P, B, "left") != ref_mul(P, B) \
                or mm.permutation_multiply(P, S, "right") != ref_mul(S, P) \
                or mm.gram(A) != ref_mul(mm.transpose(A), A) \
                or mm.banded_matvec(band, x) != ref_matvec(band, x):
            bad += 1
    record("5-structured", checked, bad)


# --------------------------------------------------------- cell 6 semirings
def cell_semirings():
    checked = bad = 0
    for rep in range(220):
        rng = random.Random(75000000 + 600000 + rep)
        m, k, n = (rng.randint(2, 12) for _ in range(3))
        A = [[rng.randint(0, 1) for _ in range(k)] for _ in range(m)]
        B = [[rng.randint(0, 1) for _ in range(n)] for _ in range(k)]
        ref_bool = [[1 if any(A[i][t] and B[t][j] for t in range(k)) else 0
                     for j in range(n)] for i in range(m)]
        TA = [[rng.choice([rng.randint(0, 20), float("inf")])
               for _ in range(k)] for _ in range(m)]
        TB = [[rng.choice([rng.randint(0, 20), float("inf")])
               for _ in range(n)] for _ in range(k)]
        ref_trop = [[min(TA[i][t] + TB[t][j] for t in range(k))
                     for j in range(n)] for i in range(m)]
        p = rng.choice([2, 3, 5, 7, 97])
        MA, MB = rand_mat(rng, m, k), rand_mat(rng, k, n)
        ref_mod = [[v % p for v in row] for row in ref_mul(MA, MB)]
        checked += 1
        if mm.boolean_multiply(A, B) != ref_bool \
                or mm.tropical_multiply(TA, TB) != ref_trop \
                or mm.mod_multiply(MA, MB, p) != ref_mod:
            bad += 1
    record("6-semirings", checked, bad)


# ---------------------------------------------------------- cell 7 low-rank
def cell_lowrank():
    checked = bad = 0
    for rep in range(220):
        rng = random.Random(75000000 + 700000 + rep)
        m, r, n = rng.randint(2, 12), rng.randint(1, 4), rng.randint(2, 9)
        U, V = rand_mat(rng, m, r, -5, 5), rand_mat(rng, m, r, -5, 5)
        B = rand_mat(rng, m, n, -5, 5)
        x = [rng.randint(-9, 9) for _ in range(m)]
        full = ref_mul(U, mm.transpose(V))
        shift = [[full[i][j] + (1 if i == j else 0) for j in range(m)]
                 for i in range(m)]
        checked += 1
        if mm.lowrank_apply(U, V, B) != ref_mul(full, B) \
                or mm.lowrank_shift_apply(U, V, x) != ref_matvec(shift, x):
            bad += 1
    record("7-lowrank", checked, bad)


# --------------------------------------------------------- cell 8 Kronecker
def cell_kronecker():
    checked = bad = 0
    for rep in range(220):
        rng = random.Random(75000000 + 800000 + rep)
        m, n, p, q = (rng.randint(1, 6) for _ in range(4))
        A, B = rand_mat(rng, m, n, -5, 5), rand_mat(rng, p, q, -5, 5)
        ref = [[A[i][j] * B[s][t] for j in range(n) for t in range(q)]
                for i in range(m) for s in range(p)]
        x = [rng.randint(-9, 9) for _ in range(n * q)]
        checked += 1
        if mm.kronecker(A, B) != ref \
                or mm.kronecker_matvec(A, B, x) != ref_matvec(ref, x):
            bad += 1
    record("8-kronecker", checked, bad)


# ------------------------------------------------------------ cell 9 powers
def cell_powers():
    checked = bad = 0
    for rep in range(220):
        rng = random.Random(75000000 + 900000 + rep)
        n = rng.randint(1, 8)
        A = rand_mat(rng, n, n, -3, 3)
        e = rng.randint(0, 12)
        ref = mm.identity(n)
        for _ in range(e):
            ref = ref_mul(ref, A)
        d = [rng.randint(-3, 3) for _ in range(n)]
        diag = [[d[i] if i == j else 0 for j in range(n)] for i in range(n)]
        big = mm.mat_pow(diag, 1000)
        ref_big = [[d[i] ** 1000 if i == j else 0 for j in range(n)]
                   for i in range(n)]
        checked += 1
        if mm.mat_pow(A, e) != ref or big != ref_big:
            bad += 1
    record("9-powers", checked, bad)


# ---------------------------------------------- cell 10 circulant / Toeplitz
def cell_circulant_toeplitz():
    checked = bad = 0
    for rep in range(220):
        rng = random.Random(75000000 + 1000000 + rep)
        n = rng.randint(1, 14)
        c = [rng.randint(-9, 9) for _ in range(n)]
        x = [rng.randint(-9, 9) for _ in range(n)]
        circ = [[c[(j - i) % n] for j in range(n)] for i in range(n)]
        col = [rng.randint(-9, 9) for _ in range(n)]
        row = [col[0]] + [rng.randint(-9, 9) for _ in range(n - 1)]
        toep = [[col[i - j] if i >= j else row[j - i]
                 for j in range(n)] for i in range(n)]
        checked += 1
        if mm.circulant_matvec(c, x) != ref_matvec(circ, x) \
                or mm.toeplitz_matvec(col, row, x) != ref_matvec(toep, x):
            bad += 1
    record("10-circulant-toeplitz", checked, bad)


# ---------------------------------------------------- cell 11 float stability
def cell_float():
    checked = worse = 0
    naive_err, pairwise_err, kahan_err = [], [], []
    for rep in range(200):
        rng = random.Random(75000000 + 1100000 + rep)
        tiny = rng.randint(20, 200)
        u = [1e16] + [1.0] * tiny + [-1e16]
        v = [1.0] * len(u)
        exact = sum(Fraction(a) * Fraction(b) for a, b in zip(u, v))
        for fn, errs in [(mm.dot_naive, naive_err),
                         (mm.dot_pairwise, pairwise_err),
                         (mm.dot_kahan, kahan_err)]:
            errs.append(abs(Fraction(fn(u, v)) - exact))
        checked += 1
        if kahan_err[-1] > naive_err[-1]:
            worse += 1
    med = lambda e: float(statistics.median(e))
    record("11-float-stability", checked, worse,
           f"median |error| naive={med(naive_err)} "
           f"pairwise={med(pairwise_err)} kahan={med(kahan_err)}")
    return {"naive": med(naive_err), "pairwise": med(pairwise_err),
            "kahan": med(kahan_err), "kahan_worse": worse}


# ---------------------------------------------------------- cell 12 Strassen
def cell_strassen():
    checked = bad = 0
    for rep in range(220):
        rng = random.Random(75000000 + 1200000 + rep)
        n = rng.choice([1, 2, 3, 5, 8, 13, 14, 16, 17, 21, 32, 33])
        A, B = rand_mat(rng, n, n, -5, 5), rand_mat(rng, n, n, -5, 5)
        checked += 1
        if mm.strassen(A, B, threshold=4) != ref_mul(A, B):
            bad += 1
    counter = [0]
    rng = random.Random(75000000 + 1200999)
    A, B = rand_mat(rng, 64, 64, -5, 5), rand_mat(rng, 64, 64, -5, 5)
    mm.strassen(A, B, threshold=16, counter=counter)
    counted = mm.strassen_multiplications(64, threshold=16)
    record("12-strassen", checked, bad,
           f"n=64 multiplications {counter[0]} (formula {counted}) "
           f"vs naive {64 ** 3}, ratio {counter[0] / 64 ** 3:.4f}")
    return counter[0], counted


# ----------------------------------------------------- cell 13 blocked / ikj
def cell_blocked():
    checked = bad = 0
    for rep in range(220):
        rng = random.Random(75000000 + 1300000 + rep)
        m, k, n = (rng.randint(1, 14) for _ in range(3))
        A, B = rand_mat(rng, m, k), rand_mat(rng, k, n)
        ref = ref_mul(A, B)
        checked += 1
        if mm.multiply_ikj(A, B) != ref \
                or mm.multiply_blocked(A, B, block=rng.choice([1, 3, 32])) != ref \
                or mm.multiply_naive(A, B) != ref:
            bad += 1
    record("13-blocked-ikj", checked, bad)


# ------------------------------------------- cell 14 dense / matvec / outer
def cell_dense():
    checked = bad = 0
    for rep in range(240):
        rng = random.Random(75000000 + 1400000 + rep)
        m, k, n = (rng.randint(1, 14) for _ in range(3))
        A, B = rand_mat(rng, m, k), rand_mat(rng, k, n)
        x = [rng.randint(-9, 9) for _ in range(k)]
        u = [rng.randint(-9, 9) for _ in range(m)]
        ref_outer = [[a * b for b in x] for a in u]
        frac_A = [[Fraction(v, 3) for v in row] for row in A]
        checked += 1
        if mm.multiply(A, B) != ref_mul(A, B) \
                or mm.matvec(A, x) != ref_matvec(A, x) \
                or mm.outer(u, x) != ref_outer \
                or mm.multiply(frac_A, B) != ref_mul(frac_A, B):
            bad += 1
    record("14-dense", checked, bad)


# ------------------------------------------------------- performance cells
def performance():
    out = {}
    rng = random.Random(75000000 + 1500000)
    A = rand_mat(rng, 180, 180, -5, 5)
    B = rand_mat(rng, 180, 180, -5, 5)
    t_ijk = median_time(lambda: mm.multiply_naive(A, B))
    t_ikj = median_time(lambda: mm.multiply_ikj(A, B))
    t_blk = median_time(lambda: mm.multiply_blocked(A, B))
    out["dense180"] = {"ijk_s": t_ijk, "ikj_s": t_ikj, "blocked_s": t_blk,
                       "ikj_ratio": t_ikj / t_ijk}
    print("dense n=180:", out["dense180"])

    for density in (0.01, 0.50):
        rng = random.Random(75000000 + 1600000 + int(density * 100))
        A = rand_mat(rng, 300, 300, -5, 5, density=density)
        B = rand_mat(rng, 300, 300, -5, 5, density=density)
        csrA, csrB = mm.to_csr(A), mm.to_csr(B)
        t_csr = median_time(lambda: mm.csr_matmat(csrA, csrB))
        t_dense = median_time(lambda: mm.multiply_ikj(A, B))
        out[f"sparse300_d{density}"] = {
            "csr_s": t_csr, "dense_ikj_s": t_dense,
            "csr_ratio": t_csr / t_dense}
        print(f"sparse n=300 density={density}:", out[f"sparse300_d{density}"])

    rng = random.Random(75000000 + 1700000)
    A = [[1 if rng.random() < 0.10 else 0 for _ in range(400)]
         for _ in range(400)]
    B = [[1 if rng.random() < 0.10 else 0 for _ in range(400)]
         for _ in range(400)]
    t_bit = median_time(lambda: mm.boolean_multiply(A, B))

    def naive_bool():
        P = mm.multiply_ikj(A, B)
        return [[1 if v else 0 for v in row] for row in P]
    t_naive = median_time(naive_bool)
    out["boolean400"] = {"bitset_s": t_bit, "naive_dense_s": t_naive,
                         "ratio": t_bit / t_naive}
    print("boolean n=400:", out["boolean400"])

    rng = random.Random(75000000 + 1800000)
    A, B = rand_mat(rng, 30, 30, -5, 5), rand_mat(rng, 30, 30, -5, 5)
    x = [rng.randint(-9, 9) for _ in range(900)]
    formed = mm.kronecker(A, B)
    t_formed = median_time(lambda: mm.matvec(formed, x))
    t_unformed = median_time(lambda: mm.kronecker_matvec(A, B, x))
    assert mm.kronecker_matvec(A, B, x) == mm.matvec(formed, x)
    out["kronecker30"] = {"formed_s": t_formed, "unformed_s": t_unformed,
                          "ratio": t_unformed / t_formed}
    print("kronecker 30x30:", out["kronecker30"])

    dims = [200, 2, 200, 2, 200]
    cost, tree = mm.chain_order(dims)
    left, rows = 0, dims[0]
    for i in range(1, len(dims) - 1):
        left += rows * dims[i] * dims[i + 1]
    out["chain_skewed"] = {"dims": dims, "optimal": cost,
                           "left_to_right": left,
                           "ratio": cost / left, "tree": str(tree)}
    print("chain skewed:", out["chain_skewed"])
    return out


def main():
    doors = cell_router()
    caught = cell_certificate()
    cell_chain()
    cell_sparse()
    cell_structured()
    cell_semirings()
    cell_lowrank()
    cell_kronecker()
    cell_powers()
    cell_circulant_toeplitz()
    floats = cell_float()
    strassen_count, strassen_formula = cell_strassen()
    cell_blocked()
    cell_dense()
    perf = performance()

    predictions = {
        "P1_all_cells_exact": all(c["mismatches"] == 0 for c in cells),
        "P2_freivalds_caught_200": caught == 200,
        "P3_strassen_ratio<=0.80": strassen_count / 64 ** 3 <= 0.80,
        "P4_ikj_ratio<=0.60": perf["dense180"]["ikj_ratio"] <= 0.60,
        "P5_sparse_crossover": perf["sparse300_d0.01"]["csr_ratio"] < 1
                               and perf["sparse300_d0.5"]["csr_ratio"] > 1,
        "P6_chain_ratio<=0.20": perf["chain_skewed"]["ratio"] <= 0.20,
        "P7_boolean_ratio<=0.20": perf["boolean400"]["ratio"] <= 0.20,
        "P8_kronecker_ratio<=0.30": perf["kronecker30"]["ratio"] <= 0.30,
        "P9_kahan_median<=naive": floats["kahan"] <= floats["naive"],
    }
    total = sum(c["checked"] for c in cells)
    bad = sum(c["mismatches"] for c in cells)
    results = {"cells": cells, "total_checked": total,
               "total_mismatches": bad, "censored_fraction": 0.0,
               "doors": doors, "corrupted_caught": caught,
               "float_median_errors": floats,
               "strassen_n64_multiplications": strassen_count,
               "strassen_formula": strassen_formula,
               "performance": perf, "predictions": predictions}
    (HERE / "results.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    with open(HERE / "results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["cell", "checked", "mismatches", "delta",
                    "censored_fraction", "note"])
        for c in cells:
            w.writerow([c["cell"], c["checked"], c["mismatches"],
                        c["delta"], c["censored_fraction"], c["note"]])
    print(f"\nTOTAL {total - bad}/{total} ok, censored_fraction 0.0000")
    for name, ok in predictions.items():
        print(f"{name}: {'HELD' if ok else 'LOST'}")


if __name__ == "__main__":
    main()
