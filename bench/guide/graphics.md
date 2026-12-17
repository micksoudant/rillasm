# RillASM graphics

Python syntax subset. One assignment target, one comparison per condition term. Use and/or, if/elif/else, conditional expressions, while, break, continue, compound updates. Block locals inferred on first assignment. No shadowing, lists, tuple unpacking or imports from Python. Uppercase module constants are literals. Avoid builtin names.

```rill
W=320
def offset(x:i64,n)->i64:return x-i64(n)
def draw(f:buf,c:u32):
 for y in range(200):fill32(f,y*W,W,c)
def main():
 f=buffer(W*200*4)
 draw(f,0xff88aacc)
 if argc()>1 and arg(1)=="--raw":write(f)
 else:
  window("Demo",W,200,2)
  while not keys()&1:
   present(f)
   waitns(16666667)
 return 0
```

main returns u32, other omitted results void. Call void helpers and print from main or void functions. Use u64 by default for integers, parameters, counts, indices, positive-step range counters and API numbers. Match widths exactly, e.g. `v:i64=0`, `i64(i)-1`. Integers wrap. Signed // truncates toward zero, % follows dividend. Use abs via `-x if x<0 else x`.

SDL3 keys mask quit=1 action=2 pause=4. ticks() and waitns(n) use ns. present takes BGRA bytes. Clip before converting coordinates. fill32(f,start,width,color[,pitch,rows]) uses words and u32 color. Other offsets count bytes. copy(dst,offset,src,start,n) permits overlap. save32(f,offset,color). Borrow buf parameters, never return or rebind. write(f) emits bytes, print(n) adds LF, fail(text) exits 1.

argc includes program. arg(i) returns text. Compare text with ==. for ch in named text gives u8. lookup("ABC",ch) returns u8 index or 255. pick(i,8,7,6) indexes u64 literals from zero, missing gives 0. ctz(n) counts trailing zero bits.
