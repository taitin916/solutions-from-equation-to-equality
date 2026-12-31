#!/usr/bin/env python3
"""Audit the Collatz descent-door package.

Checks: expected files, one reservation per paper, final deficiency
sentence, absence of waiting-frame phrases, exact density recomputation,
a cycle-enumeration subset, deliberate errors, results.json consistency,
and MANIFEST.txt SHA-256 hashes. Prints PASS/FAIL per check.
"""
import hashlib
import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

EXPECTED = [
    "SOLUTION-EN.md", "SOLUTION-AR.md", "README-EN.md", "README-AR.md",
    "TRY-AND-AVOID-EN.md", "TRY-AND-AVOID-AR.md",
    "RESERVATIONS-EN.md", "RESERVATIONS-AR.md",
    "RELEASE-NOTES-EN.md", "RELEASE-NOTES-AR.md",
    "verification/solution_witness.py", "verification/heavy_witness.c",
    "verification/cycle_attack.c",
    "verification/cycle_kill.c",
    "verification/divergent_attack.c",
    "verification/cycle_jump.c",
    "verification/record_hunt.c",
    "verification/rivers.c", "verification/archive_entry.py",
    "verification/rivers_deep.c",
    "verification/results.json",
    "verification/audit.py", "MANIFEST.txt",
]

WAITING_PHRASES = [
    "no officially approved proof",
    "not yet proven",
    "still an open problem",
    "waiting for acceptance",
    "لا يوجد برهان رسمي",
    "لم يُثبت بعد",
    "بانتظار القبول",
]

failures = []


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  {detail}" if detail else ""))
    if not ok:
        failures.append(name)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def main():
    for rel in EXPECTED:
        check(f"exists {rel}", os.path.isfile(os.path.join(ROOT, rel)))

    paper_en, paper_ar = read("SOLUTION-EN.md"), read("SOLUTION-AR.md")
    check("EN one reservation", paper_en.count("Reservation, stated once") == 1)
    check("AR one reservation", paper_ar.count("التحفظ، مذكور مرة واحدة") == 1)
    check("EN final deficiency sentence",
          paper_en.rstrip().endswith("My deficiency is that I cannot try this for you, so try it yourself."))
    check("AR final deficiency sentence",
          paper_ar.rstrip().endswith("قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك."))

    md_files = [r for r in EXPECTED if r.endswith(".md")]
    for rel in md_files:
        text = read(rel)
        bad = [p for p in WAITING_PHRASES if p in text]
        check(f"no waiting frame in {rel}", not bad, ",".join(bad))

    spec = importlib.util.spec_from_file_location(
        "witness", os.path.join(ROOT, "verification/solution_witness.py"))
    witness = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(witness)

    density = {r["odd_steps_m"]: r for r in witness.descent_density([100, 200, 500, 1000])}
    check("density m=100 uncertified",
          abs(density[100]["uncertified_density_among_odd"] - 0.0005212830977030538) < 1e-15)
    check("density m=200 uncertified",
          abs(density[200]["uncertified_density_among_odd"] - 1.330502716509835e-06) < 1e-18)

    check("density m=500 uncertified",
          abs(density[500]["uncertified_density_among_odd"] - 6.934934575592425e-14) < 1e-27)
    check("density m=1000 uncertified",
          abs(density[1000]["uncertified_density_among_odd"] - 4.9105934029837144e-26) < 1e-38)

    cycles = witness.cycle_search(8)
    check("cycles m<=8 only trivial", cycles["nontrivial_cycles_found"] == [],
          f"{cycles['valuation_vectors_tested']} vectors")
    check("sigma(27)=111", witness.sigma_naive(27) == 111)
    check("deliberate errors caught",
          all(c["caught"] for c in witness.deliberate_errors()))

    results = json.loads(read("verification/results.json"))
    check("results sigma range headline",
          results["sigma_range"]["n_max"] == 100_000_000
          and results["sigma_range"]["max_stopping_time"] == 949
          and results["sigma_range"]["argmax_stopping_time"] == 63_728_127
          and results["sigma_range"]["cross_validation"]["naive_sample_mismatches"] == 0)
    check("results descent range headline",
          results["descent_range"]["n_max"] == 2_000_000_000_000
          and results["descent_range"]["top_segment"]["max_steps_to_descend"] == 892
          and results["descent_range"]["top_segment"]["argmax_steps_to_descend"] == 12_235_060_455
          and results["descent_range"]["top_segment"]["int128_fallbacks"] == 163)
    check("results cycles headline",
          results["cycles_direct"]["m_le_15_vectors_total"] == 208_338_934
          and results["cycles_direct"]["nontrivial_cycles_found"] == []
          and results["cycle_scan"]["excluded_up_to_m"] == 10_781_273
          and results["cycle_scan"]["first_m_not_excluded"] == 10_781_274
          and results["cycle_scan"]["survivors_m_le_2000000"] == 0)

    # Cycle scan + candidate thinning rechecked at 60-digit precision.
    from decimal import Decimal, getcontext, ROUND_CEILING
    from fractions import Fraction
    import math
    getcontext().prec = 60
    alpha = Decimal(3).ln() / Decimal(2).ln()

    def survivor_count(B, factor):
        coeff = Decimal(1) / (3 * Decimal(B) * Decimal(str(factor)) * Decimal(2).ln())
        count = 0
        first = None
        for m in range(1, 2_000_001):
            gap = (m * alpha).to_integral_value(rounding=ROUND_CEILING) - m * alpha
            if gap <= m * coeff:
                count += 1
                if first is None:
                    first = m
        return count, first

    crude_count, crude_first = survivor_count(10 ** 10, 1)
    harm10_count, _ = survivor_count(10 ** 10, 6 / 5)
    harm100_count, harm100_first = survivor_count(10 ** 11, 6 / 5)
    harm150_count, harm150_first = survivor_count(15 * 10 ** 10, 6 / 5)
    harm850_count, harm850_first = survivor_count(85 * 10 ** 10, 6 / 5)
    check("thinning crude@1e10 = 101, first 190537",
          crude_count == 101 and crude_first == 190_537)
    check("thinning harmonic@1e10 = 84 (lemma kills 17)", harm10_count == 84)
    check("thinning harmonic@1e11 = 13, first 190537",
          harm100_count == 13 and harm100_first == 190_537)
    check("thinning harmonic@1.5e11 = 10, first 190537",
          harm150_count == 10 and harm150_first == 190_537)
    check("thinning harmonic@8.5e11 = 0 at m<=2e6",
          harm850_count == 0 and harm850_first is None)

    # Stern-Brocot: smallest denominator in (log2(3), log2(3 + 1/B)].
    def smallest_denominator(B):
        beta_b = (Decimal(3) + Decimal(1) / Decimal(B)).ln() / Decimal(2).ln()
        lo, hi = Fraction(1, 1), Fraction(2, 1)
        while True:
            med = Fraction(lo.numerator + hi.numerator,
                           lo.denominator + hi.denominator)
            val = Decimal(med.numerator) / med.denominator
            if val <= alpha:
                lo = med
            elif val > beta_b:
                hi = med
            else:
                return med
    check("Stern-Brocot B=1e9 -> 75235/47468",
          smallest_denominator(10 ** 9) == Fraction(75235, 47468))
    check("Stern-Brocot B=1e10 -> 301994/190537",
          smallest_denominator(10 ** 10) == Fraction(301994, 190537))
    check("Stern-Brocot B=2^71 -> 114208327604/72057431991 (literature floor)",
          smallest_denominator(2 ** 71) == Fraction(114208327604, 72057431991))

    # Harmonic-window Stern-Brocot: smallest denominator above log2(3)
    # within alpha + 5/(18*B*ln2) at B = 8.5e11 is the new gate.
    beta_h = alpha + Decimal(5) / (18 * Decimal(85 * 10 ** 10) * Decimal(2).ln())
    lo_f, hi_f = Fraction(1, 1), Fraction(2, 1)
    while True:
        med = Fraction(lo_f.numerator + hi_f.numerator,
                       lo_f.denominator + hi_f.denominator)
        val = Decimal(med.numerator) / med.denominator
        if val <= alpha:
            lo_f = med
        elif val > beta_h:
            hi_f = med
        else:
            break
    check("Stern-Brocot harmonic B=8.5e11 -> 17087915/10781274",
          med == Fraction(17087915, 10781274))

    # Divergent-certificate pricing constants recomputed.
    import math as _math
    _alpha = _math.log2(3)
    _eth = _alpha / (2 * (_alpha - 1))
    _theta = _math.log(_eth)
    _rate = -_theta * _alpha + _math.log(2 * _math.e ** _theta - 1)
    check("divergent density price 0.0549795 nats/step",
          abs(_rate - 0.05497947281081707) < 1e-12)
    _p = 1 / _alpha
    _hb = -(_p * _math.log2(_p) + (1 - _p) * _math.log2(1 - _p))
    check("divergent dimension bound 0.9499555",
          abs(_hb - 0.9499555271883306) < 1e-12)
    _u = _math.log(3) / (_math.log(3) - _math.log(2))
    _th2 = _math.log2(_u) - 1
    _factor = _math.exp(_th2 * _math.log(3) - _math.log(2 ** (_th2 + 1) - 1))
    check("fractional moment contraction 0.9465046",
          abs(_factor - 0.9465045768325842) < 1e-12)
    check("measured tail max 249 odd steps",
          results["divergent_attack"]["measured_tail"]["max_odd_steps_to_descend"] == 249
          and results["divergent_attack"]["S100"]["count_S_le_158"] == 3359)

    # Record holder re-simulated independently.
    def _orbit(n):
        x, steps, S, peak = n, 0, 0, n
        while x >= n and x != 1:
            y = 3 * x + 1
            a = (y & -y).bit_length() - 1
            S += a; steps += 1; peak = max(peak, y); x = y >> a
        return steps, S, peak
    _steps, _S, _peak = _orbit(898696369947)
    check("record holder 347 odd steps, S=551",
          _steps == 347 and _S == 551 and _peak == 791612079014220715456)
    _steps2, _S2, _peak2 = _orbit(14500812391)
    check("previous holder 345 odd steps, S=547",
          _steps2 == 345 and _S2 == 547)

    def _path(n):
        x, out = n, [n]
        while x != 1:
            x = x // 2 if x % 2 == 0 else 3 * x + 1
            out.append(x)
        return out
    _pa, _pb = _path(12235060455), _path(14500812391)
    check("shared orbit merge 61939993558 at steps 8/16, sigma 1184/1192",
          _pa[8] == 61939993558 and _pb[16] == 61939993558
          and len(_pa) - 1 == 1184 and len(_pb) - 1 == 1192)

    manifest = read("MANIFEST.txt").strip().splitlines()
    listed = {}
    for line in manifest:
        digest, rel = line.split(None, 1)
        listed[rel.strip()] = digest
    check("manifest covers all but itself",
          set(listed) == set(EXPECTED) - {"MANIFEST.txt"})
    for rel, digest in listed.items():
        with open(os.path.join(ROOT, rel), "rb") as f:
            actual = hashlib.sha256(f.read()).hexdigest()
        check(f"hash {rel}", actual == digest)

    print("AUDIT", "PASS" if not failures else f"FAIL ({len(failures)})")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
