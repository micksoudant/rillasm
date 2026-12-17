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
Grouped u32 k scalar. Named $scalar !output. = sum, := map, leading := filters stdin bytes x. Unsigned wraps. / % by nonzero literals.
`./rill check FILE`, `run`, `build FILE -o APP`, `asm`, `header`.
