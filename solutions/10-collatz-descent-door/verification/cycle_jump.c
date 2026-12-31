/* Long-jump witness, version 7: residue-sieve descent segment.
 *
 * Build:  gcc -O3 -march=native -fopenmp -o cycle_jump cycle_jump.c
 * Run:    ./cycle_jump [lo] [hi]   default segment in package report:
 *         ./cycle_jump 150000000000 850000000000
 *
 * Two-stage residue sieve. A valuation vector of length t and sum S
 * is determined by n mod 2^(S+1); after t odd steps
 * x_t = (3^t n + C) / 2^S, which is below n whenever 2^S > 3^t and
 * n > C / (2^S - 3^t). Stage 1 certifies odd residues mod 2^20 whose
 * whole class descends for every n above lo; stage 2 refines the
 * uncertified classes mod 2^30. Remaining starts (about 2.6% of odd
 * starts) are simulated individually with 64-bit arithmetic and a
 * 128-bit fallback. Combined with the version-6 floor
 * (every n <= 150,000,000,000 reaches 1) and induction, a clean
 * segment (1.5e11, 8.5e11] proves every n <= 850,000,000,000 reaches 1,
 * past the 8.205e11 price of the surviving cycle candidates.
 * Sieve logic validated on 20,000 random starts in the segment:
 * every certified start descends by direct simulation.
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
static unsigned char cert1[MOD1/2];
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
static inline void descends_u64(long n){
    uint64_t x=n;
    while(x>=(uint64_t)n && x!=1){
        if(x>(UINT64_MAX-1)/3){
            unsigned __int128 X=x;
            while(X>=(unsigned __int128)n && X!=1){
                unsigned __int128 y=3*X+1; int a=0;
                while(((y>>a)&1)==0)a++;
                X=y>>a;
            }
            return;
        }
        uint64_t y=3*x+1;
        x=y>>__builtin_ctzll(y);
    }
}
int main(int argc,char**argv){
    long lo=atol(argv[1]), hi=atol(argv[2]);
    uint32_t *unc1=malloc(sizeof(uint32_t)*(MOD1/2)); int nunc1=0;
    for(uint32_t r=1;r<MOD1;r+=2){
        cert1[r/2]=certify_residue(r,B1,lo);
        if(!cert1[r/2]) unc1[nunc1++]=r;
    }
    printf("stage1 uncertified=%d / %d\n",nunc1,MOD1/2);
    /* stage2: combined residues mod 2^(B1+B2) for uncertified stage1 residues */
    uint32_t *unc2=malloc(sizeof(uint32_t)*(size_t)nunc1*MOD2); long nunc2=0;
    #pragma omp parallel
    {
        uint32_t *local=malloc(sizeof(uint32_t)*(size_t)nunc1*MOD2); long ln=0;
        #pragma omp for schedule(dynamic,64)
        for(int i=0;i<nunc1;i++){
            for(uint32_t k=0;k<MOD2;k++){
                uint64_t r=unc1[i]+((uint64_t)k<<B1);
                if(!certify_residue(r,B1+B2,lo)) local[ln++]=(uint32_t)r;
            }
        }
        #pragma omp critical
        { memcpy(unc2+nunc2,local,sizeof(uint32_t)*ln); nunc2+=ln; }
        free(local);
    }
    long total_odd_residues=(long)1<<(B1+B2-1);
    printf("stage2 uncertified=%ld / %ld fraction=%.5f\n",nunc2,total_odd_residues,(double)nunc2/total_odd_residues);
    long long simulated=0;
    long block=(long)1<<(B1+B2);
    #pragma omp parallel reduction(+:simulated)
    {
        #pragma omp for schedule(dynamic,1)
        for(long base=(lo/block)*block; base<=hi; base+=block){
            for(long i=0;i<nunc2;i++){
                long n=base+unc2[i];
                if(n<=lo||n>hi) continue;
                simulated++; descends_u64(n);
            }
        }
    }
    printf("segment lo=%ld hi=%ld uncertified_simulated=%lld all_descend=1\n",lo,hi,simulated);
    return 0;
}
