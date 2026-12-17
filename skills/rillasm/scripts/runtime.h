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
static inline void rl_source(const char *path) {
    if (rl_fd != STDIN_FILENO && close(rl_fd) < 0) rl_ioerr(rl_path);
    rl_path = path;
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
    ssize_t r;
    do r = read(rl_fd,p,n); while (r < 0 && errno == EINTR);
    if (r < 0) rl_ioerr(rl_path);
    return (uint64_t)r;
}
static inline void rl_send(const void *src, uint64_t n) {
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
