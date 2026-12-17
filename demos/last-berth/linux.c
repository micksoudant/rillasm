#include <SDL.h>
#include <cairo.h>
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include "ui.h"
static cairo_t *cr, *maincr;
static cairo_surface_t *buf, *bg;
void save(void) { cairo_save(cr); }
void restore(void) { cairo_restore(cr); }
void shift(D x, D y) { cairo_translate(cr, x, y); }
void scale(D x, D y) { cairo_scale(cr, x, y); }
void rotate(D a) { cairo_rotate(cr, a); }
void begin(void) { cairo_new_path(cr); }
void M(D x, D y) { cairo_move_to(cr, x, y); }
void L(D x, D y) { cairo_line_to(cr, x, y); }
void C(D x, D y, D a, D b, D u, D v) { cairo_curve_to(cr, x, y, a, b, u, v); }
#define RGBA(c)                                                                                    \
    ((c >> 16) & 255) / 255., ((c >> 8) & 255) / 255., (c & 255) / 255.,                           \
        (c >> 24 ? (c >> 24) / 255. : 1)
void fill(U c) {
    cairo_set_source_rgba(cr, RGBA(c));
    cairo_fill(cr);
}
void stroke(U c, D w) {
    cairo_set_source_rgba(cr, RGBA(c));
    cairo_set_line_width(cr, w);
    cairo_stroke(cr);
}
void clip(void) { cairo_clip(cr); }
void gradient(U a, U b, D x, D y, D u, D v) {
    cairo_pattern_t *p = cairo_pattern_create_linear(x, y, u, v);
    cairo_pattern_add_color_stop_rgba(p, 0, RGBA(a));
    cairo_pattern_add_color_stop_rgba(p, 1, RGBA(b));
    cairo_set_source(cr, p);
    cairo_fill(cr);
    cairo_pattern_destroy(p);
}
void label(Str s, D x, D y, D size, U c, int face, int mid) {
    cairo_select_font_face(cr, face == 2 ? "Liberation Serif" : "Liberation Sans", 0, face == 1);
    cairo_set_font_size(cr, size);
    cairo_set_source_rgba(cr, RGBA(c));
    cairo_text_extents_t ext;
    cairo_text_extents(cr, s, &ext);
    if (mid)
        x -= ext.x_advance * .5;
    cairo_move_to(cr, x, y);
    cairo_show_text(cr, s);
    cairo_new_path(cr);
}
void pixels(U *p) {
    cairo_surface_t *surf = cairo_image_surface_create_for_data(
        (unsigned char *)p, CAIRO_FORMAT_RGB24, 1280, 720, 5120);
    cairo_set_source_surface(cr, surf, 0, 0);
    cairo_paint(cr);
    cairo_surface_destroy(surf);
}
void cache(int k) {
    if (!k)
        cr = cairo_create(bg);
    if (k == 1) {
        cairo_destroy(cr);
        cr = maincr;
    }
    if (k == 2) {
        cairo_set_source_surface(cr, bg, 0, 0);
        cairo_paint(cr);
    }
}
static void canvas(void) {
    buf = cairo_image_surface_create(CAIRO_FORMAT_RGB24, 1280, 720);
    bg = cairo_image_surface_create(CAIRO_FORMAT_RGB24, 1280, 720);
    cr = maincr = cairo_create(buf);
}
static void dump(void) {
    printf("%u %s %08x screen=%d hp=%d foe=%d spent=%d crew=%d mask=%d spell=%d ending=%d\n",
           g.seed, logbook, digest(), g.screen, g.hp, g.foe, g.spent, g.count, g.mask, g.spell,
           g.result);
}
static SDL_Rect viewport(SDL_Window *w) {
    int x, y;
    SDL_GetWindowSize(w, &x, &y);
    int width = high(1, low(x, y * 16 / 9)), height = high(1, width * 9 / 16);
    return (SDL_Rect){(x - width) / 2, (y - height) / 2, width, height};
}
static int pointer(SDL_Window *w, int x, int y) {
    SDL_Rect r = viewport(w);
    return pick((x - r.x) * 1280 / r.w, (y - r.y) * 720 / r.h);
}
static void event(SDL_Window *window, SDL_Event e) {
    if (e.type == SDL_KEYDOWN && !e.key.repeat) {
        SDL_Keycode k = e.key.keysym.sym;
        input(k == SDLK_m ? 9 : k == SDLK_SPACE ? 8 : k >= SDLK_1 && k <= SDLK_4 ? k - SDLK_0 : 0);
    }
    if (e.type == SDL_MOUSEMOTION)
        hot = pointer(window, e.motion.x, e.motion.y);
    if (e.type == SDL_MOUSEBUTTONDOWN && e.button.button == 1 && e.button.clicks < 2)
        input(pointer(window, e.button.x, e.button.y));
}
static int simulate(Str seq, Str png, int small) {
    SDL_setenv("SDL_VIDEODRIVER", "dummy", 1);
    if (SDL_Init(SDL_INIT_VIDEO))
        return 3;
    SDL_Window *window =
        SDL_CreateWindow("Berth test", 0, 0, small ? 960 : 1280, small ? 540 : 720, 0);
    SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, "linear");
    SDL_Renderer *renderer = SDL_CreateRenderer(window, -1, SDL_RENDERER_SOFTWARE);
    if (!renderer) {
        puts(SDL_GetError());
        return 6;
    }
    SDL_Texture *texture = SDL_CreateTexture(renderer, SDL_PIXELFORMAT_ARGB8888,
                                             SDL_TEXTUREACCESS_STREAMING, 1280, 720);
    if (!texture) {
        puts(SDL_GetError());
        return 6;
    }
    canvas();
    render();
    for (int i = 0; seq[i]; i++) {
        int k = seq[i] - 48;
        if (k == 0) {
            tick(.38);
            render();
            continue;
        }
        SDL_Event e;
        memset(&e, 0, sizeof e);
        if (i % 2 && k != 8) {
            int n = 0;
            while (n < nb && buttons[n].key != k)
                n++;
            if (n == nb) {
                dump();
                fprintf(stderr, "No hit area %d index %d\n", k, i);
                return 4;
            }
            Hit h = buttons[n];
            e.type = SDL_MOUSEBUTTONDOWN;
            e.button.button = 1;
            e.button.x = h.x + h.w / 2;
            e.button.y = h.y + h.h / 2;
            if (small) {
                e.button.x = e.button.x * 3 / 4;
                e.button.y = e.button.y * 3 / 4;
            }
        } else {
            e.type = SDL_KEYDOWN;
            e.key.keysym.sym = k == 9 ? SDLK_m : k == 8 ? SDLK_SPACE : SDLK_0 + k;
        }
        if (SDL_PushEvent(&e) < 1)
            return 5;
        while (SDL_PollEvent(&e))
            event(window, e);
        render();
    }
    dump();
    cairo_surface_flush(buf);
    SDL_UpdateTexture(texture, 0, cairo_image_surface_get_data(buf), 5120);
    SDL_Rect dst = viewport(window);
    SDL_RenderClear(renderer);
    SDL_RenderCopy(renderer, texture, 0, &dst);
    int w = small ? 960 : 1280, h = small ? 540 : 720;
    cairo_surface_t *snap = cairo_image_surface_create(CAIRO_FORMAT_RGB24, w, h);

    if (SDL_RenderReadPixels(renderer, NULL, SDL_PIXELFORMAT_ARGB8888,
                             cairo_image_surface_get_data(snap), 4 * w)) {
        puts(SDL_GetError());
        return 7;
    }
    cairo_surface_mark_dirty(snap);
    SDL_RenderPresent(renderer);
    int status = cairo_surface_write_to_png(snap, png);
    cairo_surface_destroy(snap);
    SDL_Quit();
    return status;
}
static D now(void) { return (D)SDL_GetPerformanceCounter() / SDL_GetPerformanceFrequency(); }
#include "checks.h"
int main(int argc, char **argv) {
    reset(argc > 2 ? strtoul(argv[2], 0, 10) : 7);
    if (argc == 5 && (!strcmp(argv[1], "--input") || !strcmp(argv[1], "--small")))
        return simulate(argv[3], argv[4], !strcmp(argv[1], "--small"));
    if (argc == 4 && !strcmp(argv[1], "--replay")) {
        for (Str a = argv[3]; *a; a++)
            if (!act(*a - '0')) {
                dump();
                return 1;
            }
        dump();
        return 0;
    }
    if (argc == 2 && !strcmp(argv[1], "--test"))
        return tests();
    if (argc == 2 && !strcmp(argv[1], "--bench"))
        return bench();
    if (SDL_Init(SDL_INIT_VIDEO)) {
        puts(SDL_GetError());
        return 2;
    }
    SDL_Window *w = SDL_CreateWindow("The Last Berth", SDL_WINDOWPOS_CENTERED,
                                     SDL_WINDOWPOS_CENTERED, 1280, 720, SDL_WINDOW_RESIZABLE);
    if (!w) {
        puts(SDL_GetError());
        return 2;
    }
    SDL_SetWindowMinimumSize(w, 960, 540);
    SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, "linear");
    SDL_Renderer *r = SDL_CreateRenderer(w, -1, 0);
    if (!r) {
        puts(SDL_GetError());
        return 2;
    }

    SDL_Texture *tex =
        SDL_CreateTexture(r, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STREAMING, 1280, 720);
    if (!tex) {
        puts(SDL_GetError());
        return 2;
    }
    canvas();
    D last = now();
    int dirty = 1;
    for (;;) {
        D t = now();
        U displayed = revision;
        SDL_Event e;
        while (SDL_PollEvent(&e)) {
            if (e.type == SDL_QUIT || (e.type == SDL_KEYDOWN && e.key.keysym.sym == SDLK_ESCAPE)) {
                dump();
                SDL_Quit();
                return 0;
            }
            if (displayed == revision)
                event(w, e);
            dirty = 1;
        }
        // Interpret queued events against the frame the player saw.
        if (displayed == revision)
            tick(t - last);
        last = t;
        if (dirty || motion) {
            render();
            cairo_surface_flush(buf);
            SDL_UpdateTexture(tex, 0, cairo_image_surface_get_data(buf), 5120);
            SDL_Rect dst = viewport(w);
            SDL_RenderClear(r);
            SDL_RenderCopy(r, tex, 0, &dst);
            SDL_RenderPresent(r);
            dirty = 0;
        }
        D ms = 33 - (now() - t) * 1000;
        if (ms > 0)
            SDL_Delay(ms);
    }
}
