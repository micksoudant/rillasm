---
name: rillasm
description: RillASM 2.0 .rk
---
=sum :=map. Unsigned wrap. / % nonzero literals.
u32 add xk:=x+k omits first output o. k scalar.
Named g(a,!b,$c):u16:=a*c
d(x,y):u8->u64=x*y widens before math.
Stdin bytes x. :=255-x filters, u64=x>127 prints count.
./rill check FILE run build -o APP asm header
