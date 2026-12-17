"""Generate parallel author cards and the supplied maintenance task."""
COMMON="""Integer variables infer u64 from literals and u8 from bytes. No implicit widening. First assignment declares within a block. Declare state outside loops. Arithmetic wraps. Use + - * % +=, comparisons == != < >, integer truth, and or not. print(x) prints a number and LF. chunks(4096) iterates borrowed input buffers of at most 4096 bytes. Iterating a named buffer yields u8 bytes. Choose short identifiers. Example below sums byte values modulo 2^64.
"""
CARDS={"plain":COMMON+"""Python-shaped subset. def main(): starts the program. Indent nested blocks with spaces. Use for b in chunks(4096): and for x in b: for iteration, if test: and else: for branches. Use u64(x) to widen a byte. Use return 0 for success.
def main():
 s=0
 for b in chunks(4096):
  for x in b:s+=u64(x)
 print(s)
 return 0
"""}
EDITS={"plain":"""def main():
 n=0
 for b in chunks(4096):
  p=0
  for x in b:
   if x==255:
    if not p:n+=1
    p=1
   else:p=0
 print(n)
 return 0
"""}
for key,chars in [("ascii","@?:U="),("han","每如别无回")]:
    f,q,e,u,r=chars
    CARDS[key]=COMMON+f"""Brace grammar. A bare {{...}} is main. Use ; or newline between statements. No separator needed after }}. Use {f}b:chunks(4096){{...}} and {f}x:b{{...}} for iteration, {q}test{{...}} and {e}{{...}} for branches. Use {u}(x) to widen a byte. Use {r}0 for success. x++ means x+=1.
{{s=0;{f}b:chunks(4096){{{f}x:b{{s+={u}(x)}}}}print(s);{r}0}}
"""
    EDITS[key]=f"{{n=0;{f}b:chunks(4096){{p=0;{f}x:b{{{q}x==255{{{q}not p{{n++}}p=1}}{e}{{p=0}}}}}}print(n);{r}0}}\n"
