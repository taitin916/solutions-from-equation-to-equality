/* Heavy witness for the Collatz descent door, version 2.
 *
 * Build:  gcc -O3 -march=native -o heavy_witness heavy_witness.c -lm
 * Run:    ./heavy_witness [sigma_N] [descent_N]
 *         defaults: sigma_N = 100000000, descent_N = 1000000000
 *
 * Four measurements, all from the rule itself:
 *  1. Sigma range: memoised stopping times for n = 1..sigma_N
 *     (same algorithm as solution_witness.py; cross-validated at
 *     N = 10,000,000 against the Python witness, exact agreement).
 *  2. Descent range: every odd n <= descent_N is iterated until it
 *     falls below n (even n falls to n/2 at once). By induction on n
 *     every n <= descent_N reaches 1. No memo table; an overflow
 *     guard aborts loudly instead of wrapping.
 *  3. Direct cycle enumeration: every valuation vector with
 *     m = 13, 14, 15 odd steps and log2(3) < S/m <= 2 is tested
 *     against (2^S - 3^m) * x0 = C(a) exactly in 64-bit integers.
 *     (m <= 12 is enumerated by solution_witness.py.)
 *  4. Cycle scan: a nontrivial cycle has min element > descent_N
 *     (otherwise the descent range carries it to 1), so its average
 *     valuation satisfies log2(3) < S/m <= log2(3 + 1/descent_N).
 *     For each m the only candidate S is ceil(m*log2(3)); the scan
 *     finds the first m for which that candidate is not excluded.
 *     Margins are >= 1.8e-5, far above long-double error (~1e-14);
 *     the Python audit rechecks the scan at 60-digit precision.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <math.h>

static int sigma_range(long N) {
    int16_t *memo = malloc((N + 1) * sizeof(int16_t));
    if (!memo) { fprintf(stderr, "alloc failed\n"); return 1; }
    memset(memo, 0xFF, (N + 1) * sizeof(int16_t)); /* -1; sigma < 32767 here */
    memo[1] = 0;
    long cap = 100000, plen;
    uint64_t *path = malloc(cap * sizeof(uint64_t));
    long max_sigma = 0, arg_max = 1, hard = 0;
    long long total = 0;
    for (long n = 2; n <= N; n++) {
        uint64_t x = n; plen = 0;
        while (x > (uint64_t)N || memo[x] < 0) {
            if (plen == cap) { cap *= 2; path = realloc(path, cap * sizeof(uint64_t)); }
            path[plen++] = x;
            if (x % 2 == 1 && x > (UINT64_MAX - 1) / 3) {
                fprintf(stderr, "overflow guard at n=%ld\n", n); return 1;
            }
            x = (x % 2 == 0) ? x / 2 : 3 * x + 1;
        }
        long base = memo[x];
        for (long i = plen - 1, k = 1; i >= 0; i--, k++)
            if (path[i] <= (uint64_t)N) memo[path[i]] = (int16_t)(base + k);
        long s = memo[n];
        total += s;
        if (s > max_sigma) { max_sigma = s; arg_max = n; }
        if (s >= 200) hard++;
    }
    printf("sigma_range N=%ld max_sigma=%ld argmax=%ld mean=%.4f hard_ge_200=%ld\n",
           N, max_sigma, arg_max, (double)total / (N - 1), hard);
    free(memo); free(path);
    return 0;
}

static int descent_range(long N) {
    long max_steps = 0, arg = 0, arg_peak = 0;
    long long total = 0;
    uint64_t max_peak = 0;
    for (long n = 3; n <= N; n += 2) {
        uint64_t x = n, peak = n;
        long steps = 0;
        while (x >= (uint64_t)n && x != 1) {
            if (x % 2 == 1 && x > (UINT64_MAX - 1) / 3) {
                fprintf(stderr, "overflow guard at n=%ld\n", n); return 1;
            }
            x = (x % 2 == 0) ? x / 2 : 3 * x + 1;
            steps++;
            if (x > peak) peak = x;
            if (steps > 1000000) { fprintf(stderr, "no descent n=%ld\n", n); return 1; }
        }
        total += steps;
        if (steps > max_steps) { max_steps = steps; arg = n; }
        if (peak > max_peak) { max_peak = peak; arg_peak = n; }
    }
    printf("descent_range N=%ld max_steps_to_descend=%ld arg=%ld mean_odd_steps=%.4f "
           "max_peak=%llu arg_peak=%ld\n",
           N, max_steps, arg, (double)total / ((N + 1) / 2 - 1),
           (unsigned long long)max_peak, arg_peak);
    return 0;
}

static long Mglob, Sglob;
static uint64_t Dglob, tested, nontrivial;
static int avals[64];
static uint64_t pow3_[64];

static void rec(long j, long prefix, uint64_t C) {
    if (j == Mglob) {
        if (prefix != Sglob) return;
        tested++;
        if (C % Dglob != 0) return;
        uint64_t x0 = C / Dglob;
        if (x0 < 1 || x0 % 2 == 0) return;
        uint64_t x = x0;
        for (long i = 0; i < Mglob; i++) {
            uint64_t y = 3 * x + 1, d = 1ULL << avals[i];
            if (y % d != 0 || ((y / d) % 2) == 0) return;
            x = y / d;
        }
        if (x == x0 && x0 != 1) {
            nontrivial++;
            printf("NONTRIVIAL CYCLE m=%ld x0=%llu\n", Mglob, (unsigned long long)x0);
        }
        return;
    }
    long remaining = Mglob - j - 1;
    for (long a = 1; prefix + a + remaining <= Sglob; a++) {
        avals[j] = (int)a;
        rec(j + 1, prefix + a, C + pow3_[Mglob - 1 - j] * (1ULL << prefix));
    }
}

static void direct_cycles(long m_lo, long m_hi) {
    pow3_[0] = 1;
    for (int i = 1; i < 64; i++) pow3_[i] = pow3_[i - 1] * 3;
    for (long m = m_lo; m <= m_hi; m++) {
        uint64_t total_tested = 0, total_nontrivial = 0;
        for (long S = m + 1; S <= 2 * m; S++) {
            if ((1ULL << S) <= pow3_[m]) continue;
            Mglob = m; Sglob = S; Dglob = (1ULL << S) - pow3_[m];
            tested = 0; nontrivial = 0;
            rec(0, 0, 0);
            total_tested += tested;
            total_nontrivial += nontrivial;
        }
        printf("direct_cycles m=%ld vectors=%llu nontrivial=%llu\n",
               m, (unsigned long long)total_tested,
               (unsigned long long)total_nontrivial);
    }
}

static void cycle_scan(long N, long m_limit) {
    long double alpha = log2l(3.0L);
    long double beta = log2l(3.0L + 1.0L / (long double)N);
    for (long m = 1; m <= m_limit; m++) {
        long double gap = ceill(m * alpha) - m * alpha;
        if (gap <= m * (beta - alpha)) {
            printf("cycle_scan descent_N=%ld first_m_not_excluded=%ld S=%ld "
                   "excluded_up_to_m=%ld\n",
                   N, m, (long)ceill(m * alpha), m - 1);
            return;
        }
    }
    printf("cycle_scan descent_N=%ld all m<=%ld excluded\n", N, m_limit);
}

int main(int argc, char **argv) {
    long sigma_N = argc > 1 ? atol(argv[1]) : 100000000L;
    long descent_N = argc > 2 ? atol(argv[2]) : 1000000000L;
    if (sigma_range(sigma_N)) return 1;
    if (descent_range(descent_N)) return 1;
    direct_cycles(13, 15);
    cycle_scan(descent_N, 200000);
    return 0;
}
