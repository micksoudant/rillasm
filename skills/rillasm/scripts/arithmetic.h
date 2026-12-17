static inline uint64_t rill_priv_mulhi(uint64_t a,uint64_t b) {
#ifdef __SIZEOF_INT128__
    return (uint64_t)(((__uint128_t)a*b)>>64);
#else
    uint64_t lo=(uint32_t)a,hi=a>>32,x=(uint32_t)b,y=b>>32;
    uint64_t cross=(lo*x>>32)+hi*x;
    return hi*y+(cross>>32)+(((uint32_t)cross+lo*y)>>32);
#endif
}
