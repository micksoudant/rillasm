// Experimental single-declaration compiler. Every intermediate is a complete u8 map.
#define _POSIX_C_SOURCE 200809L
#include <ctype.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include "image.h"

typedef struct { const char *s; int len; } Name;
typedef struct { uint8_t bytes[256]; int literal, comparison, height; } Map;
typedef struct { const char *op; int power; } Op;
static const Op ops[] = {
    {"<<",5}, {">>",5}, {"==",1}, {"!=",1}, {"<=",1}, {">=",1}, {"<",1}, {">",1},
    {"|",2}, {"^",3}, {"&",4}, {"+",6}, {"-",6}, {"*",7}, {"/",7}, {"%",7}
};
static char source[65537], *p = source;
static Name input = {"x",1}, output = {"out",3};

static void fail(const char *msg) {
    fprintf(stderr, "byte %td: %s\n", p-source+1, msg);
    exit(1);
}

static void spaces(void) {
    while (*p==' ' || *p=='\t') p++;
}

static int take(const char *token) {
    spaces();
    size_t n = strlen(token);
    if (strncmp(p,token,n)) return 0;
    p += n;
    return 1;
}

static void require(const char *token) {
    if (!take(token)) fail("unexpected syntax");
}

static Name identifier(void) {
    char *start = p;
    if (*p!='_' && !isalpha(*p)) fail("expected name");
    while (*p=='_' || isalnum(*p)) p++;
    return (Name){start, (int)(p-start)};
}

static int equal(Name a, Name b) {
    return a.len==b.len && !memcmp(a.s,b.s,a.len);
}

static unsigned number(void) {
    int base = 10;
    if (*p=='0') {
        if (p[1]=='x' || p[1]=='X') base = 16;
        if (p[1]=='b' || p[1]=='B') base = 2;
    }
    if (base!=10) p+=2;
    char *start = p;
    unsigned n = 0;
    while (isxdigit(*p)) {
        int d = isdigit(*p) ? *p-'0' : tolower(*p)-'a'+10;
        if (d>=base) break;
        n = n*base+d;
        if (n>255) fail("literal exceeds u8");
        p++;
    }
    if (start==p) fail("missing digits");
    return n;
}

static unsigned binary(const char *op, unsigned a, unsigned b) {
    switch (*op) {
    case '<': return op[1]=='<' ? a<<(b&7) : op[1]=='=' ? a<=b : a<b;
    case '>': return op[1]=='>' ? a>>(b&7) : op[1]=='=' ? a>=b : a>b;
    case '=': return a==b;
    case '!': return a!=b;
    case '|': return a|b;
    case '^': return a^b;
    case '&': return a&b;
    case '+': return a+b;
    case '-': return a-b;
    case '*': return a*b;
    case '/': return a/b;
    case '%': return a%b;
    default: abort();
    }
}

static int deeper(int a, int b) {
    int height = a>b ? a : b;
    if (height>=256) fail("operation depth exceeds 256");
    return height+1;
}

static Map expression(int minimum, int depth) {
    if (depth>96) fail("nesting exceeds 96");
    Map left = {0};
    if (take("(")) {
        left = expression(0,depth+1);
        require(")");
    } else if (isdigit(*p)) {
        memset(left.bytes,number(),256);
        left.literal = 1;
    } else {
        if (!equal(identifier(),input)) fail("unknown input");
        for (int i=0; i<256; i++) left.bytes[i] = i;
    }
    int compared = 0;
    for (;;) {
        spaces();
        const Op *op = ops, *end = ops+sizeof ops/sizeof *ops;
        while (op<end && strncmp(p,op->op,strlen(op->op))) op++;
        if (op==end || op->power<minimum) break;
        if (op->power==1 && compared++) fail("comparison chain");
        p += strlen(op->op);
        Map right = expression(op->power+1,depth+1);
        if ((*op->op=='/' || *op->op=='%') && (!right.literal || !right.bytes[0]))
            fail("expected nonzero literal divisor");
        left.height = deeper(left.height,right.height);
        left.comparison = op->power==1;
        left.literal = 0;
        for (int i=0; i<256; i++)
            left.bytes[i] = binary(op->op,left.bytes[i],right.bytes[i]);
    }
    if (!minimum && take("?")) {
        if (!left.comparison) fail("expected comparison");
        Map yes = expression(0,depth+1);
        require(":");
        Map no = expression(0,depth+1);
        left.height = deeper(left.height,yes.height>no.height ? yes.height : no.height);
        left.comparison = 0;
        for (int i=0; i<256; i++)
            left.bytes[i] = left.bytes[i] ? yes.bytes[i] : no.bytes[i];
    }
    return left;
}

static Map parse(const char *file) {
    FILE *f = fopen(file,"rb");
    if (!f) { perror(file); exit(1); }
    size_t size = fread(source,1,sizeof source,f);
    if (ferror(f) || size==sizeof source) fail("read failed or file exceeds 64 KiB");
    fclose(f);
    for (; p<source+size; p++) {
        if ((*p<' ' || *p>'~') && *p!='\t' && *p!='\n' && *p!='\r')
            fail("expected ASCII");
    }
    p = source;
    p += strspn(p," \t\r\n");
    if (!take(":=")) {
        require("main");
        require("(");
        spaces();
        input = identifier();
        require(",");
        require("!");
        output = identifier();
        if (equal(input,output)) fail("duplicate name");
        require(")");
        require(":");
        require("u8");
        require(":=");
    }
    Map result = expression(0,0);
    p += strspn(p," \t\r\n");
    if (*p) fail("expected end of file");
    return result;
}

int main(int argc, char **argv) {
    int build = argc==5 && !strcmp(argv[1],"build") && !strcmp(argv[3],"-o");
    int check = (argc==3 || (argc==4 && !strcmp(argv[3],"--json"))) && !strcmp(argv[1],"check");
    if (!build && !check) {
        fputs("usage: native check FILE [--json] | native build FILE -o NEWFILE\n",stderr);
        return 2;
    }
    Map result = parse(argv[2]);
    if (check) {
        if (argc==3) puts("ok");
        else printf("{\"ok\":true,\"abi\":{\"main\":\"void rill_main(const uint8_t *restrict v_%.*s, "
                    "uint8_t *restrict v_%.*s, uint64_t count)\"}}\n",
                    input.len,input.s,output.len,output.s);
        return 0;
    }
    memcpy(image+OFFSET,result.bytes,256);
    int fd = open(argv[4],O_CREAT|O_EXCL|O_WRONLY,0600);
    if (fd<0) { perror(argv[4]); return 1; }
    int failed = write(fd,image,sizeof image)!=(ssize_t)sizeof image || fchmod(fd,0700);
    if (close(fd) || failed) {
        fputs("cannot write executable\n",stderr);
        unlink(argv[4]);
        return 1;
    }
    return 0;
}
