```
rec P{i32 x,y;}
P a[8];
set(i32 i,x,y){a[i]=P{x,y};}
get(i32 i):i32=a[i].x;
pub main():i32{i32 s=0;for i:8{s+=get(i)>0;}return s;}
```
`./rill app a.ra [k.rk] [--json]` checks. Prefix files with `symbols` or `context NAME...`. `--emit exe -o run` or `--emit obj -o x.o --also-wasm w.o`. `--save-asm x.s` keeps listing.
Files share declarations. Globals first, zeroed. `keep` persists locals. Private unless `pub`. Import `host sin(f64 x):f64;`. Omit void. i/u8,16,32,64 f32,f64,char,str,T*. `type V=f64; enum{A,B}`. `for i=2:n{}` i32 bounds once, excludes n, braces required. `sizeof name`. C expressions, pointers, arrays, promotions. Bitwise above comparisons (i32 0/1). No runtime bounds checks. `T(x)` casts, `u8(x+y)` wraps mod 256.
Direct fixed-arity calls `g(f(),f())` evaluate arguments left to right. Split other effects.
k.rk `dot xy=x*y` gives `one_dot(x,y)` or `rill_dot(&x,&y,1)`.
