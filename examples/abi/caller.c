#include "library.h"

int main(void) {
    char left[] = "a", right[] = "b";
    if (rill_choose(0,left,right) != right || rill_choose(255,left,right) != left) return 1;
    uint8_t bytes[] = {71, 0, 29};
    if (rill_tag((rl_buf){bytes+1,1},257,-1) != UINT64_MAX) return 2;
    if (bytes[0] != 71 || bytes[1] != 1 || bytes[2] != 29) return 3;
    uint32_t v[] = {UINT32_MAX, 2, 5};
    if (rill_dot(v,v+1,0) != 0 || rill_dot(v,v+1,2) != 8) return 4;
    return 0;
}
