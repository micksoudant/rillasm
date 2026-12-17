// Only pure pixel passes run here. The caller owns Cairo, the UI and the RNG.
typedef void (*RowPass)(int first, int end, int kind);

#ifdef __wasm__
static void runRows(RowPass pass, int kind) { pass(0, 720, kind); }
#else
typedef struct {
    SDL_Thread *thread;
    SDL_sem *start, *done;
    RowPass pass;
    int first, end, kind;
} Painter;
static Painter painters[3];
static int helpers;

// Never reuse a partially written frame or attempt to join a broken barrier.
static void syncResult(int result) {
    if (result != 0) {
        fprintf(stderr, "Watercolor synchronization failed (%s)\n", SDL_GetError());
        _Exit(6);
    }
}

static int paintThread(void *arg) {
    Painter *p = arg;
    for (;;) {
        syncResult(SDL_SemWait(p->start));
        if (!p->pass)
            return 0;
        p->pass(p->first, p->end, p->kind);
        syncResult(SDL_SemPost(p->done));
    }
}

static void stopPainters(void) {
    while (helpers) {
        Painter *p = &painters[--helpers];
        p->pass = NULL;
        syncResult(SDL_SemPost(p->start));
        SDL_WaitThread(p->thread, NULL);
        SDL_DestroySemaphore(p->start);
        SDL_DestroySemaphore(p->done);
    }
}

static void startPainters(void) {
    // Limit parallelism and allow a serial reference run on the same binary.
    if (getenv("BERTH_SERIAL") || atexit(stopPainters))
        return;
    int count = SDL_GetCPUCount();
    while (helpers < 3 && helpers + 1 < count) {
        Painter *p = &painters[helpers];
        p->start = SDL_CreateSemaphore(0);
        p->done = SDL_CreateSemaphore(0);
        if (p->start && p->done) {
            p->thread = SDL_CreateThread(paintThread, "watercolor", p);
            if (p->thread) {
                helpers++;
                continue;
            }
        }
        if (p->start) SDL_DestroySemaphore(p->start);
        if (p->done) SDL_DestroySemaphore(p->done);
        break;
    }
}

static void runRows(RowPass pass, int kind) {
    // All supported worker counts divide 720. Read neighbours from a frozen
    // input frame, and join every band before presenting or reusing storage.
    int rows = 720 / (helpers + 1);
    for (int i = 0; i < helpers; ++i) {
        Painter *p = &painters[i];
        p->pass = pass;
        p->first = rows * i;
        p->end = rows * (i + 1);
        p->kind = kind;
        syncResult(SDL_SemPost(p->start));
    }
    pass(rows * helpers, 720, kind);
    for (int i = 0; i < helpers; ++i)
        syncResult(SDL_SemWait(painters[i].done));
}
#endif
