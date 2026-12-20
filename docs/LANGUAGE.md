# RillASM 2.x kernel grammar

For mutable state, functions and host calls, see [applications](APPLICATIONS.md). This page describes the kernel grammar. For a standalone stdin program, an agent can start with the [stream card](../skills/rillasm/STREAM.md) alone.

Use the [checkout skill](../skills/rillasm/SKILL.md) and `./rill check FILE.rk --json`. In the skill, the first three examples are library declarations. Each of the last two is a separate program. The command list names alternatives for `./rill`.

```text
dot xy=x*y
split xyk:=y>=k?y-x:x<<y
gain(src,!dst,$scale,$bias):u16:=src*scale+bias
energy(left,right):f32=left*right
```

Every expression computes one lane. `=` sums all lanes in order. `:=` stores one result per lane. Keep every argument in the listed order even when unused. The caller supplies one shared element count last. Zero elements return a zero sum or leave the output untouched.

## Two signature forms

| Rule | Grouped | Named |
|---|---|---|
| Input array | One lowercase letter except k and o | Unmarked identifier, including k or o |
| Broadcast scalar | k only, anywhere | Prefix each with `$` in the declaration only |
| Map destination | Implicit o, first | Mark exactly one `!` in its actual argument position |
| Sum destination | None | None |
| Width | u32 | Required once after the closing parenthesis |
| Example | `clip ykx:=y>k?k:x` | `clip(!o,y,$k,x):u32:=y>k?k:x` |

The two examples have identical interfaces. **Moving to a named signature requires marking the scalar and output explicitly.** For example `f(x,k):u32=x+k` takes two arrays. A named map may fill an output from just a scalar, as in `paint($value,!dst):u32:=value`. A grouped declaration needs at least one array input. Every sum needs at least one input array. All arguments have the same element type. A widening sum may return a wider type. An output cannot be read, even in an unused branch.

## Grammar

One ASCII declaration per nonblank line. Spaces and tabs separate tokens. A space or tab is required between a grouped name and its input letters. Identifiers and adjacent markers such as `$bias`, `!dst`, `:=` and `<<` cannot be split. No comments, indexing, general function calls, unary operators or statements in expressions.

```text
declaration = ":=" expr
            | "u64" "=" expr
            | name WS letters result expr
            | name "(" arg {"," arg} ")" ":" width result expr
            | name "(" arg {"," arg} ")" ":" width "->" width "=" expr
arg         = ["$" | "!"] name
width       = "u8" | "u16" | "u32" | "u64" | "f32" | "f64"
result      = "=" | ":="
expr        = comparison ["?" expr ":" expr]
comparison  = or_expr [("==" | "!=" | "<" | "<=" | ">" | ">=") or_expr]
or_expr     = xor_expr {"|" xor_expr}
xor_expr    = and_expr {"^" and_expr}
and_expr    = shift {"&" shift}
shift       = add {("<<" | ">>") add}
add         = product {("+" | "-") product}
product     = atom {"*" atom | ("/" | "%") nonzero_integer_literal}
atom        = name | number | "(" expr ")" | ("min" | "max") "(" expr "," expr ")"
```

- A name begins with an ASCII letter or underscore, followed by letters, digits or underscores. Use distinct argument names and unique kernel names. Only `main` has a special signature. Names are case-sensitive. Grouped letters are unique lowercase ASCII letters.
- Binary operators associate left. Bitwise operators bind **more tightly** than comparisons. Comparison chains are invalid. Ternaries associate right and require one unsigned comparison at the root of their condition. Write `x!=0?1:0`. For a combined flag use `((x<k)&(y==0))!=0?9:0`. Both branches are checked.
- Unsigned operations and sums wrap at the declared width. Shifts mask distances by width minus one. Comparisons produce 0 or 1. Counting 256 matches with a u8 sum yields zero. There is no implicit widening.
- Unsigned `/` gives the integer quotient, rounded down, and `%` gives the remainder. Both take a positive integer literal in range, optionally parenthesized. Dynamic divisors and zero are rejected. Multiplication, division and remainder have equal precedence. `x/16` lowers to `x>>4`. After validation, division by one and constant shifts with zero masked distance disappear. In `u8->u64` the distance wraps at 64. A shift by eight still changes the result.
- `min(a,b)` and `max(a,b)` take exactly two unsigned expressions. Both operands are checked. Ordinary names `min` and `max` stay valid. The compiler can fold constant extrema and remove clamps at proven bounds. For example, `u64=min(x*x,65025)` is the same as `u64=x*x`. The tighter `min(x*x,255)` still clamps.
- Numbers are unsigned decimal digits (leading zeros allowed), `0x` hex or `0b` binary. Floating widths also accept a decimal point and decimal exponents such as `.25` and `1e-3`. Use literals in range. Floating expressions allow only `+ - *`. Products and sums round separately. Use the [default floating-point environment](STABILITY.md#conditions-and-limits) with round-to-nearest-even and gradual underflow. Use `0-x` for subtraction from zero. Check the exact literal against the maximum finite value before rounding. Conversion uses binary64 first, then rounds to binary32 for f32. Out-of-range values are rejected. Tiny values can round to zero.
- At least one declaration is required. The parser limits recursive expression descent to 96 and operation depth to 256. Direct emission also has a finite register budget.

## Widening sums

`d(x,y):u8->u64=x*y` takes two byte arrays and returns a u64. The arrow applies to sums and requires a strictly wider unsigned type. Every input including a `$` scalar keeps its original type in the interface. Zero-extend it before evaluating the expression. Literals, arithmetic, shifts, comparisons and accumulation use the wider width. This rule supports all six increasing pairs of u8, u16, u32 and u64. A change to either width fails `--against`.

For one pair of bytes equal to 255, `d(x,y):u8=x*y` returns 1 and `d(x,y):u8->u64=x*y` returns 65,025. Use `d(x,y):u8->u64=x*y&255` to sum only the low byte of each product. Unsigned overflow still wraps at the computation width.

## Executables

`u64=EXPR` declares `main(x):u8->u64=EXPR`. Each input byte x contributes one u64 term. The driver adds block sums modulo 2⁶⁴, including short reads and the last partial block. At EOF it writes one unsigned decimal number and a newline. Empty input prints `0` followed by a newline. A read error aborts without printing a partial total. Write failure yields a nonzero exit. The [native](../compiler/sum.s) and [portable](../compiler/sum.c) drivers share this contract. The standalone form and the byte map below each declare main, so a file can use only one.

`u64=x>127` counts bytes above 127. `u64=x` adds all input bytes. `u64=x*x` sums their squares. For unsigned inputs, `a>b?1:0` simplifies to `a>b` and `a>b?0:1` to `a<=b`. A widened byte's high bit can be tested with `(x&128)!=0`. Since a byte square is at most 65,025, `x*x%65536` preserves exactly the square in a u64 stream. The compiler checks both branches before simplifying. The existing u8 sum in a library still wraps modulo 256.


`:=EXPR` declares `main(x,!out):u8:=EXPR`. For example, `:=x^255` inverts every input byte. This fixed interface and the named entry point cannot coexist in one file. Use the named form when preserving custom argument names under `--against`.

`main(src,!dst):u8:=EXPR` maps a byte stream from standard input to standard output. Choose any valid parameter names. The roles, order and width are fixed. The native driver supplies disjoint arrays in blocks up to 65,536 bytes, including any final partial block. A short stream may wait for EOF. Empty input produces empty output. I/O failure yields a nonzero exit. Each output depends only on the current byte.

`./rill build FILE.rk -o PROGRAM` links byte maps with the [Linux x86-64 driver](../compiler/stream.s) for fully direct modules or [the C driver](../compiler/stream.c) otherwise. `./rill run FILE.rk` builds temporarily and runs the result locally. Use trusted code and compiler tools. There is no sandbox. Cross builds need a target sysroot. Run cross-built programs on an appropriate machine or emulator. These commands require `main`. Other declarations are independent exports. There are no calls between declarations, user-defined mutable state, modules, explicit loops or signed lanes.

## Libraries and edits

Use `check`, `header`, `c` or `asm` on a file, or `-` for stdin. Redirect with `-o FILE`. Use `--json` for structured diagnostics on stderr or successful check output on stdout. Build can also take source on stdin. Run reserves stdin for program data.

```sh
./rill header demos/kernels.rk
./rill asm demos/kernels.rk --target avx2 -o kernels.s
printf 'mix ykx:=y*k+x\n' > original.rk
printf 'mix(!o,y,$k,x):u32:=y*k\n' | ./rill check - --against original.rk --json
```

`--against` checks the set of declarations, parameter names, order, roles and element types. The edit retains the unused x. Test output values separately. The C ABI exports `rill_NAME` with arguments in declaration order followed by `uint64_t count`. Both header modes prefix parameter names with `rillpriv_` to avoid collisions with common host macros. The JSON ABI keeps its original spelling. Supply naturally aligned equal-length arrays and a separate writable destination. No implicit bounds or alias checks occur across the C interface.

When using `-o`, provide a separate output path. The CLI rejects existing output files that share an inode with the source, including a regular file redirected to `-`, or the `--against` file. Use trusted paths throughout compilation.

### Fixed-interface edits

```sh
./rill sig demos/kernels.rk
printf 'clip max(x,k)\ndot x+y\n' | ./rill edit demos/kernels.rk -o new.rk
./rill sig new.rk --only gain
printf 'm\n' | ./rill edit new.rk --only gain -o next.rk
./rill check next.rk --against demos/kernels.rk
```

`sig` returns declaration prefixes through the assignment operator for a valid module. `edit BASE [PATCH]` accepts one `NAME EXPR` per nonblank line from the patch file or stdin. Order is independent. Include each changed function once. Use `main` for either implicit stream. `--only NAME` selects a single signature or accepts one bare expression. Unknown, repeated or empty edits fail. Use plain input names inside expressions.

Use a trusted, pinned base file. The compiler checks the original and the complete revised module, including the interface. Untouched text and line endings survive. Diagnostics for new expressions refer to patch positions. By default stdout carries the revised module. `-o NEW` replaces a separate regular file atomically on success. Never redirect stdout over an input. An omitted function remains untouched, so the caller should check requested coverage and test behavior separately. Use full declarations for interface changes.

## Assembly targets

Unsigned constant expressions fold after validation. Each operation wraps at the declared width. For example, `:=x<<(1+1)` can now take the same SSE2 route as `:=x<<2`. Every branch must be valid even when a constant condition decides which one runs. A divisor must still be a literal.

- `--target portable` selects host GCC. It is the default except for files containing a stream entry on Linux x86-64, which default to `x86-64`. `x86-64` and `aarch64` select baseline Linux targets. `avx2` requires an AVX2 CPU to execute. The cross tool names are `aarch64-linux-gnu-gcc` and `x86_64-linux-gnu-gcc`.
- For `main`, `--backend auto` tries direct SSE2 independently of neighboring declarations on x86-64 and avx2. Dynamic shifts, non-power-of-two division or remainder and excessive register demand fall back to GCC. `--backend direct` reports unsupported operations. On Linux x86-64 a fully direct program uses GNU as and ld and needs neither libc nor a dynamic loader. A file with any GCC-lowered function links with the C driver. Forced `direct` requires every function to be eligible.
- For a widening stream entry, direct SSE2 supports the input byte, its square (`x*x`), its high bit (`x>>7`), the absolute distance to a fixed byte, a constant or one unsigned comparison between the byte and a literal in either order. On `--target avx2` the square uses AVX2 with `--unroll` groups of 16 bytes, default 4. Other expressions and named widening libraries use GCC. Forced direct emission rejects unsupported expressions.
- For a small byte distance expression such as `u64=x>37?x-37:37-x`, the compiler first validates and simplifies the entire expression. For up to 31 remaining nodes it checks all 256 possible input bytes before emitting SSE2 `psadbw`, including on the AVX2 target. Equivalent comparison masks, selects and `max(x,37)-min(x,37)` reach the same code. A different result at even one byte prevents this optimization. Larger expressions remain eligible for the GCC fallback.
- For library kernels `--backend auto` uses direct AVX2 for eligible u32 operations on the avx2 target. `direct` requires every declaration to fit, with at most five parameters before count. `--unroll` accepts 1, 2, 4 or 8 and defaults to 4. `gcc` forces C11 lowering with `-O3 -ffp-contract=off`. Keep floating-point contraction off when compiling emitted C.
- Native target flags apply to `asm`, `obj`, `build` and `run`. Assembly and C outputs contain kernels only. The driver is linked by build and run.


## Native and WebAssembly libraries

```sh
./rill header demos/berth/tides.rk -o tides.h
./rill obj demos/berth/tides.rk -o tides.o
./rill obj demos/berth/tides.rk --target wasm32 -o tides.wasm.o
./rill wasm demos/berth/tides.rk -o tides.wasm
node demos/berth/verify.js tides.wasm
```

`obj` emits a relocatable object, without a driver. Link it into the program that owns `main`. A stream entry exports `rill_main` just like any other kernel. Native objects support the same targets, backend and unrolling options as `asm`. Pure GCC jobs may compile the generated C straight to an object. For AVX2 select `--target avx2` only on a compatible CPU.

`obj --target wasm32` produces a freestanding Clang object for linking with a host compiled for the same target. `wasm` produces a standalone WebAssembly library without imports. It exports the kernel functions, memory and `__heap_base`. Both use a Clang build with wasm32 support. Linking requires wasm-ld. Native code generation options do not apply. Both commands require `-o`, protect the inputs, stage the output, support `--against` and work in batch jobs.

The [JavaScript test](../demos/berth/verify.js) demonstrates allocation and calls. Pass byte offsets for pointers and a BigInt for the u64 count. Use aligned, disjoint slices above `__heap_base`. Grow memory before creating views. Recreate views after growth. The host owns bounds, allocation and I/O.

### Fixed-size calls from C

Use `./rill header rules.rk --inline -o rules.h` in place of the ordinary header **and** object when the host frequently passes small constant counts. Include the file in each caller and compile as C11 with optimization and `-ffp-contract=off`, without fast math. The header contains internal definitions using the same typed operations as `rill c`. GCC or Clang can fold a one-lane loop into the caller, including for wasm32. The compiler decides whether to inline. Keep the ordinary header and object to export symbols or use a direct assembly backend. Do not mix the two headers for the same symbols. Keep host macros out of the `rillpriv_` and `rill_` namespaces.

## Faster repeat builds

Run `./rill prepare` once in a trusted, writable checkout for repeated launches. It writes checked-hash Python bytecode under `compiler/__pycache__`. Normal commands do not update the cache. After compiler changes rerun preparation to recover the speedup. Single builds can skip it. See [measurements](../bench/startup2/README.md).

## Batch compilation

Use `./rill batch` for multiple jobs in one local process. Send one JSON array of CLI arguments per line. Each job gets one JSON reply immediately. Sources and edit patches must be files. Only `check` can omit `-o`. Use `check --json` for the full ABI. Jobs run in order, even after errors. The process exits with status 1 if any job fails. There is no cache of previous results. As with individual builds use trusted input paths and tools.

```sh
./rill batch <<'JOBS'
["check","demos/kernels.rk","--json"]
["build","demos/rot13.rk","-o","rot13"]
["build","demos/posterize.rk","-o","posterize"]
JOBS
```

`prepare`, `run` and nested batches are rejected. The compiler shares only process setup and imports. Each file is read and checked again.

### Python build scripts

In 2.1, a Python script at the checkout root can import [rillbuild](../rillbuild.py) and share a compiler process across sequential requests. Run it from the project directory and keep the working directory fixed. The launcher is resolved beside the module. Each argument is a string or text path. Use the same file-based commands as batch mode.

```python
from rillbuild import batch

with batch() as job:
    for source, output in changes:
        reply = job("obj", source, "-o", output)
        if not reply["ok"]:
            print(source, reply["error"]["code"])
```

Each call waits for a reply. Only use the output after success. A rejected object input leaves the previous object in place. You can correct the file and call again in the same context. Closing the context accounts for earlier failed requests. Unexpected process status or broken communication raises an exception. Discard the context after interruption, check affected outputs and start a fresh batch. The compiler may have finished an interrupted job.

Keep source, output and tool paths trusted and distinct. Use one caller at a time. This optional helper does no file watching or change detection. It starts a compiler even for an empty context. See the [complete example](releases/2.1.0.md#try-it) and [measured scripts](../bench/batch21/README.md).

### Opt-in baseline clamp

On Linux x86-64, `--target x86-64 --backend direct` accepts a u32 map of `min(x,k)` or `max(x,k)` with one input, one output and one scalar, in either operand order. Use disjoint buffers as usual. SSE2 handles full groups of four lanes times the unroll factor. A scalar loop covers the remainder. For example, save `clip xk:=min(x,k)` alone in `clip.rk` and run `./rill asm clip.rk --target x86-64 --backend direct`. Other functions in the file must also support direct emission. Automatic selection keeps GCC for baseline library kernels. [Measurements](../bench/alpha5/README.md) show mixed results on large arrays.
