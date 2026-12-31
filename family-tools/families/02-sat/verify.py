#!/usr/bin/env python3
"""Verification of the SAT family tool against brute force.
Every number in the report comes from here. Seeds as declared."""
import csv
import itertools
import json
import random
import statistics
import time

import sat_family as sf

ROWS = []


def record(cell, instances, mismatches, seconds, note=""):
    ROWS.append({"cell": cell, "instances": instances,
                 "mismatches": mismatches, "note": note})
    print(f"{cell:34s} n={instances:5d} mismatches={mismatches} "
          f"{seconds:6.2f}s {note}")


def brute_models(cnf, n):
    out = []
    for bits in itertools.product([False, True], repeat=n):
        model = {v + 1: bits[v] for v in range(n)}
        if sf.check_model(cnf, model):
            out.append(model)
    return out


def brute_sat(cnf, n):
    return any(sf.check_model(cnf, {v + 1: bits[v] for v in range(n)})
               for bits in itertools.product([False, True], repeat=n))


def key(model, n):
    return tuple(model[v] for v in range(1, n + 1))


def rand_clause(rng, n, k, pos_max=None, neg_max=None):
    while True:
        vs = rng.sample(range(1, n + 1), k)
        clause = [v if rng.random() < 0.5 else -v for v in vs]
        if pos_max is not None and sum(l > 0 for l in clause) > pos_max:
            continue
        if neg_max is not None and sum(l < 0 for l in clause) > neg_max:
            continue
        return clause


def check_solve_cell(cell, gen, reps=220):
    t0 = time.time()
    bad = 0
    for rep in range(reps):
        rng = random.Random(71000000 + cell * 100000 + rep)
        cnf, n = gen(rng)
        model, route = sf.solve(cnf, n)
        truth = brute_models(cnf, n)
        if (model is None) != (not truth):
            bad += 1
        elif model is not None and not sf.check_model(cnf, model):
            bad += 1
    record(f"cell{cell}", reps, bad, time.time() - t0)
    return bad


def main():
    total_bad = 0

    # --- unasked first: the polynomial islands (cells 1-5)
    total_bad += check_solve_cell(1, lambda r: (
        [rand_clause(r, 12, 2) for _ in range(r.randint(6, 30))], 12))
    total_bad += check_solve_cell(2, lambda r: (
        [rand_clause(r, 12, 3, pos_max=1) for _ in range(r.randint(10, 45))], 12))
    total_bad += check_solve_cell(3, lambda r: (
        [rand_clause(r, 12, 3, neg_max=1) for _ in range(r.randint(10, 45))], 12))

    def renamable_gen(r):
        n = 12
        cnf = [rand_clause(r, n, 3, pos_max=1)
               for _ in range(r.randint(10, 45))]
        flip = {v: r.random() < 0.5 for v in range(1, n + 1)}
        return [[-l if flip[abs(l)] else l for l in c] for c in cnf], n
    total_bad += check_solve_cell(4, renamable_gen)

    # cell 5: XOR-SAT
    t0 = time.time(); bad = 0
    for rep in range(220):
        rng = random.Random(71000000 + 5 * 100000 + rep)
        n = 12
        xors = []
        for _ in range(rng.randint(4, 18)):
            vs = rng.sample(range(1, n + 1), rng.randint(1, 4))
            xors.append(([v if rng.random() < 0.5 else -v for v in vs],
                         rng.randint(0, 1)))
        model, rank = sf.solve_xor(xors, n)
        truth = [m for m in brute_models([], n)
                 if all((sum(m[abs(l)] == (l > 0) for l in lits) % 2)
                        == parity for lits, parity in xors)]
        if (model is None) != (not truth):
            bad += 1
        elif sf.count_xor(xors, n) != len(truth):
            bad += 1
    record("cell5-xor", 220, bad, time.time() - t0); total_bad += bad

    # cell 6: classification vs brute definitions (renamable by search)
    t0 = time.time(); bad = 0
    for rep in range(200):
        rng = random.Random(71000000 + 6 * 100000 + rep)
        n = 9
        cnf = [rand_clause(rng, n, 3) for _ in range(rng.randint(5, 25))]
        info = sf.classify(cnf, n)
        brute_ren = any(
            all(sum(1 for l in c if (l > 0) != flip[abs(l)]) <= 1
                for c in cnf)
            for flip in ({v: b for v, b in zip(range(1, n + 1), bits)}
                         for bits in itertools.product([0, 1], repeat=n)))
        if info["is_renamable_horn"] != brute_ren:
            bad += 1
        if info["is_horn"] != all(sum(l > 0 for l in c) <= 1 for c in cnf):
            bad += 1
    record("cell6-classify", 200, bad, time.time() - t0); total_bad += bad

    # cells 7-15 on general random 3-SAT, brute-force truth
    def general(rng, n=13):
        alpha = rng.uniform(1.5, 6.0)
        return sf.random_ksat(n, round(alpha * n), 3, rng), n

    t0 = time.time(); bad = 0
    for rep in range(220):
        rng = random.Random(71000000 + 7 * 100000 + rep)
        cnf, n = general(rng, 14)
        if sf.count(cnf, n) != len(brute_models(cnf, n)):
            bad += 1
    record("cell7-count", 220, bad, time.time() - t0); total_bad += bad

    t0 = time.time(); bad = 0
    for rep in range(200):
        rng = random.Random(71000000 + 8 * 100000 + rep)
        cnf, n = general(rng)
        got = {key(m, n) for m in sf.enumerate_models(cnf, n)}
        truth = {key(m, n) for m in brute_models(cnf, n)}
        if got != truth:
            bad += 1
    record("cell8-enumerate", 200, bad, time.time() - t0); total_bad += bad

    t0 = time.time(); bad = 0
    for rep in range(200):
        rng = random.Random(71000000 + 9 * 100000 + rep)
        n = 12
        hard = [rand_clause(rng, n, 3) for _ in range(rng.randint(0, 20))]
        soft = [(rand_clause(rng, n, rng.randint(1, 3)),
                 rng.randint(1, 9)) for _ in range(14)]
        got_w, got_m = sf.maxsat(hard, soft, n)
        truth = brute_models(hard, n)
        if not truth:
            if got_m is not None:
                bad += 1
            continue
        want = max(sum(w for c, w in soft if sf.check_model([c], m))
                   for m in truth)
        if got_w != want or not sf.check_model(hard, got_m):
            bad += 1
    record("cell9-maxsat", 200, bad, time.time() - t0); total_bad += bad

    t0 = time.time(); bad = 0; done = 0
    for rep in range(900):
        rng = random.Random(71000000 + 10 * 100000 + rep)
        cnf, n = general(rng)
        if brute_sat(cnf, n):
            continue
        done += 1
        idx = sf.mus(cnf, n)
        core = [cnf[i] for i in idx]
        if brute_sat(core, n):
            bad += 1
        elif any(not brute_sat([c for j, c in enumerate(core)
                                if j != i], n)
                 for i in range(len(core))):
            bad += 1
        if done >= 200:
            break
    record("cell10-mus", done, bad, time.time() - t0); total_bad += bad

    t0 = time.time(); bad = 0; done = 0
    for rep in range(700):
        rng = random.Random(71000000 + 11 * 100000 + rep)
        cnf, n = general(rng)
        truth = brute_models(cnf, n)
        if not truth:
            continue
        done += 1
        want = sorted(v if all(m[v] for m in truth) else -v
                      for v in range(1, n + 1)
                      if len({m[v] for m in truth}) == 1)
        if sorted(sf.backbone(cnf, n)) != want:
            bad += 1
        if key(sf.lex_smallest(cnf, n), n) != min(key(m, n) for m in truth):
            bad += 1
        if done >= 200:
            break
    record("cell11-12-backbone-lex", done, bad, time.time() - t0)
    total_bad += bad

    t0 = time.time(); bad = 0
    for rep in range(200):
        rng = random.Random(71000000 + 13 * 100000 + rep)
        cnf, n = general(rng)
        clause = rand_clause(rng, n, 2)
        truth = brute_models(cnf, n)
        want = all(sf.check_model([clause], m) for m in truth)
        if sf.entails(cnf, clause, n) != want:
            bad += 1
        other = cnf + [clause] if rng.random() < 0.5 else general(rng)[0]
        want_eq = ({key(m, n) for m in truth}
                   == {key(m, n) for m in brute_models(other, n)})
        if sf.equivalent(cnf, other, n) != want_eq:
            bad += 1
    record("cell13-entail-equiv", 200, bad, time.time() - t0)
    total_bad += bad

    # cell 14: exact uniform sampling, frequency check on a known set
    t0 = time.time()
    rng = random.Random(71000000 + 14 * 100000)
    cnf, n = sf.random_ksat(10, 30, 3, rng), 10
    truth = brute_models(cnf, n)
    draws = 4000
    freq = {}
    srng = random.Random(12345)
    for _ in range(draws):
        m = sf.uniform_sample(cnf, n, srng)
        freq[key(m, n)] = freq.get(key(m, n), 0) + 1
    expected = draws / len(truth)
    max_dev = max(abs(freq.get(key(m, n), 0) - expected) / expected
                  for m in truth)
    bad = 0 if max_dev < 0.45 and len(freq) == len(truth) else 1
    record("cell14-uniform-sample", draws, bad, time.time() - t0,
           f"models={len(truth)} max_rel_dev={max_dev:.3f}")
    total_bad += bad

    # cell 15: assumptions
    t0 = time.time(); bad = 0
    for rep in range(220):
        rng = random.Random(71000000 + 15 * 100000 + rep)
        cnf, n = general(rng)
        assum = [v if rng.random() < 0.5 else -v
                 for v in rng.sample(range(1, n + 1), 3)]
        model, _ = sf.solve(cnf, n, assumptions=assum)
        truth = [m for m in brute_models(cnf, n)
                 if all(m[abs(a)] == (a > 0) for a in assum)]
        if (model is None) != (not truth):
            bad += 1
    record("cell15-assumptions", 220, bad, time.time() - t0)
    total_bad += bad

    # islands at n=300 (P2)
    t0 = time.time(); bad = 0; notes = []
    rng = random.Random(71000000 + 1600000)
    island_cases = [
        ("2sat", [rand_clause(rng, 300, 2) for _ in range(1200)], 300),
        ("horn", [rand_clause(rng, 300, 3, pos_max=1)
                  for _ in range(1200)], 300),
        ("dual-horn", [rand_clause(rng, 300, 3, neg_max=1)
                       for _ in range(1200)], 300),
    ]
    flip = {v: rng.random() < 0.5 for v in range(1, 301)}
    island_cases.append(("renamable-horn",
                         [[-l if flip[abs(l)] else l for l in c]
                          for c in island_cases[1][1]], 300))
    for name, cnf, n in island_cases:
        s = time.time()
        model, route = sf.solve(cnf, n)
        dt = time.time() - s
        notes.append(f"{name}:{'SAT' if model else 'UNSAT'}")
        if dt >= 1.0 or "general" in route:
            bad += 1
        if model is not None and not sf.check_model(cnf, model):
            bad += 1
    s = time.time()
    xors = [([v if rng.random() < 0.5 else -v
              for v in rng.sample(range(1, 301), 3)], rng.randint(0, 1))
            for _ in range(1200)]
    model, rank = sf.solve_xor(xors, 300)
    notes.append(f"xor:{'SAT' if model else 'UNSAT'}")
    if time.time() - s >= 1.0:
        bad += 1
    record("islands-n300", 5, bad, time.time() - t0, " ".join(notes))
    total_bad += bad

    # cell 16: general engine at the threshold (P3)
    t0 = time.time(); bad = 0; times = []; sats = 0
    for rep in range(20):
        rng = random.Random(71000000 + 16 * 100000 + rep)
        cnf = sf.random_ksat(40, round(4.26 * 40), 3, rng)
        s = time.time()
        model, route = sf.solve(cnf, 40)
        times.append(time.time() - s)
        sats += model is not None
        if model is not None and not sf.check_model(cnf, model):
            bad += 1
    med = statistics.median(times)
    if med >= 5.0:
        bad += 1
    record("cell16-threshold-n40", 20, bad, time.time() - t0,
           f"sat={sats}/20")
    total_bad += bad

    # cell 17: door prediction, fresh seeds (P4)
    t0 = time.time(); bad = 0; notes = []
    for alpha in (4.26, 5.0):
        pred = sf.door_prediction(28, alpha)
        counts = []
        for rep in range(200):
            rng = random.Random(72000000 + int(alpha * 100) * 10000 + rep)
            key_model = {v: rng.random() < 0.5 for v in range(1, 29)}
            cnf = sf.random_ksat(28, round(alpha * 28), 3, rng,
                                 planted=key_model)
            counts.append(sf.count(cnf, 28))
        med_s = statistics.median(counts)
        ratio = med_s / pred["median_S_lognormal"]
        notes.append(f"a={alpha}: median={med_s} pred="
                     f"{pred['median_S_lognormal']:.1f} ratio={ratio:.3f} "
                     f"mean={statistics.mean(counts):.1f}/"
                     f"{pred['mean_S']:.1f}")
        if not (0.5 <= ratio <= 2.0):
            bad += 1
    record("cell17-door", 400, bad, time.time() - t0, " ".join(notes))
    total_bad += bad

    # cell 18: structured + control (P5)
    t0 = time.time(); bad = 0
    php, n = sf.pigeonhole(7, 6)
    if sf.solve(php, n)[0] is not None:
        bad += 1
    php_sat, n = sf.pigeonhole(6, 6)
    if sf.solve(php_sat, n)[0] is None:
        bad += 1
    tri = [(0, 1), (1, 2), (0, 2)]
    cnf2, n2 = sf.graph_coloring(tri, 2, 3)
    cnf3, n3 = sf.graph_coloring(tri, 3, 3)
    if sf.solve(cnf2, n2)[0] is not None or sf.solve(cnf3, n3)[0] is None:
        bad += 1
    # control: flip one literal in the data; count must change, V sees it
    rng = random.Random(71000000 + 18 * 100000)
    cnf = sf.random_ksat(12, 40, 3, rng)
    before = sf.count(cnf, 12)
    corrupted = [list(c) for c in cnf]
    corrupted[0][0] = -corrupted[0][0]
    after = sf.count(corrupted, 12)
    if before == after:
        bad += 1
    record("cell18-structured-control", 5, bad, time.time() - t0,
           f"count {before}->{after} after one flipped literal")
    total_bad += bad

    summary = {"total_mismatches": total_bad, "rows": ROWS,
               "delta": 0.0 if total_bad == 0 else None,
               "censored_fraction": 0.0}
    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    with open("results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(ROWS[0]))
        w.writeheader()
        w.writerows(ROWS)
    print(f"TOTAL mismatches={total_bad} delta="
          f"{0.0 if total_bad == 0 else 'see rows'} "
          f"censored_fraction=0.0000")
    return 1 if total_bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
