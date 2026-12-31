/* Divergent-certificate attack witness, version 5.
 *
 * Build:  gcc -O3 -march=native -fopenmp -o divergent_attack divergent_attack.c -lm
 * Run:    ./divergent_attack
 *
 * 1. Tail of odd steps to descend, odd starts <= 1,000,000,000:
 *    how long can a start avoid falling below itself? Counts at
 *    thresholds, maximum and its start. A divergent orbit needs
 *    this tail to be infinite; measured tail decays exponentially.
 * 2. Valuation sum S_100 over 100 odd steps, odd starts <= 20,000,000:
 *    count with S_100 <= 158 (mean valuation <= log2(3) = 1.58496...),
 *    mean and minimum. Exact density prediction: 0.0005212831.
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <omp.h>

static long odd_steps_to_descend(long n) {
    if (n % 4 == 1) return 1;
    uint64_t x = n;
    long steps = 0;
    while (x >= (uint64_t)n && x != 1) {
        uint64_t y = 3 * x + 1;
        x = y >> __builtin_ctzll(y);
        steps++;
    }
    return steps;
}

static long valuation_sum_100(long n) {
    unsigned __int128 x = n;
    long S = 0;
    for (int i = 0; i < 100; i++) {
        unsigned __int128 y = 3 * x + 1;
        int a = 0;
        while (((y >> a) & 1) == 0) a++;
        S += a;
        x = y >> a;
    }
    return S;
}

int main(void) {
    const long thresholds[] = {10, 20, 30, 40, 50, 60, 80, 100};
    long long counts[8] = {0};
    long max_steps = 0, arg = 0;
    #pragma omp parallel
    {
        long long lcounts[8] = {0};
        long lmax = 0, larg = 0;
        #pragma omp for schedule(dynamic, 1000000)
        for (long n = 3; n <= 1000000000L; n += 2) {
            long s = odd_steps_to_descend(n);
            for (int i = 0; i < 8; i++) if (s >= thresholds[i]) lcounts[i]++;
            if (s > lmax) { lmax = s; larg = n; }
        }
        #pragma omp critical
        {
            for (int i = 0; i < 8; i++) counts[i] += lcounts[i];
            if (lmax > max_steps) { max_steps = lmax; arg = larg; }
        }
    }
    printf("odd_steps_to_descend odd_starts_le_1e9 max=%ld arg=%ld\n", max_steps, arg);
    for (int i = 0; i < 8; i++)
        printf("  tail_ge_%ld count=%lld density=%.6e\n", thresholds[i], counts[i],
               (double)counts[i] / 499999999.0);

    long long low = 0, total_S = 0, starts = 0;
    long min_S = 1000000, arg_min = 0;
    #pragma omp parallel
    {
        long long llow = 0, ltotal = 0, lstarts = 0;
        long lmin = 1000000, larg = 0;
        #pragma omp for schedule(dynamic, 100000)
        for (long n = 1; n <= 20000000L; n += 2) {
            long S = valuation_sum_100(n);
            lstarts++; ltotal += S;
            if (S <= 158) llow++;
            if (S < lmin) { lmin = S; larg = n; }
        }
        #pragma omp critical
        {
            low += llow; total_S += ltotal; starts += lstarts;
            if (lmin < min_S) { min_S = lmin; arg_min = larg; }
        }
    }
    printf("S_100 odd_starts_le_2e7 starts=%lld mean_S=%.4f count_S_le_158=%lld "
           "density=%.6e min_S=%ld arg_min=%ld\n",
           starts, (double)total_S / starts, low, (double)low / starts, min_S, arg_min);
    return 0;
}
