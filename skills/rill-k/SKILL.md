---
name: rill-k
description: Write or repair experimental .rk kernels in a RillASM checkout.
---

```
dot ab=a*b
clip bka:=b>k?k:a
gain(src,!dst,$scale,$bias):u16:=src*scale+bias
```
Grouped u32, k scalar. Named inputs are arrays unless $scalar or !output. = sum, := map. Preserve argument order. Unsigned wraps. One comparison per select.
`./rill-k check FILE`, `asm`, `header`. Equal lengths, separate output. See `agent/KERNEL.md` if blocked.
