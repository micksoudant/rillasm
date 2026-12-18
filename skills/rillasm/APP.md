```
rec Ship{i32 hp;f64 x,y;}
Ship fleet[8];
place(i32 i,f64 x,y){fleet[i]=Ship{18,x,y};}
alive(i32 i):i32=fleet[i].hp>0;
pub main():i32{place(0,0,0);i32 n=0;for i:8{n+=alive(i);}return n!=1;}
```
`./rill app a.ra [k.rk] [--json]` checks. Before files add `symbols` or `context NAME...`. `--emit exe -o game` or `--emit obj -o a.o [--save-asm a.s] [--also-wasm w.o]`. Web only `--target wasm32`. `--dev` O1. Globals first, zeroed. `pub` exports, `host sin(f64 x):f64;` imports, default private. Omit void. Group by type. i/u8,16,32,64 f32,f64,char,str,T*. `type V=f64; enum{A,B}`. `keep` persists locals. `for i=2:n{}` i32 bounds once, excludes n, braces required. `T(x)` cast, `sizeof name`. C expressions, statements, pointers, arrays, promotions. Bitwise above comparisons. No runtime bounds checks. k.rk `dot(x,y):u32=x*y` gives `one_dot(x,y)` or `rill_dot(&x,&y,1)`.
