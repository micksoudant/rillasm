```
rec Ship{i32 hp;f64 x,y;}
Ship fleet[8];
move(i32 i,f64 x,y){fleet[i].x+=x;fleet[i].y+=y;}
alive(i32 i):i32=fleet[i].hp>0;
pub main():i32{fleet[0]=Ship{18,0,0};i32 n=0;for i:8{n+=alive(i);}return n!=1;}
```
`./rill app a.ra [k.rk] [--json]` checks. Add `--emit exe -o game` or `--emit asm` or `--target wasm32 --emit obj -o game.o`. Ordered files share names. `pub` exports. `host sin(f64 x):f64;` imports. Unmarked functions private. Omit result for void. Repeat parameter type only on change. Types i/u8,16,32,64, f32,f64,char,str,T*. `type V=f64;` `enum{A,B}`. Globals zeroed. `keep` persists locals. `for i=2:n{...}` excludes n. Bounds evaluated once before binding i32 i. Braces required. T(x) casts. sizeof name. C-style expressions, statements, arrays, pointers and promotions. Bitwise binds above comparisons. No bounds checks. `dot(x,y):u32=x*y` in k.rk gives `one_dot(x,y)` for one lane. `rill_dot(&x,&y,1)` calls its full ABI.
