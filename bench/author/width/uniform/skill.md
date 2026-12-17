---
name: rillasm
description: RillASM .rk
---
=sum :=map. Wrap. / % nonzero literals.
add xk16:=x+k omit first output o. k scalar. u32 default.
d xy8/64=x*y widens before math.
g(a,!b,$c)16:=a*c
s($k,t)8/16=t==k
stdin bytes x. :=255-x filters, u64=x prints sum.
./rill check FILE run build -o APP asm header
