/* A compact native oracle for replay parity, independent of the UI driver. */
#include <stdio.h>
#include <stdlib.h>
#include "voyage.h"

int main(int argc, char **argv) {
    if (argc%2==0) return 1;
    for (int i=1; i<argc; i+=2) {
        reset((U)strtoul(argv[i],NULL,10));
        for (const char *p=argv[i+1]; *p; ++p) {
            int accepted=act(*p-'0');
            printf("%d %u\n",accepted,digest());
        }
    }
    return ferror(stdout);
}
