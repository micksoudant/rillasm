// Feed the release's own input, clock and renderer. One video frame per two physics ticks.
#define main linux_application
#include "linux.c"
#undef main
static void show(int frames) {
    for (int i = 0; i < frames; i++) {
        tick(1. / 30);
        render();
        cairo_surface_flush(buf);
        if (fwrite(cairo_image_surface_get_data(buf), 5120, 720, stdout) != 720)
            exit(4);
    }
}
static void choose(int k, int frames) {
    input(k);
    show(frames);
}
int main(void) {
    canvas();
    reset(17);
    show(51);
    choose(1, 42);
    choose(1, 27);
    choose(1, 37);
    held(2);
    show(20);
    held(4);
    show(36);
    held(1);
    show(24);
    held(0);
    show(25);
    choose(1, 0);
    assert(g.screen == FIGHT);
    choose(3, 45);
    choose(1, 90);
    choose(1, 0);
    choose(2, 60);
    held(1);
    show(15);
    held(0);
    show(30);
    choose(1, 30);
    assert(g.screen == LEARN);
    show(35);
    choose(1, 38);
    choose(1, 60);
    choose(1, 25);
    choose(3, 27);
    held(1);
    show(14);
    held(0);
    choose(1, 65);
    assert(talk == 1);
    choose(1, 60);
    choose(1, 50);
    choose(3, 22);
    choose(3, 26);
    choose(1, 20);
    choose(1, 57);
    choose(1, 57);
    assert(g.screen == RESCUE);
    choose(2, 34);
    choose(1, 45);
    choose(1, 43);
    choose(2, 20);
    choose(3, 40);
    choose(3, 15);
    choose(1, 18);
    choose(1, 73);
    choose(1, 0);
    assert(g.screen == FIGHT && g.rival);
    choose(3, 45);
    choose(1, 90);
    choose(1, 0);
    choose(2, 15);
    choose(4, 30);
    choose(3, 30);
    assert(g.screen == END && g.result == HOME);
    show(67);
    return 0;
}
