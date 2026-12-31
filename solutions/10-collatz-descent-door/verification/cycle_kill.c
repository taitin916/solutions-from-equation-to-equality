/* Kill-the-cheapest witness, version 4.
 *
 * Build:  gcc -O3 -march=native -fopenmp -o cycle_kill cycle_kill.c -lm
 * Run:    ./cycle_kill [lo] [hi]     default lo=10000000000 hi=100000000000
 *
 * Descent segment: every odd n in (lo, hi] is iterated until it falls
 * below n (raw steps counted). Combined with the version-3 floor
 * (every n <= 10,000,000,000 reaches 1) and induction on n, a clean
 * segment (10^10, 10^11] proves every n <= 100,000,000,000 reaches 1.
 * Parallel over odd starts; __int128 fallback when a trajectory
 * exceeds 64-bit headroom (counted, never wrapped).
 * Cross-validated: segment [3, 10^9] reproduces version 3 exactly
 * (644 steps at 217,740,015, mean 9.4781, same peak).
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <omp.h>

static long descent_one(long n, uint64_t *peak_out, int *fallback) {
    uint64_t x = n, peak = n;
    long steps = 0;
    *fallback = 0;
    if (n % 4 == 1) { /* a >= 2: n -> 3n+1 -> (3n+1)/2 -> (3n+1)/4 < n */
        *peak_out = 3 * (uint64_t)n + 1;
        return 3;
    }
    while (x >= (uint64_t)n && x != 1) {
        if (x > (UINT64_MAX - 1) / 3) {
            /* rare: finish this trajectory in __int128 */
            *fallback = 1;
            unsigned __int128 X = x, P = peak;
            while (X >= (unsigned __int128)n && X != 1) {
                unsigned __int128 y = 3 * X + 1;
                if (y > P) P = y;
                int a = 0;
                while (((y >> a) & 1) == 0) a++;
                unsigned __int128 next = y >> a;
                if (next < (unsigned __int128)n) {
                    int j = 1;
                    while ((y >> j) >= (unsigned __int128)n) j++;
                    steps += 1 + j;
                    X = next;
                    break;
                }
                steps += 1 + a;
                X = next;
            }
            *peak_out = P > UINT64_MAX ? UINT64_MAX : (uint64_t)P;
            return steps;
        }
        uint64_t y = 3 * x + 1;
        if (y > peak) peak = y;
        int a = __builtin_ctzll(y);
        uint64_t next = y >> a;
        if (next < (uint64_t)n) {
            int j = 1;
            while ((y >> j) >= (uint64_t)n) j++;
            steps += 1 + j;
            x = next;
            break;
        }
        steps += 1 + a;
        x = next;
        if (steps > 1000000) { fprintf(stderr, "no descent n=%ld\n", n); exit(1); }
    }
    *peak_out = peak;
    return steps;
}

int main(int argc, char **argv) {
    long lo = argc > 1 ? atol(argv[1]) : 10000000000L;
    long hi = argc > 2 ? atol(argv[2]) : 100000000000L;
    long start = lo + 1;
    if (start % 2 == 0) start++;
    if (start < 3) start = 3;
    long max_steps = 0, arg = 0, arg_peak = 0, fallbacks = 0;
    long long total = 0, count = 0;
    uint64_t max_peak = 0;
    #pragma omp parallel
    {
        long lmax = 0, larg = 0, larg_peak = 0, lfall = 0;
        long long ltotal = 0, lcount = 0;
        uint64_t lpeak = 0;
        #pragma omp for schedule(dynamic, 1000000)
        for (long n = start; n <= hi; n += 2) {
            uint64_t peak; int fb;
            long steps = descent_one(n, &peak, &fb);
            ltotal += steps; lcount++; lfall += fb;
            if (steps > lmax) { lmax = steps; larg = n; }
            if (peak > lpeak) { lpeak = peak; larg_peak = n; }
        }
        #pragma omp critical
        {
            total += ltotal; count += lcount; fallbacks += lfall;
            if (lmax > max_steps) { max_steps = lmax; arg = larg; }
            if (lpeak > max_peak) { max_peak = lpeak; arg_peak = larg_peak; }
        }
    }
    printf("descent_segment lo=%ld hi=%ld odd_count=%lld max_steps_to_descend=%ld arg=%ld "
           "mean_odd_steps=%.4f max_peak_capped=%llu arg_peak=%ld int128_fallbacks=%ld\n",
           lo, hi, count, max_steps, arg, (double)total / count,
           (unsigned long long)max_peak, arg_peak, fallbacks);
    return 0;
}
