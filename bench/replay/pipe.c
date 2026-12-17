#include "pipeline.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
uint32_t term(uint32_t a,uint32_t b,uint32_t k){
 return ((b>a)?a+k:a*b)^(b>>((a+a)&31));
}
uint32_t rand32(void){static uint32_t s=875683; return s=s*1664525u+1013904223u;}
int main(void){
 uint32_t a[1024],o[1024],c[1024],ref[1024];uint32_t expect=0;
 for(unsigned i=0;i<159;i++){a[i]=i*4294967293u;c[i]=term(a[i],a[i],UINT32_MAX);expect+=term(c[i],a[i],2147483648u)*37u;}
 rill_inner(o,1);if(o[0]!=expect) return 7;
 for(unsigned t=0;t<4096;t++){
  unsigned n=t%513,l=t%16,r=(t/16)%16;
  uint32_t z=rand32(),q=rand32(),sum=0;
  for(unsigned i=0;i<1024;i++){a[i]=rand32();ref[i]=o[i]=rand32();}
  for(unsigned i=0;i<n;i++) sum+=(ref[i+1]=term(a[i+l],a[i+r],z))*q;
  rill_forward(o+1,a+l,a+r,z,n);
  uint32_t x=rill_folded(a+l,a+r,z,q,n);
  if(memcmp(ref,o,sizeof ref) || x!=sum){printf("FAIL %u\n",t);return 8;}
 }
 puts("ok");
}
