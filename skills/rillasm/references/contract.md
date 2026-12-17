# Source contract 0.9 • diagnostic schema 1

Use the [grammar examples and C interface](language.md) and [intrinsic signatures](apps.md) with these rules. The 0.2.1 baseline is the skill and examples at Git revision c52d113. Dense ASCII and Han are research adapters. The supported grammar is the typed subset parsed from UTF-8 by Python 3.10+ in exec mode. No Python code runs.

- Statements execute in order. Blocks scope locals. Conditions short circuit left to right and conditional expressions evaluate one arm. Range bounds and step are evaluated once, with a positive u64 step, exclusive end and no counter wrap. Ordinary operand and call argument evaluation order is unspecified. Split dependent effects into statements. Use a standalone assignment for read or option. The arguments of emit print in order.
- Integers wrap at their declared width after each arithmetic operation. Signed values use two's complement, arithmetic right shift, division truncated toward zero and remainder with dividend sign. Shift distances are masked by width minus one. Zero divisor and signed minimum divided by −1 trap, including remainder. Explicit integer narrowing keeps low bits. Floating operations use host IEEE f32/f64 and GCC without contraction. No promise of NaN payload identity. Float to integer conversion is unsupported.
- UTF-8 text is NUL terminated and indexed by byte. Byte buffers and views carry a u64 length. Wire loads and stores are little endian and accept unaligned positions. Indexing outside storage fails. Buffer owners clean up at block exit. Borrowed slices may overlap and copy uses memmove. Bindings cannot be rebound or returned. A records/chunks borrow expires after each iteration. Only scalar values can outlive that storage.
- An ordinary scalar function may call value functions and use put, copy, fail, write, say, save16/32/64, repeat, fill32, emit, digits and signed as statements. This is a call restriction, no purity guarantee. A user function shadowing a built-in takes precedence. Call void user functions and print from main or void functions.
- The C header defines externally callable symbols. Supply valid aligned storage for typed arrays, a common u64 element count, and disjoint outputs. Every Out range must be separate from every other argument, even in an ordinary function forwarding a call. Input arrays may coincide or partially overlap. Supply live storage for buf and text arguments throughout the call. Vector signatures are internal. Use a single application entry point. Its low eight result bits are the exit status. Failure is nonzero or a trap. Trap signals and error wording are platform dependent.
- Run check with --json. Read a single JSON object with schema=1, ok=true, target and functions keyed by name, each with kernel, visibility and abi (null for internal). This performs frontend validation. Build separately to check target availability and linkage. A successful build with --json reports binary and routes. Source errors exit 1 and usage errors exit 2. Read stderr for schema=1, ok=false and error with code, file, line, column, end_line, end_column, message and hint. Coordinates are one-based Unicode code points with exclusive end. Tabs count as one character. CRLF counts as one line break. A missing span is an empty range at 1,1. A syntax error may have an empty range. Stdin is "-" and CLI misuse is "<cli>". Text-producing commands keep their normal success output. The launched program owns its own streams.

## Modules

Start a file with `from pnm import token,raster`. Every dependency must be a regular, non-symlink sibling named with an ASCII identifier and .rill. Imports require a named entry file. Use `@export` above a function in pnm.rill, before any kernel decorator. The import exposes only the named functions to that file. Module constants and helpers stay local. There are no aliases, stars, cycles, nested paths, module main or dynamic loading. Dependencies are checked once, including unused functions. A module export is internal to the resulting native object. Imported kernels currently use GCC. Check JSON includes files in discovery order and module-qualified function keys. Use compact and expand on single files including records, without imports or exports. The examples/projects directory in the repository contains complete image applications.

Floating literal tokens with a decimal point or exponent are parsed as binary64 before conversion. Integer literals in float context round directly to the target width. The rounding mode is nearest with ties to even. The names chunks and records are reserved. Invalid string escapes are syntax errors.

## Records and spans

```rill
@record
class Stats:
    n:u64
    total:i64

def add(a:Span[Stats],v:i64):
    a[0].n+=1
    a[0].total+=v

def main():
    a=Stats(3)
    b=span(a,1,2)
    add(b,-7)
    print(a[1].total)
    return 0
```

Fields are scalars with natural alignment equal to width in bytes. Layout follows declaration order with tail padding to the largest alignment. The generated C checks all offsets and size. Wire formats still use explicit byte operations. A zeroed local value `x=Stats()` supports `x.n` and assignment from another declared value of the same type. A zeroed array `a=Stats(n)` owns one heap block until block exit, including break, continue and return. A view `span(a,start,count)` borrows in element units. Use len on an array or view. Range checks precede byte scaling. Accesses are checked. Compound field updates evaluate the index once.

## Checked updates (0.4)

A bare u8, u16 or u32 variable as an index widens losslessly to u64 for text, byte buffers, typed arrays and record spans. Keep index arithmetic explicit with `a[u64(x)+1]`. Other expression and parameter types are unchanged. For example, `if h[x]<255:h[x]+=1` makes a saturating byte counter when h is a byte buffer and x is a byte.

An indexed compound update requires readable and writable storage (buf or a local Buf). In, Out and text cannot be updated this way. For both fields and elements, evaluate the target index once, check bounds, read the old value, evaluate the right side, apply ordinary typed arithmetic and store at the original address. The right side can observe or mutate the same storage. A failed index check prevents its execution. This sequencing also applies to signed division and remainder. These operations provide no concurrency guarantees.

A span may overlap another span. Mutations are visible through aliases. Pass a named array or slice to a Span parameter. Bindings cannot be rebound, returned or stored in fields. There is no conversion between spans and raw buffers. Export a type with @export above @record. The declaring module determines type identity. A function taking Span is internal to the resulting native object.

## Scalar inference (0.4)

An expected width or typed operand fixes ordinary arithmetic and both arms of a conditional, including in an integer truth test. A decimal literal or a literal-only decimal expression defaults to f64 when unconstrained. With x:f32, both 1.5+x and x+1.5 infer f32. An explicit f64 cast stays f64. Without a fixed operand use the first default width from left to right, then u64. The result of not applied to an integer defaults to its operand width. Comparisons and and/or produce 0 or 1. Integer truth tests accept arithmetic and evaluate only the selected conditional arm.

Earlier 0.4 builds accepted different widths in a conditional used directly as a test. Give both arms one type. With a:u8 and b:u16, use `if (u16(a) if k else b):` or `if (a!=0 if k else b!=0):`.

## Project commands

Use a directory containing rill.json, or pass rill.json directly. The default argument is the working directory. Paths are relative to the manifest. Example manifest with UTF-8 test cases.

```json
{"version":1,"entry":"main.rill","tests":[{"stdin":"a\nb\n","stdout":"2\n"}]}
```

Use a regular sibling entry, unique JSON keys, integer tokens for version and exit, and valid Unicode strings. Supply stdout exactly, including newlines. Optional stdin defaults to empty, args to an empty list of strings and exit to zero. Test runs one process per case in the project directory with a ten-second timeout. Failure reports the zero-based case number. Use trusted code and inputs only.

Use symbols [path] [--name f] for JSON signatures and layout facts even before bodies type check. For functions read parameter names from order and look up their types in args. For records use byte offsets. The export flag means @export within the project. Check JSON is authoritative for native visibility. fmt emits the entry with conservative four-space block indentation, preserving comments. It verifies the syntax tree and falls back to original whitespace if needed. Redirect to a different file for review. Avoid shell redirection onto the input.

An optional `--cache DIR` on asm, build, run and test saves generated assembly. Use a private, trusted directory outside source files. A cache entry is compiler input and must never come from an untrusted source. Checks, preprocessing and linking still run. The whole source graph, code generator, flags, target, toolchain identity, runtime and preprocessed header contents contribute to the key. Cache reuse helps repeated identical builds and can slow down edits. Leave it off when evaluating edited code.
