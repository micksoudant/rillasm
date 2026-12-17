/* Exercise every assignment of the four skills, with and without a rescue.
   Start from the chart, override only the four talents and play actual actions. */
#include "voyage.h"
#include <assert.h>
#include <stdio.h>

static void play(const char *keys) {
    for (; *keys; ++keys) assert(act(*keys-'0'));
}

int main(void) {
    int last=0, miss=0, early=0;
    for (int i=0; i<81; i++) for (int s=1; s<=2; s++) for (int rescue=0; rescue<=1; rescue++) {
        reset(i);
        play("1");
        int val=i;
        for (int j=0; j<4; j++) {
            g.people[j].talent=val%3;
            val/=3;
        }
        int rig=g.people[0].talent==1;
        int helm=g.people[0].talent==2 || g.people[rescue?3:2].talent==2;
        play("111" "1311");
        assert(act(s));  // learn
        play("11" "111");  // chart and pier, then sail
        play(rescue?"11122":"2112");
        assert(g.count==2 && g.crew[0]==0 && g.crew[1]==(rescue?3:2));
        assert(g.spent==5-rig+rescue);
        if (!rig && !helm && rescue) {
            if (g.screen==MAP) {
                play("1");
                assert(!act(1));  // home costs three, only two left
            } else assert(g.screen==END && g.result==STRANDED);
            miss++;
            continue;
        }
        play("111");
        play(s==1?"3242324":"3211411");
        assert(g.screen==END && g.result==HOME && g.spent==8+rescue-rig-helm);
        last+=g.spent==8;
        early+=g.spent<8;
    }
    assert(last==144 && early==144 && miss==36);
    printf("%d last watch wins, %d early wins, %d rescue detours missing home by 1.\n",last,early,miss);
}
