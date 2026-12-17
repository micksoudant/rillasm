---
name: rill-k
description: Write or repair experimental .rk kernels in a RillASM checkout.
---

```
dot ab=a*b
clip bka:=b>k?k:a
```
One per line. Keep unique lowercase input letters in order, even unused. Require an array. Optional scalar k. = sum, := map (implicit output o).
Wrapping u32. Decimal, Python precedence, + - * << >> & ^ |. Shifts mod 32. Comparisons give 0/1. One comparison per select. No indexing.
`./rill-k check FILE`, `asm`, `header`. Equal lengths, separate output.
