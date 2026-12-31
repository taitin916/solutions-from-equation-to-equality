/* Cycle-attack witness, version 3.
 *
 * Build:  gcc -O3 -march=native -o cycle_attack cycle_attack.c -lm
 * Run:    ./cycle_attack [descent_N]     default 10000000000
 *
 * 1. Descent range: every odd n <= descent_N is iterated (odd map,
 *    raw steps counted to the first value below n) until it falls
 *    below n. Even n falls to n/2 at once, so by induction every
 *    n <= descent_N reaches 1. Overflow guard aborts, never wraps.
 *    Cross-validated at N = 1,000,000,000 against version 2:
 *    max 644 steps at 217,740,015, mean 9.4781, same peak.
 * 2. Cycle scan: a nontrivial cycle has min element > descent_N,
 *    so log2(3) < S/m <= log2(3 + 1/descent_N). The only candidate
 *    S for each m is ceil(m*log2(3)); scan finds the first m whose
 *    candidate is not excluded. Margins are far above long-double
 *    error; audit.py rechecks at 60-digit precision and also lists
 *    every surviving candidate m <= 2,000,000 with its harmonic
 *    price tag H = m / (3 * delta * ln 2), delta = S - m*log2(3).
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <math.h>

static int descent_range(long N) {
    long max_steps = 0, arg = 0, arg_peak = 0;
    long long total = 0;
    uint64_t max_peak = 0;
    for (long n = 3; n <= N; n += 2) {
        uint64_t x = n, peak = n;
        long steps = 0;
        while (x >= (uint64_t)n && x != 1) {
            if (x > (UINT64_MAX - 1) / 3) {
                fprintf(stderr, "overflow guard at n=%ld\n", n); return 1;
            }
            uint64_t y = 3 * x + 1;
            if (y > peak) peak = y;
            int a = __builtin_ctzll(y);
            uint64_t next = y >> a;
            if (next < (uint64_t)n) {
                /* first raw step landing below n: smallest j>=1 with (y>>j) < n */
                int j = 1;
                while ((y >> j) >= (uint64_t)n) j++;
                steps += 1 + j;
                x = next;
                break;
            }
            steps += 1 + a;
            x = next;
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

static void cycle_scan(long N, long m_limit) {
    long double alpha = log2l(3.0L);
    long double beta = log2l(3.0L + 1.0L / (long double)N);
    long survivors = 0;
    for (long m = 1; m <= m_limit; m++) {
        long double gap = ceill(m * alpha) - m * alpha;
        if (gap <= m * (beta - alpha)) {
            if (survivors == 0)
                printf("cycle_scan descent_N=%ld first_m_not_excluded=%ld S=%ld "
                       "excluded_up_to_m=%ld\n",
                       N, m, (long)ceill(m * alpha), m - 1);
            survivors++;
        }
    }
    printf("cycle_scan survivors_m_le_%ld=%ld\n", m_limit, survivors);
}

int main(int argc, char **argv) {
    long descent_N = argc > 1 ? atol(argv[1]) : 10000000000L;
    if (descent_range(descent_N)) return 1;
    cycle_scan(descent_N, 2000000);
    return 0;
}
