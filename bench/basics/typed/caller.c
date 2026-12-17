/* Each pair of kernels receives a width-specific oracle stream from check.py. */
#include "api.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { N=129 };
static unsigned calls;
static void take(void *dest, size_t size) {
    if (fread(dest,1,size,stdin)!=size) exit(2);
}

static void check(const char *name,int n,int block,const void *actual,const void *expected,size_t size) {
    if (memcmp(actual,expected,size)) {
        fprintf(stderr,"%s failed at block=%d n=%d\n",name,block,n);
        exit(1);
    }
    calls++;
}

/*PAIR*/

int main(void) {
    /*CALLS*/
    if (fgetc(stdin)!=EOF || ferror(stdin)) return 3;
    printf("%u\n",calls);
    return 0;
}
