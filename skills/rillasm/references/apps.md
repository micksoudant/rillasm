# RillASM 1.0 applications

See the [positional signature list](signatures.txt) for exact arguments and results. The [kernel ABI](language.md) remains available. Type inference, text, bytes, vectors and SDL3 primitives extend ordinary functions. See [the contract](contract.md) for project files, lifetime rules and the Linux C ABI.

## Syntax and control

```python
CHUNK = 8192

def main():
    data = buffer(CHUNK)
    if argc() > 1: source(arg(1))
    while True:
        n = read(data)
        if not n: break
        write(data,n)
    return 0
```

- Uppercase module constants are integer, decimal or text literals declared before use. They are substituted into expressions. Keep names distinct from locals.
- First assignment declares a local, inferring from typed operands or defaulting integers to u64 and floats to f64. Use explicit declarations to choose a different width. Untyped ordinary parameters are u64. Use explicit types for text, buf, v64 or other scalars. Arithmetic never implicitly widens. For example, use u64(b[i]) before adding a byte to a u64. An omitted return type means u32 on main and void on ordinary procedures. The kernel shorthand takes precedence.
- Use comparisons, integer truth, True/False, short-circuit and/or, not, conditional expressions, break and continue. Compound assignment works on scalar names, record fields and readable, writable elements. In h[x]+=1 the index is checked once and the old value is loaded before the right side. A single unsigned index variable widens to u64. Declarations inside a block stay in that block. No shadowing.
- Additional integers are u16, i32 and i64. Signed operations use two's-complement wrapping on the supported GCC target. Right shift of a negative signed value is arithmetic. Signed // truncates toward zero and % has the dividend's sign. Zero divisors and signed minimum divided by −1 trap, including remainder. Signed kernels are unavailable.
- Use one target per assignment and one operator per comparison. Join comparisons with and/or. Cast before arithmetic to change its width or sign. For example, use `i64(i)-1` for a signed difference from a u64 counter.
- Byte positions, buffer lengths, argc, arg indices, pick indices and results, fill32 word counts, pitch and rows use u64. The fill32 color is u32. The lookup byte argument and result are u8.
- Use separate statements for side effects. GCC evaluation order for different operands and call arguments is unspecified. All input primitives share the selected stream position. `read` and `option` require standalone assignments.

- Use `for i in range(end)`, `range(start,end)` or `range(start,end,step)` with u64 bounds, exclusive end and positive step. Iterate bytes with `for c in name` on a named text or buf. The byte is u8. Use a separate binding for a slice first.
- `pick(i,7,9,13)` selects a zero-based constant u64, giving zero outside the table. Use nonnegative integer literals. `ctz(u64)` counts trailing zeros, returning 64 at zero. `mulmod(a,b,m)` computes the exact u64 product modulo nonzero m.

## Text, arguments and I/O

- In main, use `batch()` to buffer stdout across calls and `batch(0)` to flush and resume direct writes. Normal return flushes and checks errors. Numeric print still flushes. Flush before waiting for interactive input. Traps may lose pending output.
- `utf8(b)` returns u64 1 for a well-formed UTF-8 buf, including empty or embedded NUL, else 0. No normalization.

Text is an immutable NUL-free UTF-8 literal or a borrowed argv string. Indexing and len count bytes. Comparison uses strcmp. A named text variable supports indexing and returns u8. Use `say(s)` for exact output without an added newline and `fail(s)` for stderr and exit 1.

- `argc()` includes the executable. `arg(i)` returns text. `source(path)` opens the input file from its beginning or selects "-" to resume stdin, including buffered bytes. Switching away from a file closes it. A declaration `ch:u32=read_byte()` in main reads the next byte or 4294967295 on EOF or error.
- In a loop, assign `opt = option("d/decode w/wrap= help")`. Options return the short name if present or the long name otherwise, and "" ends parsing. An equals sign requires an argument. `argument()` gives the current argument. `first()` is the index of the first remaining operand after parsing. `number(s)` parses unsigned decimal, rejects malformed or negative input and saturates on overflow.
- `b = buffer(n)` allocates n zeroed bytes. The buffer binding is fixed. Storage is released on scope exit. A `buf` parameter borrows mutable bytes. `s = slice(b,start,n)` creates an independently sized view sharing the same storage. A function cannot return buf. Calls may pass multiple views, including overlapping ones. Use the separate In/Out roles for restricted equal-size kernels.
- `read(b,pos,n)` returns a u64 byte count, possibly short, or zero at EOF for nonzero requests. `write(b,pos,n)` completes the requested output or fails. Interrupted operations retry. `copy(dst,pos,src,start,n)` permits overlap. `fill32(b,wordIndex,count,color)` fills little-endian u32 words. Append pitch and rows for a rectangle, e.g. `fill32(b,y*480+x,w,color,480,h)`. Width, pitch and start count words. For a nonempty fill pitch must be at least width and the last row must fit. Zero width or height requires only a start at or before the end. Bounds violations trap before any writes.
- `rill run file.rill --args ...` passes the remaining command line verbatim. Build a binary first to avoid compiler overhead when benchmarking.

## Short forms and binary data

- `for b in chunks(n):` yields borrowed buf blocks of up to n bytes until EOF. `for b in records(n):` yields batches ending in LF plus a possible final fragment at EOF. Each batch can include many records. Receiving a batch consumes it in full. Read-ahead beyond it remains available to the next reader, including after break or return. Storage lasts one iteration and grows to fit the longest line. Use a positive n. `b=slurp()` owns all remaining bytes in memory. `filesize()` gives regular-file size or UINT64_MAX.
- `read(b)` and `write(b)` request the entire buffer, or add n for its first n bytes. Reads may be short. `print(x)` prints a number and LF. `emit(a,b,...)` writes text, integers and byte buffers in order without separators or LF. `digits(n[,width])` left-pads unsigned output with spaces up to width 64. `signed(i64)` writes signed decimal. `end=decimal(b,pos,n)` writes unsigned ASCII digits into b and returns the offset just after them.
- `count(b,x)` counts byte x. `find(b,start,end,x)` returns the first matching byte index in [start,end), or end on a miss. `same(b,pos,text)` tests for a literal or text variable at pos. `compare(a,b)` compares buf contents lexicographically, returning negative, zero or positive i64.
- `load16(b,pos)`, `load32`, `load64` and `save16(b,pos,value)`, `save32`, `save64` use unaligned little-endian **byte** offsets and unsigned values of that width. Use `be16(b,pos)`, `be32` and `be64` to read big-endian u16, u32 and u64 instead. Each checks the full width before reading. `repeat(b,pos,distance,n)` copies n prior bytes forward starting distance bytes behind pos, including overlaps. Bounds are checked.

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

`between(v,lo,hi)` returns a u64 bit mask for the inclusive u8 interval, zero for reversed bounds. `fastmask()` reports availability of a SIMD mask implementation, including baseline x86-64. Vectors support lane-wise wrapping + and − and bitwise &, | and ^.

## Display

SDL3 headers and library are required only for these functions. `window(title,w,h,zoom)` initializes one resizable, letterboxed window per process. Width and height must each be 1 through 16384, zoom 1 through 16. `present(buf)` presents w × h BGRA pixels. `keys()` polls input and returns a u64 mask. Bits 0 through 5 mean quit/Esc, Space/Up/any mouse press or held left button, P, Left, Right and Down. `ticks()` returns elapsed SDL nanoseconds and `waitns(n)` delays. The window dimensions, zoom, keys result, ticks result and waitns argument use u64. Keep these calls on the main thread.

## Agent source forms

Both `compact` and `expand` parse and recheck the result against the original record layouts, function signatures and lowered bodies. They drop comments and normalize literal spelling. Compact tries removing redundant local type annotations, using compound assignment and tightening spacing. Expand makes declarations, return types and kernel signatures explicit. Never use these forms to overwrite the only annotated source. Measure tokens with the intended tokenizer.
