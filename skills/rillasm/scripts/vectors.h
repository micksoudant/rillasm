/* v64 = 64 unsigned bytes, byte 0 first in memory, little-endian sublanes.
   Included once per target. No application-specific alphabets or transforms. */
#undef RV_FAST
#undef RV_MASK_FAST
#if defined(RL_SIMD) || defined(RL_VBMI)
#define RV_MASK_FAST 1ULL
#else
#define RV_MASK_FAST 0ULL
#endif
#ifdef RL_VBMI
#define RV_FAST 1ULL
typedef __m512i rv_type;
static inline rv_type rv_get(rl_buf b, uint64_t i) {
    return _mm512_loadu_si512(rl_at(b,i,64));
}
static inline void rv_put(rl_buf b, uint64_t i, rv_type x, uint64_t n) {
    if (n > 64) __builtin_trap();
    uint8_t *p = rl_at(b,i,n);
    if (n == 64) _mm512_storeu_si512(p,x);
    else _mm512_mask_storeu_epi8(p, (UINT64_C(1)<<n)-1, x);
}
#define RV_CONST(...) _mm512_loadu_si512((const uint8_t[64]){__VA_ARGS__})
static inline rv_type rv_perm(rv_type a, rv_type i) {return _mm512_permutexvar_epi8(i,a);}
static inline rv_type rv_table(rv_type a, rv_type b, rv_type i) {return _mm512_permutex2var_epi8(a,i,b);}
static inline rv_type rv_bits(rv_type x, rv_type s) {return _mm512_multishift_epi64_epi8(s,x);}
static inline rv_type rv_pair8(rv_type a, rv_type b) {return _mm512_maddubs_epi16(a,b);}
static inline rv_type rv_pair16(rv_type a, rv_type b) {return _mm512_madd_epi16(a,b);}
static inline uint64_t rv_mask(rv_type a) {return _mm512_movepi8_mask(a);}
static inline uint64_t rv_match(rv_type a, uint8_t x) {return _mm512_cmpeq_epi8_mask(a,_mm512_set1_epi8(x));}
static inline uint64_t rv_between(rv_type a,uint8_t lo,uint8_t hi) {
    if (hi<lo) return 0;
    return _mm512_cmple_epu8_mask(_mm512_sub_epi8(a,_mm512_set1_epi8(lo)),_mm512_set1_epi8(hi-lo));
}
static inline rv_type rv_splat(uint8_t x) {return _mm512_set1_epi8(x);}
static inline rv_type rv_add(rv_type a, rv_type b) {return _mm512_add_epi8(a,b);}
static inline rv_type rv_sub(rv_type a, rv_type b) {return _mm512_sub_epi8(a,b);}
static inline rv_type rv_or(rv_type a, rv_type b) {return _mm512_or_si512(a,b);}
static inline rv_type rv_and(rv_type a, rv_type b) {return _mm512_and_si512(a,b);}
static inline rv_type rv_xor(rv_type a, rv_type b) {return _mm512_xor_si512(a,b);}
#else
#define RV_FAST 0ULL
typedef struct { uint8_t v[64]; } rv_type;
#define RV_CONST(...) ((rv_type){{__VA_ARGS__}})
static inline rv_type rv_get(rl_buf b, uint64_t i) {
    rv_type x; memcpy(x.v,rl_at(b,i,64),64); return x;
}
static inline void rv_put(rl_buf b, uint64_t i, rv_type x, uint64_t n) {
    if (n > 64) __builtin_trap();
    memcpy(rl_at(b,i,n),x.v,n);
}
static inline rv_type rv_perm(rv_type a, rv_type idx) {
    rv_type x;
    for (int i=0;i<64;i++) x.v[i] = a.v[idx.v[i]&63];
    return x;
}
static inline rv_type rv_table(rv_type a, rv_type b, rv_type idx) {
    rv_type x;
    for (int i=0;i<64;i++) x.v[i] = (idx.v[i]&64) ? b.v[idx.v[i]&63] : a.v[idx.v[i]&63];
    return x;
}
static inline rv_type rv_bits(rv_type a, rv_type s) {
    rv_type x;
    for (int i=0;i<64;i++) {
        unsigned shift=s.v[i]&63, j=shift/8, r=shift%8, base=i&~7;
        unsigned word=a.v[base+j] | ((unsigned)a.v[base+((j+1)&7)]<<8);
        x.v[i]=(uint8_t)(word>>r);
    }
    return x;
}
static inline rv_type rv_pair8(rv_type a, rv_type b) {
    rv_type x;
    for (int i=0;i<64;i+=2) {
        int32_t n=(int32_t)a.v[i]*(int8_t)b.v[i]+(int32_t)a.v[i+1]*(int8_t)b.v[i+1];
        uint16_t y=n>32767 ? 32767 : n< -32768 ? 32768 : (uint16_t)n;
        x.v[i]=y; x.v[i+1]=y>>8;
    }
    return x;
}
static inline int32_t rv_short(rv_type x, int i) {
    return (int16_t)(x.v[i] | ((uint16_t)x.v[i+1]<<8));
}
static inline rv_type rv_pair16(rv_type a, rv_type b) {
    rv_type x;
    for (int i=0;i<64;i+=4) {
        uint32_t y=(uint32_t)(rv_short(a,i)*rv_short(b,i))+(uint32_t)(rv_short(a,i+2)*rv_short(b,i+2));
        for (int k=0;k<4;k++) x.v[i+k]=(uint8_t)(y>>(8*k));
    }
    return x;
}
/* Build a 64-bit bitset from two YMM or four XMM registers. */
static inline uint64_t rv_test(rv_type a,uint8_t lo,uint8_t hi,int mode) {
    uint64_t m=0;
#if defined(RL_SIMD) && defined(__AVX2__)
    for(int i=0;i<64;i+=32) {
        __m256i v; memcpy(&v,a.v+i,sizeof(v));
        if (mode==1) v=_mm256_cmpeq_epi8(v,_mm256_set1_epi8(lo));
        if (mode==2) {
            v=_mm256_sub_epi8(v,_mm256_set1_epi8(lo));
            v=_mm256_cmpeq_epi8(_mm256_subs_epu8(v,_mm256_set1_epi8(hi-lo)),_mm256_setzero_si256());
        }
        m|=(uint64_t)(uint32_t)_mm256_movemask_epi8(v)<<i;
    }
#elif defined(RL_SIMD)
    for(int i=0;i<64;i+=16) {
        __m128i v; memcpy(&v,a.v+i,sizeof(v));
        if (mode==1) v=_mm_cmpeq_epi8(v,_mm_set1_epi8(lo));
        if (mode==2) {
            v=_mm_sub_epi8(v,_mm_set1_epi8(lo));
            v=_mm_cmpeq_epi8(_mm_subs_epu8(v,_mm_set1_epi8(hi-lo)),_mm_setzero_si128());
        }
        m|=(uint64_t)_mm_movemask_epi8(v)<<i;
    }
#else
    for(int i=0;i<64;i++) {
        unsigned v=a.v[i];
        m|=(uint64_t)(mode==0?v>>7:mode==1?v==lo:(lo<=v && v<=hi))<<i;
    }
#endif
    return m;
}
static inline uint64_t rv_mask(rv_type a) {return rv_test(a,0,0,0);}
static inline uint64_t rv_match(rv_type a,uint8_t x) {return rv_test(a,x,x,1);}
static inline uint64_t rv_between(rv_type a,uint8_t lo,uint8_t hi) {return hi<lo?0:rv_test(a,lo,hi,2);}
static inline rv_type rv_splat(uint8_t x) {rv_type a; memset(a.v,x,64); return a;}
#define RV_BIN(NAME,OP) static inline rv_type NAME(rv_type a,rv_type b) { \
    for(int i=0;i<64;i++) a.v[i]=(uint8_t)(a.v[i] OP b.v[i]); return a; }
RV_BIN(rv_add,+)
RV_BIN(rv_sub,-)
RV_BIN(rv_or,|)
RV_BIN(rv_and,&)
RV_BIN(rv_xor,^)
#undef RV_BIN
#endif
static inline uint64_t rv_count(rl_buf b,uint8_t x) {
    uint64_t i=0,total=0;
#if defined(RL_SIMD) || defined(RL_VBMI)
    for (;i+64<=b.n;i+=64)
        total+=__builtin_popcountll(rv_match(rv_get(b,i),x));
#endif
    for (;i<b.n;i++) total+=b.p[i]==x;
    return total;
}
