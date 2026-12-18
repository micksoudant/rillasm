```
rec P{i32 x,y;}
P a[8];
set(i32 i,x,y){a[i]=P{x,y};}
get(i32 i):i32=a[i].x;
pub main():i32{i32 s=0;for i:8{if(get(i)>0)s++;}return s;}
```
`./rill app [symbols|context NAME...] a.ra [k.rk] [--json]` checks/queries. `--emit exe -o run` or `--emit obj -o x.o --also-wasm w.o [--save-asm x.s]`.
Shared declarations. Globals first, zeroed. `keep` persists locals. Private unless `pub`. `host sin(f64 x):f64;` imports. Omit void. i/u8,16,32,64 f32,f64,char,str,T*. `type V=f64; enum{A,B}`. `for i=2:n{}` i32 bounds once, excludes n, braces required. `sizeof name`. C expressions/promotions. Bitwise above comparisons (i32 0/1). Unchecked indexing. `T(x)` casts, `u8(x+y)` wraps.
Fixed-arity names and variable callbacks (incl fields/elements) `g(f(),f())` evaluate callee then args left to right. Split other effects.
k.rk `dot xy=x*y` gives `one_dot(x,y)` or `rill_dot(&x,&y,1)`.
