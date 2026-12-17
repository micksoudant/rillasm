/* Validate Unicode scalar values without reading beyond the supplied slice. */
static inline uint64_t rl_utf8(rl_buf b) {
    for (uint64_t i=0; i<b.n;) {
        unsigned c=b.p[i++];
        if (c<128) continue;
        if (c<0xc2 || c>0xf4) return 0;
        unsigned n=c<0xe0 ? 1 : c<0xf0 ? 2 : 3;
        if (n>b.n-i) return 0;
        unsigned d=b.p[i];
        if ((c==0xe0 && d<0xa0) || (c==0xed && d>=0xa0) ||
            (c==0xf0 && d<0x90) || (c==0xf4 && d>=0x90)) return 0;
        while (n--) if ((b.p[i++]&0xc0)!=0x80) return 0;
    }
    return 1;
}
