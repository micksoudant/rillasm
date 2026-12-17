---
name: rillasm
description: RillASM 2.0 .rk
---
```
dot xy=x*y
add xk16:=x+k
d xy8/64=x*y
g(a,!b,$c):u16:=a*c
```
u32 default. k scalar o first output. 8/64 widens before math. Named $scalar !out. =sum :=map. Wrap. / % nonzero literals.
Bytes x stdin. :=255-x filters, u64=x>127 prints count.
`./rill check FILE` run build -o APP asm header
