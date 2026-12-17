/* Optional SDL3 integration. A frame is a BGRA byte span. */
#include <SDL3/SDL.h>
static SDL_Window *rl_win;
static SDL_Renderer *rl_renderer;
static SDL_Texture *rl_texture;
static int rl_w,rl_h;
static void rl_quit(void) {
    SDL_DestroyTexture(rl_texture);
    SDL_DestroyRenderer(rl_renderer);
    SDL_DestroyWindow(rl_win);
    SDL_Quit();
}
static void rl_window(const char *title,uint64_t w,uint64_t h,uint64_t zoom) {
    if (!w || !h || !zoom || zoom>16 || w>16384 || h>16384 || rl_win)
        rl_die("invalid window size or duplicate window");
    rl_w=(int)w; rl_h=(int)h;
    if (!SDL_Init(SDL_INIT_VIDEO) ||
        !SDL_CreateWindowAndRenderer(title,w*zoom,h*zoom,SDL_WINDOW_RESIZABLE,&rl_win,&rl_renderer))
        rl_die(SDL_GetError());
    rl_texture=SDL_CreateTexture(rl_renderer,SDL_PIXELFORMAT_BGRA32,SDL_TEXTUREACCESS_STREAMING,w,h);
    if (!rl_texture || !SDL_SetTextureScaleMode(rl_texture,SDL_SCALEMODE_NEAREST) ||
        !SDL_SetRenderLogicalPresentation(rl_renderer,w,h,SDL_LOGICAL_PRESENTATION_LETTERBOX))
        rl_die(SDL_GetError());
    atexit(rl_quit);
}
static uint64_t rl_keys(void) {
    SDL_Event e;
    uint64_t bits=0;
    while (SDL_PollEvent(&e)) {
        if (e.type==SDL_EVENT_QUIT) bits|=1;
        if (e.type==SDL_EVENT_KEY_DOWN) {
            switch(e.key.scancode) {
                case SDL_SCANCODE_ESCAPE: bits|=1; break;
                case SDL_SCANCODE_SPACE: case SDL_SCANCODE_UP: bits|=2; break;
                case SDL_SCANCODE_P: bits|=4; break;
                default:break;
            }
        }
        if (e.type==SDL_EVENT_MOUSE_BUTTON_DOWN) bits|=2;
    }
    const bool *k=SDL_GetKeyboardState(NULL);
    if (k[SDL_SCANCODE_ESCAPE]) bits|=1;
    if (k[SDL_SCANCODE_SPACE] || k[SDL_SCANCODE_UP] || (SDL_GetMouseState(NULL,NULL)&SDL_BUTTON_LMASK)) bits|=2;
    if (k[SDL_SCANCODE_P]) bits|=4;
    if (k[SDL_SCANCODE_LEFT]) bits|=8;
    if (k[SDL_SCANCODE_RIGHT]) bits|=16;
    if (k[SDL_SCANCODE_DOWN]) bits|=32;
    return bits;
}
static void rl_present(rl_buf img) {
    if(!rl_texture || !SDL_UpdateTexture(rl_texture,NULL,rl_at(img,0,(uint64_t)rl_w*rl_h*4),rl_w*4)
       || !SDL_RenderClear(rl_renderer) || !SDL_RenderTexture(rl_renderer,rl_texture,NULL,NULL)
       || !SDL_RenderPresent(rl_renderer)) rl_die(SDL_GetError());
}
static inline uint64_t rl_ticks(void) {return SDL_GetTicksNS();}
static inline void rl_waitns(uint64_t n) {SDL_DelayNS(n);}
