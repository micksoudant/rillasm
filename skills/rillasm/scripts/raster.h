/* Offsets, row width and pitch count whole little-endian words. */
static __attribute__((always_inline)) inline void rl_rows32(rl_buf b, uint64_t start, uint64_t width, uint32_t color,
                             uint64_t pitch, uint64_t height) {
    uint64_t words=b.n/4;
    if (start>words) __builtin_trap();
    if (!height || !width) return;
    if (pitch<width || width>words-start || height-1>(words-start-width)/pitch)
        __builtin_trap();
#if defined(__BYTE_ORDER__) && __BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__
    if (width==1) {
        for (uint64_t row=0; row<height; ++row) {
            uint8_t *p=b.p+4*(start+row*pitch);
            memcpy(p,&color,4);
        }
        return;
    }
#endif
    /* Every row lies within [start, words). Form no pointer past the last row. */
    for (uint64_t row=0; row<height; ++row) {
        uint8_t *p=b.p+4*(start+row*pitch);
        for (uint64_t x=0; x<width; ++x) {
#if defined(__BYTE_ORDER__) && __BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__
            memcpy(p+4*x,&color,4);
#else
            for (unsigned j=0; j<4; ++j) p[4*x+j]=(uint8_t)(color>>(8*j));
#endif
        }
    }
}
