#ifndef BERTH_APP
#include "pigment.h"
#endif
// Exercise the linked kernels in both editions. Do not reuse the Rill expressions.
int verifyRules(void) {
    int count = 0;
    for (int m = 0; m < 8; m++)
        for (int l = 0; l < 3; l++) {
            int a = (l == 0 ? 2 : 3) - ((m >> l) & 1);
            if (fare(l, m) != a)
                return -1;
            count++;
        }
    for (int h = 0; h <= 30; h++)
        for (int p = 0; p <= 45; p++)
            for (int b = 0; b <= 45; b++) {
                int expected = h;
                if (p > b)
                    expected -= p - b;
                if (expected < 0)
                    expected = 0;
                if (strike(h, p, b) != expected || mend(h, p) != (h + p > 18 ? 18 : h + p))
                    return -2;
                count++;
            }
    return count;
}

// Compute one channel at a time, independently of the packed implementation.
int verifyPigment(void) {
    unsigned state = 173;
    for (int i = 0; i < 65536; i++) {
        unsigned v[4], rgb = 0;
        for (int j = 0; j < 4; j++) {
            state = state * 1664525u + 1013904223u;
            v[j] = i < 16 ? ((i >> j & 1) ? ~0u : 0u) : state;
        }
        for (int s = 0; s < 24; s += 8) {
            unsigned sum = 0;
            const unsigned weight[] = {7, 3, 2, 4};
            for (int j = 0; j < 4; j++)
                sum += ((v[j] >> s) & 255) * weight[j];
            rgb |= (sum / 16) << s;
        }
        if (rill_pigment(v, v+1, v+2, v+3, 0xff00ff, 1) != (rgb & 0xff00ff) ||
            rill_pigment(v, v+1, v+2, v+3, 0xff00, 1) != (rgb & 0xff00))
            return -1;
    }
    return 65536;
}
