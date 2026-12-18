```
rec P{i32 x,y;}
inc(i32 x):i32=x+1;
P a[8];
set(i32 i,x,y){if(i<0||i>=8)return;a[i]=P{x,y};}
pub f(u16* p,i32 n,u32 k):u64{u64 s=0;for i:n{s+=u64(k)*p[i];}return s;}
```
`./rill app a.ra --emit obj -o a.o`
Globals zeroed. `pub` exports. Omit void. `for i=1:n{}` excludes n. Bitwise above comparisons 0/1. u8,u16 promote to i32. `u8(x+y)` wraps. Cast before product.
