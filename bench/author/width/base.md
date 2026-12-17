---
name: rillasm
description: RillASM 2.0 .rk programs and kernels.
---
```
dot xy=x*y
clip xk:=x>k?k:x
gain(src,!dst,$m,$b):u16:=src*m+b
:=255-x
```
Grouped u32 k scalar. Named $scalar !out. =sum :=map. d(x,y):u8->u64=x*y widens before math. Unsigned wraps. / % nonzero literals.
Stdin bytes x. := filters, u64=x>127 prints count.
`./rill check FILE`, run, build FILE -o APP, asm, header.
