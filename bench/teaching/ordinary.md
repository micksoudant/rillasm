---
name: rill
description: Write or repair .rill kernels in a RillASM checkout.
---

```
def dot(a,b):return sum(a*b)
def clip(o,b,k:u32,a):store(o,k if b>k else a)
```
One per line. Keep unique lowercase input letters in order, even unused. Require an array. Optional scalar k:u32. sum reduces, store maps (output o first).
Wrapping u32. Decimal, Python precedence, + - * << >> & ^ |. Shifts mod 32. Comparisons give 0/1. One comparison per select. No indexing.
`./rill check FILE`, `asm`, `header`. Equal lengths, separate output.
