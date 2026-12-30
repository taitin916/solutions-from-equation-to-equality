#!/usr/bin/env python3
"""Circle 5b: river rule with second number L (late capacity).
Python 3.12, stdlib only. Frozen rule: buy information iff
k <= H/4 - L, else defer. Coefficients (a=0.25, b=1.0) in the family
k <= a*H - b*L were chosen on the separate calibration grid below and
frozen in DECLARATION-EN.md before the main run. Calibration also
computes oracle ceilings by number groups. Guarantee is an acceptance
condition only (fallback to blind).
"""
import argparse, csv, itertools, json, math, sys
from collections import defaultdict

A_COEF, B_COEF = 0.25, 1.0
ORACLE_GROUPS = (("H","k"),("k","L"),("H","k","L"),("H","k","d","L"))
KS = (0, 1, 2, 3, 5, 8, 10, 15, 20)
STRATS = ("blind", "always_info", "always_defer", "old_rule", "new_rule", "nomination")

def delivered(H, B, p, f, x, extra=0):
    if p * x + extra > B:
        return 0, B
    afford = (B - extra - p * x) // f
    d = min(H, x, afford)
    return d, extra + p * x + f * d

def blind(H, B, p, fees):
    best = None
    for x in range(H + 1):
        if p * x > B: break
        outs = [delivered(H, B, p, f, x) for f in fees]
        o = [a[0] for a in outs]; ws = max(a[1] for a in outs)
        key = (tuple(sorted(o)), -ws)
        if best is None or key > best[0]:
            best = (key, o, ws)
    _, o, ws = best
    return dict(outcomes=o, guarantee=min(o), worst_spend=ws)

def informed(H, B, p, fees, k):
    outs, spends = [], []
    for f in fees:
        best = None
        for x in range(H + 1):
            if p * x + k > B: break
            d, s = delivered(H, B, p, f, x, k)
            if best is None or (d, -s) > best[0]:
                best = ((d, -s), d, s)
        outs.append(best[1]); spends.append(best[2])
    return dict(outcomes=outs, guarantee=min(outs), worst_spend=max(spends))

def defer(H, B, p, fees, d_prem, L):
    best = None
    for x in range(H + 1):
        if p * x > B: break
        outs, spends = [], []
        for f in fees:
            bf = None
            for y in range(min(L, H - x) + 1):
                pc = p * x + (p + d_prem) * y
                if pc > B: break
                dlv = min(H, x + y, (B - pc) // f)
                spend = pc + f * dlv
                if bf is None or (dlv, -spend) > bf[0]:
                    bf = ((dlv, -spend), dlv, spend)
            outs.append(bf[1]); spends.append(bf[2])
        ws = max(spends)
        key = (tuple(sorted(outs)), -ws)
        if best is None or key > best[0]:
            best = (key, outs, ws)
    _, o, ws = best
    return dict(outcomes=o, guarantee=min(o), worst_spend=ws)

def accepted(arm, blind_res):
    if arm["guarantee"] >= blind_res["guarantee"]:
        return arm, False
    return blind_res, True

def oracle_ceiling(rows, keys):
    """Best aggregate info/defer choice knowing only the given numbers.
    Rows carry info/defer mean fractions (calibration) or, for main rows,
    always_info/always_defer fields mapped by caller."""
    g = defaultdict(list)
    for r in rows:
        g[tuple(r[x] for x in keys)].append(r)
    return sum(max(sum(r["info"] for r in rs),
                   sum(r["defer"] for r in rs)) for rs in g.values()) / len(rows)

def calibration_rows():
    """Separate calibration grid: same H sizes, disjoint p/fee-sets/t."""
    rows = []
    for H in (10, 20, 40):
        Ls = sorted({1, math.ceil(H / 10), math.ceil(H / 4)})
        for p, fees, t, k, d, L in itertools.product(
                (5, 7), ([2, 3, 5], [3, 5, 6]), (0.90, 1.02),
                KS, (0, 1, 2, 3), Ls):
            B = round(H * (p + fees[1]) * t)
            b = blind(H, B, p, fees)
            info, _ = accepted(informed(H, B, p, fees, k), b)
            dfr, _ = accepted(defer(H, B, p, fees, d, L), b)
            rows.append(dict(H=H, k=k, d=d, L=L,
                             info=sum(info["outcomes"]) / (3 * H),
                             defer=sum(dfr["outcomes"]) / (3 * H)))
    return rows

def calibration():
    ok = True
    H, B, p, fees = 10, 100, 6, [3, 4, 5]
    b = blind(H, B, p, fees); i0 = informed(H, B, p, fees, 0)
    df = defer(H, B, p, fees, 0, 1)
    checks = [("blind guarantee 9", b["guarantee"] == 9),
              ("free info 10/10/9", i0["outcomes"] == [10, 10, 9]),
              ("defer 10/10/9", df["outcomes"] == [10, 10, 9])]
    rows = calibration_rows()
    for keys in ORACLE_GROUPS:
        print(f"calibration oracle ceiling {'+'.join(keys)}: "
              f"{oracle_ceiling(rows, keys):.6f}")
    scores = {}
    for a in (0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35):
        for b in (0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0):
            scores[(a, b)] = sum(
                r["info"] if r["k"] <= a * r["H"] - b * r["L"] else r["defer"]
                for r in rows) / len(rows)
    best = max(scores, key=lambda ab: scores[ab])
    old = sum(r["info"] if r["k"] <= r["H"] / 10 else r["defer"]
              for r in rows) / len(rows)
    checks.append((f"calibration grid {len(rows)} scenarios, "
                   f"best (a,b) {best} score {scores[best]:.6f} "
                   f"vs old rule {old:.6f}",
                   best == (A_COEF, B_COEF) and scores[best] > old))
    for name, passed in checks:
        print(f"calibration: {name}: {'PASS' if passed else 'FAIL'}")
        ok = ok and passed
    return ok

def main_run():
    rows = []
    for H in (10, 20, 40):
        Ls = sorted({1, math.ceil(H / 10), math.ceil(H / 4)})
        for p, fees, t, k, d_prem, L in itertools.product(
                (4, 6, 8), ([3, 4, 5], [2, 4, 6], [4, 5, 8]),
                (0.85, 0.95, 1.00, 1.05), KS, (0, 1, 2, 3), Ls):
            B = round(H * (p + fees[1]) * t)
            b = blind(H, B, p, fees)
            info_raw = informed(H, B, p, fees, k)
            dfr_raw = defer(H, B, p, fees, d_prem, L)
            free = informed(H, B, p, fees, 0)
            info, _ = accepted(info_raw, b)
            dfr, _ = accepted(dfr_raw, b)
            old_raw = info_raw if k <= H / 10 else dfr_raw
            old, _ = accepted(old_raw, b)
            new_choice = "info" if k <= H / 4 - L else "defer"
            new_raw = info_raw if new_choice == "info" else dfr_raw
            new, new_filtered = accepted(new_raw, b)
            nom = max((b, info, dfr),
                      key=lambda a: (sum(a["outcomes"]),
                                     tuple(sorted(a["outcomes"])),
                                     -a["worst_spend"]))
            res = dict(blind=b, always_info=info, always_defer=dfr,
                       old_rule=old, new_rule=new, nomination=nom)
            row = dict(H=H, p=p, fees="-".join(map(str, fees)), t=t, B=B,
                       k=k, d=d_prem, L=L, new_choice=new_choice,
                       new_filtered=int(new_filtered),
                       new_raw_guarantee=new_raw["guarantee"],
                       free_mean_frac=round(sum(free["outcomes"]) / (3 * H), 6))
            for s in STRATS:
                row[f"{s}_mean_frac"] = round(sum(res[s]["outcomes"]) / (3 * H), 6)
                row[f"{s}_guarantee"] = res[s]["guarantee"]
            rows.append(row)
    return rows

def summarize(rows):
    n = len(rows)
    censored = 1 - sum(r["free_mean_frac"] for r in rows) / n
    agg = {}
    for s in STRATS:
        mean = sum(r[f"{s}_mean_frac"] for r in rows) / n
        agg[s] = dict(mean_served=round(mean, 6), delta=round(1 - mean, 6),
                      censored_fraction=round(censored, 6))
    old = agg["old_rule"]["mean_served"]; new = agg["new_rule"]["mean_served"]
    ceil = agg["nomination"]["mean_served"]; gap = ceil - old
    closure = (new - old) / gap if gap else 0.0
    violations = sum(1 for r in rows
                     if r["new_rule_guarantee"] < r["blind_guarantee"])
    raw_violations = sum(1 for r in rows
                         if r["new_raw_guarantee"] < r["blind_guarantee"])
    # Oracle ceilings by number groups on the main grid (declared
    # in advance in DECLARATION-EN.md from calibration + prior grid).
    mapped = [dict(H=r["H"], k=r["k"], d=r["d"], L=r["L"],
                   info=r["always_info_mean_frac"],
                   defer=r["always_defer_mean_frac"]) for r in rows]
    diag = {"+".join(keys): round(oracle_ceiling(mapped, keys), 6)
            for keys in ORACLE_GROUPS}
    return dict(
        scenarios=n, rule="k <= H/4 - L", strategies=agg,
        gap_old_to_ceiling=round(gap, 6),
        new_minus_old=round(new - old, 6),
        gap_closure_fraction=round(closure, 6),
        quarter_gap_target_mean=round(old + gap / 4, 6),
        guarantee_violations=violations,
        raw_choice_guarantee_below_blind=raw_violations,
        new_filtered_share=round(sum(r["new_filtered"] for r in rows) / n, 6),
        P1=dict(closes_at_least_quarter=closure >= 0.25,
                losing_triggered=closure < 0.25),
        P2=dict(no_guarantee_violation=violations == 0,
                losing_triggered=violations > 0),
        oracle_ceilings_main_grid=diag)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--calibration", action="store_true")
    ap.add_argument("--out-prefix", default="results")
    args = ap.parse_args()
    if args.calibration:
        sys.exit(0 if calibration() else 1)
    if not calibration():
        print("calibration failed; main run refused", file=sys.stderr)
        sys.exit(1)
    rows = main_run(); summary = summarize(rows)
    with open(f"{args.out_prefix}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    with open(f"{args.out_prefix}.json", "w") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
