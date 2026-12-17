// Userspace sampling for the baseline on Linux x86-64. Separate from timed builds.
#define _GNU_SOURCE
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdatomic.h>
#include <stdlib.h>
#include <sys/time.h>
#include <ucontext.h>

static _Atomic unsigned count;
static _Atomic uintptr_t samples[8192];
static void sample(int sig, siginfo_t *si, void *ctx) {
    unsigned i = count;
    if (i < 8192) {
        samples[i] = ((ucontext_t *)ctx)->uc_mcontext.gregs[REG_RIP];
        count = i + 1;
    }
}
__attribute__((constructor)) static void start(void) {
    if (!atomic_is_lock_free(&count) || !atomic_is_lock_free(samples)) _Exit(3);
    struct sigaction action = {.sa_sigaction = sample, .sa_flags = SA_SIGINFO | SA_RESTART};
    sigemptyset(&action.sa_mask);
    struct itimerval timer = {{0, 1000}, {0, 1000}};
    if (sigaction(SIGPROF, &action, NULL) || setitimer(ITIMER_PROF, &timer, NULL)) _Exit(2);
}
__attribute__((destructor)) static void finish(void) {
    struct itimerval timer = {0};
    setitimer(ITIMER_PROF, &timer, NULL);
    for (int i = 0; i < count; ++i) fprintf(stderr, "%lx\n", (unsigned long)samples[i]);
}
