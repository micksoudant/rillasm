# RillASM 0.2 applications

The [kernel ABI](language.md) remains available. Type inference, text, bytes, vectors and SDL3 primitives extend ordinary functions. The compiler accepts one module, compiled with GCC. Linux x86-64 is the tested system.

## Syntax and control

```python
CHUNK = 8192

def main():
    data = buffer(CHUNK)
    if argc() > 1: source(arg(1))
    while True:
        n = read(data,0,CHUNK)
        if not n: break
        write(data,0,n)
    return 0
```

- Uppercase module constants are integer, decimal or text literals declared before use. They are substituted into expressions. Keep names distinct from locals.
- First assignment declares a local, inferring from typed operands or defaulting integers to u64 and floats to f64. Use explicit declarations to choose a different width. Scalar parameters still require annotations. An omitted return type means u32 on main and void on ordinary procedures. The kernel shorthand takes precedence.
- Use comparisons, integer truth, True/False, short-circuit and/or, not, conditional expressions, break and continue. Compound assignment only works on scalar names. Declarations inside a block stay in that block. No shadowing.
- Additional integers are u16, i32 and i64. Signed operations use two's-complement wrapping on the supported GCC target. Right shift of a negative signed value is arithmetic. Signed // truncates toward zero and % has the dividend's sign. Zero divisors and signed minimum divided by −1 trap, including remainder. Signed kernels are unavailable.
- Use separate statements for side effects. GCC evaluation order for different operands and call arguments is unspecified. Do not mix buffered read_byte with raw read. `read` and `option` require standalone assignments.

## Text, arguments and I/O

Text is an immutable NUL-free UTF-8 literal or a borrowed argv string. Indexing and len count bytes. Comparison uses strcmp. A named text variable supports indexing and returns u8. Use `say(s)` for exact output and `fail(s)` for stderr and exit 1.

- `argc()` includes the executable. `arg(i)` returns text. `source(path)` selects the input file or "-" for stdin.
- In a loop, assign `opt = option("d/decode w/wrap= help")`. Options return the short name if present or the long name otherwise, and "" ends parsing. An equals sign requires an argument. `argument()` gives the current argument. `first()` is the index of the first remaining operand after parsing. `number(s)` parses unsigned decimal, rejects malformed or negative input and saturates on overflow.
- `b = buffer(n)` allocates n zeroed bytes. The buffer binding is fixed. Storage is released on scope exit. A `buf` parameter borrows mutable bytes. `s = slice(b,start,n)` creates an independently sized view sharing the same storage. A function cannot return buf. Calls may pass multiple views, including overlapping ones. Use the separate In/Out roles for restricted equal-size kernels.
- `read(b,pos,n)` returns a u64 byte count, possibly short, or zero at EOF for nonzero requests. `write(b,pos,n)` completes the requested output or fails. Interrupted operations retry. `copy(dst,pos,src,start,n)` permits overlap. `fill32(b,wordIndex,count,color)` fills little-endian u32 words. Bounds violations trap.
- `rill run file.rill --args ...` passes the remaining command line verbatim. Build a binary first to avoid compiler overhead when benchmarking.

## Byte vectors

A v64 has 64 byte lanes. Functions using v64 in signatures are internal. Use `--target dispatch` on an executable for a CPU check before entering the wide implementation, or `--target portable` for scalar reference operations. `wide()` is 1 on the VBMI path and 0 otherwise. Native target output is host-specific. Dispatch applies to an application's main entry, not arbitrary exported library functions.

| Operation | Meaning |
|---|---|
| get(b,i), put(b,i,v[,n]) | Read 64 bytes or write the first n bytes, default 64. No overread is allowed. |
| lanes("020100",4) | Repeat a hex byte pattern to 64 lanes, adding the optional step per repetition modulo 256. |
| ascii64(s), splat(x) | A literal of exactly 64 ASCII characters or one repeated u8. |
| lookup(s,ch), inverse(s,offset) | Invert a literal of unique ASCII bytes. Missing values give 255. Return a single index or 64 consecutive entries. |
| perm(a,i), table(a,b,i) | Select lanes from a or concatenated a,b. Use the low 6 or 7 index bits. |
| bits(a,s) | For each output byte, rotate its little-endian 64-bit group right by the matching shift modulo 64 and take the low byte. |
| pair8(a,b) | Multiply unsigned bytes by signed bytes, add adjacent products and saturate to signed 16-bit. |
| pair16(a,b) | Multiply signed 16-bit pairs and sum adjacent products modulo 2³². |
| mask(v), match(v,x), pop(n) | High bits, byte equality mask or u64 population count. Bit zero denotes the first lane. |

Vectors support lane-wise wrapping + and − and bitwise &, | and ^.

## Display

SDL3 headers and library are required only for these functions. `window(title,w,h,zoom)` initializes one resizable, letterboxed window. `present(buf)` presents w × h BGRA pixels. `keys()` polls input and returns a u64 mask. Bits 0 through 5 mean quit/Esc, Space/Up/left mouse, P, Left, Right and Down. `ticks()` returns elapsed SDL nanoseconds and `waitns(n)` delays. Keep these calls on the main thread.

## Agent source forms

Both `compact` and `expand` parse and recheck the result against the original function signatures and lowered bodies. They drop comments and normalize literal spelling. Compact tries removing redundant local type annotations, using compound assignment and tightening spacing. Expand makes declarations, return types and kernel signatures explicit. Never use these forms to overwrite the only annotated source. Measure tokens with the intended tokenizer.
