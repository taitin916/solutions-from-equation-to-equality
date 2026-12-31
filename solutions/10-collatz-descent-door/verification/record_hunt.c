/* Individual-orbit record hunt, version 8.
 *
 * Build:  gcc -O3 -march=native -fopenmp -o record_hunt record_hunt.c
 * Run:    ./record_hunt 150000000000 850000000000
 *
 * Same two-stage residue sieve as cycle_jump.c: starts certified by
 * class descend within a few odd steps, so the longest avoidance of
 * descent in the segment is attained at an uncertified start. Those
 * are simulated individually, tracking odd steps to descend, the
 * valuation sum at descent, and the record holder. Combined with
 * the measured tail to 10^9 (max 249 odd steps), this names the
 * most divergent-like individual orbit in the measured range.
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <omp.h>
#define B1 20
#define B2 10
#define MOD1 (1u<<B1)
#define MOD2 (1u<<B2)
static int certify_residue(uint64_t r,int bits,long lo){
    uint64_t x=r; long S=0; __int128 C=0; __int128 pow3=1;
    for(int t=1;t<=40;t++){
        unsigned __int128 y=3*(unsigned __int128)x+1; int a=0;
        while(((y>>a)&1)==0)a++;
        if(S+a+1>bits) break;
        C=3*C+((__int128)1<<S); S+=a; pow3*=3; x=(uint64_t)(y>>a);
        __int128 denom=((__int128)1<<S)-pow3;
        if(denom>0 && C/denom<lo) return 1;
    }
    return 0;
}
static long odd_steps_to_descend(long n,long *S_out){
    uint64_t x=n; long steps=0,S=0;
    while(x>=(uint64_t)n && x!=1){
        if(x>(UINT64_MAX-1)/3){
            unsigned __int128 X=x;
            while(X>=(unsigned __int128)n && X!=1){
                unsigned __int128 y=3*X+1; int a=0;
                while(((y>>a)&1)==0)a++;
                S+=a; steps++; X=y>>a;
            }
            break;
        }
        uint64_t y=3*x+1; int a=__builtin_ctzll(y);
        S+=a; steps++; x=y>>a;
    }
    *S_out=S; return steps;
}
int main(int argc,char**argv){
    long lo=atol(argv[1]), hi=atol(argv[2]);
    uint32_t *unc1=malloc(sizeof(uint32_t)*(MOD1/2)); int nunc1=0;
    for(uint32_t r=1;r<MOD1;r+=2) if(!certify_residue(r,B1,lo)) unc1[nunc1++]=r;
    uint32_t *unc2=malloc(sizeof(uint32_t)*(size_t)nunc1*MOD2); long nunc2=0;
    #pragma omp parallel
    {
        uint32_t *local=malloc(sizeof(uint32_t)*(size_t)nunc1*MOD2); long ln=0;
        #pragma omp for schedule(dynamic,64)
        for(int i=0;i<nunc1;i++) for(uint32_t k=0;k<MOD2;k++){
            uint64_t r=unc1[i]+((uint64_t)k<<B1);
            if(!certify_residue(r,B1+B2,lo)) local[ln++]=(uint32_t)r;
        }
        #pragma omp critical
        { memcpy(unc2+nunc2,local,sizeof(uint32_t)*ln); nunc2+=ln; }
        free(local);
    }
    printf("uncertified_residues=%ld\n",nunc2);
    long long simulated=0; long max_steps=0,arg=0,arg_S=0;
    long block=(long)1<<(B1+B2);
    #pragma omp parallel
    {
        long long lsim=0; long lmax=0,larg=0,largS=0;
        #pragma omp for schedule(dynamic,1)
        for(long base=(lo/block)*block; base<=hi; base+=block){
            for(long i=0;i<nunc2;i++){
                long n=base+unc2[i];
                if(n<=lo||n>hi) continue;
                long S; long s=odd_steps_to_descend(n,&S); lsim++;
                if(s>lmax){lmax=s;larg=n;largS=S;}
            }
        }
        #pragma omp critical
        { simulated+=lsim; if(lmax>max_steps){max_steps=lmax;arg=larg;arg_S=largS;} }
    }
    printf("segment lo=%ld hi=%ld simulated=%lld max_odd_steps_to_descend=%ld arg=%ld S_at_descent=%ld mean_valuation=%.6f\n",
           lo,hi,simulated,max_steps,arg,arg_S,(double)arg_S/max_steps);
    return 0;
}
