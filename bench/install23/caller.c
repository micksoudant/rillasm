#include "count.h"
#include <stdio.h>

typedef uint64_t (*count_fn)(const uint8_t *, uint64_t);
_Static_assert(_Generic(&rill_main, count_fn: 1, default: 0), "count ABI");

int main(void) {
    uint8_t bytes[65537];
    uint64_t expected = 0;
    for (size_t i = 0; i < sizeof bytes; ++i) {
        bytes[i] = (uint8_t)(i + 128);
        expected += bytes[i] >= 128;
        if ((i < 33 || i >= 65534) && rill_main(bytes, i + 1) != expected)
            return 1;
    }
    if (rill_main(bytes, 0) != 0)
        return 2;
    puts("counts OK");
    return 0;
}
