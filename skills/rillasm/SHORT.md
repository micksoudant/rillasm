---
name: rillasm
description: Build and repair RillASM (.rill).
---

Use rill or `python3 -E -S -B <skill>/scripts/rill.py`. Never run as Python.
```rill
def main():
 b=slurp();n=0
 for x in b:n+=u64(x)
 print(n);return 0
```
Plain integers default u64, buf elements u8. Cast widths. print adds LF, write(b) raw.
`rill ref` lists topics. Try `rill ref loops,bytes` or built-in names.
rill check FILE -q, symbols . -q --name f, test . -q (trusted).
