"""Small frozen cards and native, editable modules."""
modes=["plain","ascii","han","rust","go","go","rust","han","ascii","plain"]
common="""RillASM. Import using from view import render. buffer(256) allocates 256 zeroed bytes. chunks(4096) iterates input buffers, then iterate each named buffer for u8 bytes. Indices must be u64. Literals infer u64 alone or take context width. No implicit widening. First assignment declares per block. Use h[i]=h[i]+1 for indexed increments. say("...") writes text, write(b) writes a whole buffer. Use + - * // % and comparisons. Example sums all bytes.
"""
cards={"plain":common+"""Python subset. Indent blocks. Use if condition: and for i in range(256):. Cast u8(x) or u64(x).
def main():
 s=0
 for b in chunks(4096):
  for x in b:s+=u64(x)
 print(s)
 return 0
""",
"rust":"Rust 2021, std only. main.src becomes main.rs. view.src becomes view.rs. Declare mod view; and use view::render. Build with rustc -O.\n",
"go":"Go, standard library only. main.src becomes main.go. view.src becomes view.go. Both files are package main. Build together with go build.\n"}
starter={"plain":"@export\ndef render(h:buf):write(h)\n",
"rust":"""pub fn render(h:&[u8;256]){
 use std::io::Write;
 std::io::stdout().write_all(h).unwrap();
}
""",
"go":"""package main
import "os"
func render(h *[256]byte){os.Stdout.Write(h[:])}
"""}
for m,prefix in [("ascii","@?U="),("han","每如无回")]:
    f,c,u,r=prefix
    cards[m]=common+f"""Brace grammar. One statement per line or separate with ;. Closing brace terminates statements. Use {c}condition{{...}}, {f}i 256{{...}} for 0..255, and {u}(x) for u64 cast. A bare block defines main, {r}0 returns success.
{{s=0;{f}b:chunks(4096){{{f}x:b{{s+={u}(x)}}}}print(s);{r}0}}
"""
    starter[m]="@export;def render(h:buf){write(h)}\n"
