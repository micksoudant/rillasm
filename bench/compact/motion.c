/* Grayscale motion demo, independent scalar oracle and optional timing loop. */
#define _POSIX_C_SOURCE 200809L
#include "motion.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

enum { WIDTH=640, HEIGHT=360, N=WIDTH*HEIGHT, K=24, REPEATS=128 };
static uint32_t first[N+2], second[N+2], difference[N+2], image[N+2];
static uint32_t *const prev=first+1, *const curr=second+1;
static uint32_t *const diff=difference+1, *const out=image+1;

static uint32_t detect(int n, uint32_t threshold) {
    rill_delta(diff,curr,prev,n);
    rill_overlay(out,curr,threshold,diff,n);
    return rill_changed(diff,threshold,n);
}

static uint32_t distance_at(int i) {
    return (uint32_t)llabs((long long)prev[i]-curr[i]);
}

static uint32_t pixel_at(int i, uint32_t threshold) {
    if (distance_at(i)<=threshold) return curr[i]/2;
    return 255;
}

static int cases;
static void check(int n, uint32_t threshold) {
    uint32_t expected=0;
    for (int i=0;i<n;++i) {
        expected+=distance_at(i)>threshold;
        diff[i]=~distance_at(i);
        out[i]=~pixel_at(i,threshold);
    }
    diff[-1]=out[-1]=diff[n]=out[n]=0x1234abcd;
    uint32_t actual=detect(n,threshold);
    if (actual!=expected || diff[-1]!=0x1234abcd || out[-1]!=0x1234abcd ||
        diff[n]!=0x1234abcd || out[n]!=0x1234abcd) {
        fprintf(stderr,"count or sentinel mismatch at n=%d k=%u\n",n,threshold);
        exit(1);
    }
    for (int i=0;i<n;++i) {
        if (diff[i]!=distance_at(i) || out[i]!=pixel_at(i,threshold)) {
            fprintf(stderr,"pixel mismatch at n=%d k=%u i=%d\n",n,threshold,i);
            exit(1);
        }
    }
    ++cases;
}

static void test_edges(void) {
    const uint32_t thresholds[]={0,1,23,24,25,254,255,256,0x7fffffff,0x80000000,UINT32_MAX};
    const int tails[]={127,128,129,255,256,257};
    for (int i=0;i<258;i++) {
        prev[i]=i*2654435761u;
        curr[i]=i*1664525u+1013904223u;
    }
    for (size_t j=0;j<sizeof thresholds/sizeof *thresholds;j++) {
        uint32_t k=thresholds[j];
        prev[0]=0; curr[0]=k;
        prev[1]=k; curr[1]=0;
        prev[2]=0; curr[2]=k+1;
        prev[3]=UINT32_MAX; curr[3]=UINT32_MAX;
        prev[4]=UINT32_MAX; curr[4]=0;
        for (int n=0;n<=65;n++) check(n,k);
        for (size_t i=0;i<sizeof tails/sizeof *tails;i++) check(tails[i],k);
    }
}

static void frames(void) {
    for (int y=0;y<HEIGHT;y++) {
        for (int x=0;x<WIDTH;x++) {
            int i=y*WIDTH+x;
            int row=y>=140 && y<220;
            unsigned bg=24+(x+y)/10;
            prev[i]=row && x>=256 && x<336 ? 224 : bg;
            curr[i]=row && x>=283 && x<363 ? 224 : bg;
        }
    }
}

static uint64_t now(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t)) exit(1);
    return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;
}

int main(int argc, char **argv) {
    frames();
    if (argc==2 && !strcmp(argv[1],"--pgm")) {
        detect(N,K);
        printf("P5\n%d %d\n255\n",WIDTH,HEIGHT);
        for (int i=0;i<N;i++) putchar(out[i]);
        return ferror(stdout)!=0;
    }
    if (argc==2 && !strcmp(argv[1],"--bench")) {
        uint64_t sum=0;
        for (int j=0;j<8;j++) detect(N,K);
        uint64_t start=now();
        for (int j=0;j<REPEATS;j++) sum+=detect(N,K);
        uint64_t elapsed=now()-start;
        if (sum!=REPEATS*4320) return 1;
        printf("%.6f\n",(double)elapsed/REPEATS);
        return 0;
    }
    if (argc!=1) return 2;
    check(N,K);
    uint32_t changed=detect(N,K);
    if (changed!=2*80*27) return 1;
    test_edges();
    printf("%u changed pixels, %d oracle cases passed\n",changed,cases);
    return 0;
}
