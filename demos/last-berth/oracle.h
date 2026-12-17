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
