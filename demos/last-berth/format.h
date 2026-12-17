#include <stdarg.h>
Str fmt(Str s, ...) {
    static char pool[32][256];
    static unsigned n;
    char *out = pool[n++ & 31], *p = out, *end = out + sizeof pool[0] - 1;
    va_list v;
    va_start(v, s);
    for (; *s && p < end; s++) {
        if (*s == '%') {
            s++;
            if (*s == 's') {
                Str t = va_arg(v, Str);
                while (*t && p < end)
                    *p++ = *t++;
            } else {
                unsigned a = va_arg(v, unsigned);
                char tmp[11];
                int i = 0;
                do {
                    tmp[i++] = a % 10 + '0';
                    a /= 10;
                } while (a);
                while (i && p < end)
                    *p++ = tmp[--i];
            }
        } else
            *p++ = *s;
    }
    va_end(v);
    *p = 0;
    return out;
}
