#include <stdint.h>
#include "api.h"

int main(void) {
    uint8_t input[257];
    for (unsigned i = 0; i < 257; i++)
        input[i] = (uint8_t)(255 - i);
    for (unsigned n = 0; n <= 257; n++) {
        unsigned count = 0;
        uint32_t sum = 0;
        for (unsigned i = 0; i < n; i++) {
            sum += input[i];
            count += input[i] == 255;
        }
        if (rill_flag(input,n) != count) return 1;
        for (unsigned rate = 0; rate <= 255; rate += 15)
            if (rill_subtotal(input,rate,n) != sum * rate) return 1;
    }
    return 0;
}
