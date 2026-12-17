/* Avoid parsing the full x86 intrinsic headers on tested GCC 16 dispatch builds. */
#if __GNUC__ == 16 && !defined(__clang__) && !defined(RILL_FULL_INTRINSICS)
#include <emmintrin.h>
typedef unsigned char rl_v64u __attribute__((vector_size(64)));
typedef char rl_v64c __attribute__((vector_size(64)));
typedef short rl_v32s __attribute__((vector_size(64)));
typedef int rl_v16i __attribute__((vector_size(64)));
#define __m512i rl_v64u
#define _mm512_loadu_si512(...) ({rl_v64u v; memcpy(&v,__VA_ARGS__,64);v;})
#define _mm512_storeu_si512(p,x) memcpy((p),&(x),64)
#define _mm512_mask_storeu_epi8(p,m,x) __builtin_ia32_storedquqi512_mask((char*)(p),(rl_v64c)(x),m)
#define _mm512_set1_epi8(x) ((rl_v64u){0} + (uint8_t)(x))
#define _mm512_cmpeq_epi8_mask(a,b) __builtin_ia32_pcmpeqb512_mask((rl_v64c)(a),(rl_v64c)(b),-1ULL)
#define _mm512_cmple_epu8_mask(a,b) __builtin_ia32_ucmpb512_mask((rl_v64c)(a),(rl_v64c)(b),2,-1ULL)
#define _mm512_movepi8_mask(a) __builtin_ia32_cvtb2mask512((rl_v64c)(a))
#define _mm512_add_epi8(a,b) ((a)+(b))
#define _mm512_sub_epi8(a,b) ((a)-(b))
#define _mm512_or_si512(a,b) ((a)|(b))
#define _mm512_and_si512(a,b) ((a)&(b))
#define _mm512_xor_si512(a,b) ((a)^(b))
#define _mm512_permutexvar_epi8(i,a) ((rl_v64u)__builtin_ia32_permvarqi512_mask((rl_v64c)(a),(rl_v64c)(i),(rl_v64c){0},-1ULL))
#define _mm512_permutex2var_epi8(a,i,b) ((rl_v64u)__builtin_ia32_vpermt2varqi512_mask((rl_v64c)(i),(rl_v64c)(a),(rl_v64c)(b),-1ULL))
#define _mm512_multishift_epi64_epi8(s,x) ((rl_v64u)__builtin_ia32_vpmultishiftqb512_mask((rl_v64c)(s),(rl_v64c)(x),(rl_v64c){0},-1ULL))
#define _mm512_maddubs_epi16(a,b) ((rl_v64u)__builtin_ia32_pmaddubsw512_mask((rl_v64c)(a),(rl_v64c)(b),(rl_v32s){0},-1u))
#define _mm512_madd_epi16(a,b) ((rl_v64u)__builtin_ia32_pmaddwd512_mask((rl_v32s)(a),(rl_v32s)(b),(rl_v16i){0},65535))
#else
#include <immintrin.h>
#endif
