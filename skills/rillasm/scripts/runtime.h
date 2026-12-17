/* RillASM application primitives. Single-threaded process context. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <ctype.h>
#include <unistd.h>
#include <getopt.h>
#include <fcntl.h>
#include <limits.h>
static int rl_argc, rl_fd;
static char **rl_argv;
static const char *rl_path = "-";
static char *rl_path_owned;
static _Noreturn void rl_die(const char *msg) {
    fprintf(stderr, "%s: %s\n", rl_argv ? rl_argv[0] : "rill", msg);
    exit(1);
}
static _Noreturn void rl_ioerr(const char *context) {
    int err = errno;
    fprintf(stderr, "%s: %s: %s\n", rl_argv ? rl_argv[0] : "rill", context, strerror(err));
    exit(1);
}
static inline const char *rl_arg(uint64_t i) {
    if (i >= (uint64_t)rl_argc) __builtin_trap();
    return rl_argv[i];
}
#ifdef RL_SHARED_INPUT
/* Only unread bytes belong to the stream. Never point into a loop's borrowed batch. */
typedef struct { uint8_t *p; uint64_t start, end, cap; } rl_queue;
static rl_queue rl_stdin_q, rl_file_q;
static rl_queue *rl_input = &rl_stdin_q;
static inline void rl_reserve_input(rl_queue *q, uint64_t n) {
    if (q->cap >= n) return;
    uint8_t *p = realloc(q->p,n);
    if (!p) rl_ioerr("read");
    q->p=p;
    q->cap=n;
}
static inline void rl_unread(const uint8_t *p, uint64_t n) {
    if (!n) return;
    rl_queue *q=rl_input;
    /* The suffix is contained in the most recent read. Either that read
       drained the queue, or it left at least n consumed slots at the front. */
    if (q->start==q->end) {
        rl_reserve_input(q,n);
        q->start=q->end=n;
    }
    if (n>q->start) __builtin_trap();
    q->start-=n;
    memcpy(q->p+q->start,p,n);
}
static inline uint32_t rl_read_byte(void) {
    rl_queue *q=rl_input;
    if (q->start==q->end) {
        rl_reserve_input(q,8192);
        ssize_t got;
        do got=read(rl_fd,q->p,8192); while (got<0 && errno==EINTR);
        if (got<=0) return UINT32_MAX;
        q->start=0;
        q->end=(uint64_t)got;
    }
    return q->p[q->start++];
}
#endif
static inline void rl_source(const char *path) {
#ifdef RL_SHARED_INPUT
    rl_file_q.start=rl_file_q.end=0;
    rl_input = !strcmp(path,"-") ? &rl_stdin_q : &rl_file_q;
#endif
    if (rl_fd != STDIN_FILENO && close(rl_fd) < 0) rl_ioerr(rl_path);
    size_t size = strlen(path) + 1;
    char *owned = malloc(size);
    if (!owned) rl_ioerr("allocation");
    memcpy(owned,path,size);
    free(rl_path_owned);
    rl_path = rl_path_owned = owned;
    rl_fd = !strcmp(path, "-") ? STDIN_FILENO : open(path,O_RDONLY);
    if (rl_fd < 0) rl_ioerr(path);
}
static inline uint64_t rl_number(const char *s) {
    while (isspace((unsigned char)*s)) ++s;
    if (*s == '-') rl_die("expected unsigned integer");
    char *end;
    errno = 0;
    unsigned long long v = strtoull(s,&end,10);
    if (end == s || *end) rl_die("invalid number");
    return errno == ERANGE ? UINT64_MAX : (uint64_t)v;
}
static inline uint64_t rl_first(void) {return (uint64_t)optind;}
static inline const char *rl_argument(void) {return optarg ? optarg : "";}
static inline const char *rl_option(const char *spec, const struct option *opts, const char *const *names) {
    int r = getopt_long(rl_argc, rl_argv, spec, opts, NULL);
    if (r == -1) return "";
    if (r == 63 || r == 58) rl_die("invalid option");
    if (r < 256) {for (int i=0; opts[i].name; ++i) if (names[i][0]==r && !names[i][1]) return names[i]; rl_die("unknown option");}
    return names[r - 256];
}
static inline rl_buf rl_buffer(uint64_t n) {
    if (n > PTRDIFF_MAX) rl_die("allocation too large");
    uint8_t *p = calloc(n ? (size_t)n : 1,1);
    if (!p) rl_ioerr("allocation");
    return (rl_buf){p,n};
}
static inline rl_buf rl_array(uint64_t n, uint64_t stride) {
    if (n > PTRDIFF_MAX/stride) rl_die("record allocation too large");
    return rl_buffer(n*stride);
}
static inline rl_buf rl_span(rl_buf b, uint64_t start, uint64_t count, uint64_t stride) {
    uint64_t n=b.n/stride;
    if (start>n || count>n-start) __builtin_trap();
    return (rl_buf){b.p+start*stride,count*stride};
}
static inline void rl_drop(rl_buf *b) { free(b->p); }
static inline uint8_t *rl_at(rl_buf b, uint64_t pos, uint64_t len) {
    if (pos > b.n || len > b.n-pos) __builtin_trap();
    return b.p + pos;
}
static inline rl_buf rl_slice(rl_buf b, uint64_t start, uint64_t len) {
    return (rl_buf){rl_at(b,start,len),len};
}
static inline uint64_t rl_read(rl_buf b, uint64_t pos, uint64_t n) {
    uint8_t *p = rl_at(b,pos,n);
#ifdef RL_SHARED_INPUT
    rl_queue *q=rl_input;
    if (q->start<q->end) {
        uint64_t left=q->end-q->start;
        if (n>left) n=left;
        memcpy(p,q->p+q->start,n);
        q->start+=n;
        return n;
    }
#endif
    ssize_t r;
    do r = read(rl_fd,p,n); while (r < 0 && errno == EINTR);
    if (r < 0) rl_ioerr(rl_path);
    return (uint64_t)r;
}
#ifdef RL_BATCH
static int rl_batching;
static inline void rl_batch(uint64_t enabled) {
    if (!enabled && rl_batching && (fflush(stdout) || ferror(stdout))) rl_ioerr("write");
    rl_batching = enabled != 0;
}
static inline void rl_end_batch(int *guard) {
    (void)guard;
    rl_batch(0);
}
#endif
static inline void rl_send(const void *src, uint64_t n) {
#ifdef RL_BATCH
    if (rl_batching) {
        if (n && fwrite(src,1,n,stdout) != n) rl_ioerr("write");
        return;
    }
#endif
    const uint8_t *p = src;
    while (n) {
        ssize_t r = write(STDOUT_FILENO,p,n);
        if (r < 0 && errno == EINTR) continue;
        if (r <= 0) rl_ioerr("write");
        p += r;
        n -= (uint64_t)r;
    }
}
static inline void rl_write(rl_buf b, uint64_t pos, uint64_t n) {
    rl_send(rl_at(b,pos,n), n);
}
static inline void rl_say(const char *s) { rl_send(s,strlen(s)); }
static inline void rl_copy(rl_buf d, uint64_t off, rl_buf s, uint64_t start, uint64_t n) {
    memmove(rl_at(d,off,n),rl_at(s,start,n),n);
}
/* Packed little-endian 32-bit words. index and count are in words. */
static inline void rl_fill32(rl_buf b, uint64_t index, uint64_t n, uint32_t color) {
    if (index>b.n/4 || n>b.n/4-index) __builtin_trap();
    uint8_t *p=b.p+index*4;
    for(uint64_t i=0;i<n;i++) {
#if defined(__BYTE_ORDER__) && __BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__
        memcpy(p+4*i,&color,4);
#else
        p[4*i]=(uint8_t)color; p[4*i+1]=(uint8_t)(color>>8);
        p[4*i+2]=(uint8_t)(color>>16); p[4*i+3]=(uint8_t)(color>>24);
#endif
    }
}

/* Owning input, bounded searches and scalar operations shared by applications. */
#include <sys/stat.h>
static inline uint64_t rl_filesize(void) {
    struct stat s;
    if (fstat(rl_fd,&s)<0) rl_ioerr(rl_path);
    return S_ISREG(s.st_mode) && s.st_size>=0 ? (uint64_t)s.st_size : UINT64_MAX;
}
static inline rl_buf rl_slurp(void) {
    uint64_t size=rl_filesize();
    uint64_t cap=size<PTRDIFF_MAX && size>65536 ? size+1 : 65536;
    rl_buf b=rl_buffer(cap);
    uint64_t n=0;
    for (;;) {
        if (n==b.n) {
            if (n>PTRDIFF_MAX/2) rl_die("input too large");
            uint8_t *p=realloc(b.p,n*2);
            if (!p) rl_ioerr("read");
            b=(rl_buf){p,n*2};
        }
        uint64_t got=rl_read(b,n,b.n-n);
        if (!got) break;
        n+=got;
    }
    b.n=n;
    return b;
}
static inline uint64_t rl_find(rl_buf b,uint64_t i,uint64_t end,uint8_t v) {
    if (end<i) __builtin_trap();
    uint8_t *p=memchr(rl_at(b,i,end-i),v,end-i);
    return p ? (uint64_t)(p-b.p) : end;
}
static inline uint64_t rl_same(rl_buf b,uint64_t i,const char *s) {
    size_t n=strlen(s);
    return i<=b.n && n<=b.n-i && !memcmp(b.p+i,s,n);
}
static inline int64_t rl_compare(rl_buf a,rl_buf b) {
    int r=memcmp(a.p,b.p,a.n<b.n?a.n:b.n);
    return r ? r : (a.n>b.n)-(a.n<b.n);
}
static inline uint64_t rl_ctz(uint64_t a) { return a ? __builtin_ctzll(a) : 64; }
static inline uint64_t rl_mulmod(uint64_t a,uint64_t b,uint64_t m) {
    if (!m) __builtin_trap();
#ifdef __SIZEOF_INT128__
    return (uint64_t)(((__uint128_t)a*b)%m);
#else
    uint64_t v=0;
    a%=m;
    for (;b;b>>=1) {
        if (b&1) v=v>=m-a ? v-(m-a) : v+a;
        a=a>=m-a ? a-(m-a) : a+a;
    }
    return v;
#endif
}
static inline uint64_t rl_readall(rl_buf b) {return rl_read(b,0,b.n);}
static inline void rl_writeall(rl_buf b) {rl_send(b.p,b.n);}
static inline void rl_digits(uint64_t n,uint64_t width) {
    char text[64];
    if (width>64) __builtin_trap();
    unsigned i=sizeof text;
    do {text[--i]='0'+n%10; n/=10;} while (n);
    while (sizeof text-i<width) text[--i]=' ';
    rl_send(text+i,sizeof text-i);
}
static inline void rl_signed(int64_t n) {
    if (n<0) rl_say("-");
    rl_digits(n<0?0-(uint64_t)n:(uint64_t)n,0);
}
static inline void rl_repeat(rl_buf b,uint64_t pos,uint64_t distance,uint64_t count) {
    if (!distance || distance>pos) __builtin_trap();
    uint8_t *dst=rl_at(b,pos,count);
    if (distance==1) {memset(dst,dst[-1],count);return;}
    uint8_t *base=dst-distance;
    while(count) {
        uint64_t step=count<distance?count:distance;
        memcpy(dst,base,step);
        dst+=step; count-=step; distance+=step;
    }
}
#if defined(__BYTE_ORDER__) && __BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__
#define RL_PACK(W,T) \
static inline T rl_load##W(rl_buf b,uint64_t i) { \
    T v; memcpy(&v,rl_at(b,i,sizeof v),sizeof v); return v; } \
static inline void rl_save##W(rl_buf b,uint64_t i,T v) { \
    memcpy(rl_at(b,i,sizeof v),&v,sizeof v); }
#else
#define RL_PACK(W,T) \
static inline T rl_load##W(rl_buf b,uint64_t i) { \
    uint8_t *p=rl_at(b,i,sizeof(T)); T v=0; \
    for (unsigned j=0;j<sizeof(T);j++) v|=(T)p[j]<<(j*8); \
    return v; } \
static inline void rl_save##W(rl_buf b,uint64_t i,T v) { \
    uint8_t *p=rl_at(b,i,sizeof(T)); \
    for (unsigned j=0;j<sizeof(T);j++) p[j]=(uint8_t)(v>>(j*8)); }
#endif
RL_PACK(16,uint16_t)
RL_PACK(32,uint32_t)
RL_PACK(64,uint64_t)
#undef RL_PACK

typedef struct { rl_buf storage; uint64_t used, emitted; } rl_records;
static inline rl_records rl_records_new(uint64_t n) {
    if (!n) rl_die("zero record block");
    return (rl_records){rl_buffer(n),0,0};
}
static inline void rl_records_drop(rl_records *r) {rl_drop(&r->storage);}
static inline rl_buf rl_records_next(rl_records *r) {
    rl_buf *s=&r->storage;
    r->used-=r->emitted;
    if (r->used) memmove(s->p,s->p+r->emitted,r->used);
    for (;;) {
        if (r->used==s->n) {
            if (s->n>PTRDIFF_MAX/2) rl_die("record too large");
            uint8_t *p=realloc(s->p,s->n*2);
            if (!p) rl_ioerr("record buffer");
            s->p=p; s->n*=2;
        }
        uint64_t n=rl_read(*s,r->used,s->n-r->used);
        r->used+=n;
        uint64_t i=r->used;
        if (n) {
            while (i>r->used-n && s->p[i-1]!='\n') --i;
            if (i==r->used-n) continue;
        }
#ifdef RL_SHARED_INPUT
        rl_unread(s->p+i,r->used-i);
        r->used=i;
#endif
        r->emitted=i;
        return (rl_buf){s->p,i};
    }
}
static inline uint64_t rl_decimal(rl_buf b,uint64_t p,uint64_t n) {
    char text[20]; unsigned i=20;
    do {text[--i]='0'+n%10; n/=10;} while (n);
    memcpy(rl_at(b,p,20-i),text+i,20-i);
    return p+(20-i);
}
static inline rl_buf rl_chunks_next(rl_records *r) {
    return (rl_buf){r->storage.p,rl_readall(r->storage)};
}
