/* Rivers witness, version 10.
 * Build: gcc -O3 -march=native -fopenmp -o rivers rivers.c
 * Run:   ./rivers > rivers.txt
 * Odd starts <= 10^9 avoiding descent for >= 100 odd steps, with the
 * orbit value at odd steps 50/100/150: the river identity at that
 * depth. Distinct values = distinct shared corridors.
 */
#include <stdio.h>
#include <stdint.h>
#include <omp.h>
int main(){
 long hi=1000000000L;
 #pragma omp parallel
 {
  #pragma omp for schedule(dynamic,1000000)
  for(long n=3;n<=hi;n+=4){
   uint64_t x=n; long steps=0; uint64_t x50=0,x100=0,x150=0;
   while(x>=(uint64_t)n && x!=1){
    uint64_t y=3*x+1; int a=__builtin_ctzll(y); steps++; x=y>>a;
    if(steps==50)x50=x; if(steps==100)x100=x; if(steps==150)x150=x;
   }
   if(steps>=100){
    #pragma omp critical
    printf("%ld %ld %llu %llu %llu\n",n,steps,(unsigned long long)x50,(unsigned long long)x100,(unsigned long long)x150);
   }
  }
 }
 return 0;
}
