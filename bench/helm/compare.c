/* Each line is a replay fragment, hash of the voyage, and live weapon mask. */
#include <stdio.h>
#include <assert.h>
#include "voyage.h"

static void checkpoint(int previous) {
    flushFrames();
    unsigned mask = 0;
    for (int k = 1; k <= 4; ++k)
        if (g.screen == FIGHT && available(k)) mask |= 1u << k;
    printf("%s %u %u\n",logbook+previous,digest(),mask);
}

int main(void) {
    for (unsigned i = 0; i < 1536; ++i) {
        reset(i);
        if (i<512) assert(replay("1111"));
        else {
            assert(replay("11113.90;1.180;12.120;b.30;a.60;1.30;"));
            assert(act(i<1024 ? 1 : 2));
            assert(replay("111112112111"));
            assert(g.screen==FIGHT && g.rival);
        }
        checkpoint(0);
        unsigned random = hash(i+93);
        for (int j = 0; j < 256 && g.screen == FIGHT; ++j) {
            int before = used;
            random = hash(random+1);
            helm(random%16);
            int k = 1+((random>>8)%4);
            if (available(k)) assert(act(k));
            int frames = 1+(random>>12)%49;
            while (frames-- && g.screen == FIGHT) liveFrame();
            checkpoint(before);
        }
    }
}
