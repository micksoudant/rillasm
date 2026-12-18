```
rec Ship{i32 hp;f64 x,y;}
Ship fleet[8];
place(i32 i,f64 x,y){fleet[i]=Ship{18,x,y};}
alive(i32 i):i32=fleet[i].hp>0;
pub main():i32{place(0,0,0);i32 n=0;for i:8{n+=alive(i);}return n!=1;}
```
`./rill app a.ra [k.rk] [--json]` checks. Prefix files with `symbols` or `context NAME...`. Build `--emit exe -o game`, `--emit obj -o a.o --save-asm a.s` or `--target wasm32 --emit obj -o w.o`. `--dev` faster build. Globals before use. `pub` exports, `host sin(f64 x):f64;` imports, default private. Omit void result. Repeat types on change. i/u8,16,32,64 f32,f64,char,str,T*. `type V=f64; enum{A,B}`. Globals zeroed. `keep` persists locals. `for i=2:n{}` i32 bounds once, excludes n, braces required. `T(x)` cast, `sizeof name`. C expressions, statements, pointers, arrays, promotions. Bitwise above comparisons. No runtime bounds checks. k.rk `dot(x,y):u32=x*y` gives `one_dot(x,y)` or `rill_dot(&x,&y,1)`.
