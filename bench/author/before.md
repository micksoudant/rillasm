---
name: rillasm
description: Write and test RillASM 2.0 .rk programs and kernels in a checkout.
---

```
dot xy=x*y
clip xk:=x>k?k:x
gain(src,!dst,$m,$b):u16:=src*m+b
main(x,!out):u8:=255-x
```
Grouped u32, k scalar. Named arrays unless $scalar or !output. Preserve order. = sum, := map. Unsigned wraps. One comparison per select. main maps stdin bytes to stdout.
`./rill check FILE`, `run`, `build FILE -o APP`, `asm`, `header`. See docs/LANGUAGE.md if blocked.
