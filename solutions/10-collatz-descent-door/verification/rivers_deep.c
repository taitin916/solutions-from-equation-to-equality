/* Rivers deep witness, version 11.
 * Build: gcc -O3 -march=native -fopenmp -o rivers_deep rivers_deep.c
 * Run:   ./rivers_deep 10000000000 > rivers_deep.txt
 * Starts <= 10^10 avoiding descent for >= 200 odd steps, with orbit
 * values at odd steps 25..200: river identity by depth.
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <omp.h>
int main(int argc,char**argv){
 long hi=atol(argv[1]);
 #pragma omp parallel
 {
  #pragma omp for schedule(dynamic,1000000)
  for(long n=3;n<=hi;n+=4){
   uint64_t x=n; long steps=0; uint64_t cap[8]={0};
   int depths[8]={25,50,75,100,125,150,175,200};
   while(x>=(uint64_t)n && x!=1){
    if(x>(UINT64_MAX-1)/3) break;
    uint64_t y=3*x+1; int a=__builtin_ctzll(y); steps++; x=y>>a;
    for(int k=0;k<8;k++) if(steps==depths[k]) cap[k]=x;
   }
   if(steps>=200){
    #pragma omp critical
    printf("%ld %ld %llu %llu %llu %llu %llu %llu %llu %llu\n",n,steps,
     (unsigned long long)cap[0],(unsigned long long)cap[1],(unsigned long long)cap[2],(unsigned long long)cap[3],
     (unsigned long long)cap[4],(unsigned long long)cap[5],(unsigned long long)cap[6],(unsigned long long)cap[7]);
   }
  }
 }
 return 0;
}
