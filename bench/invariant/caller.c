#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

typedef uint32_t kernel(const uint32_t *, uint32_t, uint64_t);
extern kernel before_repeat, after_repeat, gcc_repeat;
extern kernel before_control, after_control, gcc_control;
static kernel *const funcs[2][3] = {
    {before_repeat, after_repeat, gcc_repeat},
    {before_control, after_control, gcc_control}
};

static uint32_t data[65536];
static volatile uint32_t sink;

static uint64_t now(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) abort();
    return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;
}

static uint64_t batch(kernel *func, unsigned n, unsigned iters) {
    uint32_t result = 0;
    uint64_t start = now();
    for (unsigned i=0; i<iters; ++i)
        result += func(data, (i+1)*2654435761u, n);
    uint64_t end = now();
    sink = result;
    return end-start;
}

int main(void) {
    const unsigned sizes[] = {0, 7, 32, 257, 4096, 65536};
    const uint32_t values[] = {0, 1, 31, 32, 65535, 0x7fffffffu, 0x80000000u, UINT32_MAX-1, UINT32_MAX};
    for (unsigned i=0; i<65536; ++i) data[i] = i*1000000007u;
    for (unsigned task=0; task<2; ++task) {
        for (unsigned s=0; s<sizeof sizes/sizeof *sizes; ++s) {
            unsigned n = sizes[s], reps[3] = {128,128,128};
            for (unsigned v=0; v<sizeof values/sizeof *values; ++v) {
                uint32_t expected = 0;
                for (unsigned i=0; i<n; ++i)
                    expected += values[v]+(task ? data[i] : 1);
                for (int j=0; j<3; ++j)
                    if (funcs[task][j](data,values[v],n)!=expected) return 1;
            }
            for (int j=0; j<3; ++j)
                while (batch(funcs[task][j],n,reps[j])<2000000 && reps[j]<(1u<<24))
                    reps[j]*=2;
            for (int sample=0; sample<12; ++sample) {
                for (int offset=0; offset<3; ++offset) {
                    int j = (sample+offset)%3;
                    uint64_t ns = batch(funcs[task][j],n,reps[j]);
                    printf("%u %u %d %u %llu\n",task,n,j,reps[j],(unsigned long long)ns);
                }
            }
        }
    }
    return 0;
}
