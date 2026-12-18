# Applications in RillASM 2.0

For a small native object task, start with [NATIVE.md](../skills/rillasm/NATIVE.md). For CLI choices, callbacks, imports or kernel calls, use [APP.md](../skills/rillasm/APP.md). Pick one before loading instructions.

Keep [kernels](LANGUAGE.md) for regular work over arrays. Use an application when the program needs state, control flow, records or a host interface.

Save this as `game.ra`.

```text
rec Ship{i32 hp;f64 x,y;}
Ship fleet[8];
move(i32 i,f64 x,y){fleet[i].x+=x;fleet[i].y+=y;}
alive(i32 i):i32=fleet[i].hp>0;
pub main():i32{fleet[0]=Ship{18,0,0};i32 n=0;for i:8{n+=alive(i);}return n!=1;}
```

```sh
./rill app game.ra --json
./rill app game.ra --emit asm -o game.s
./rill app game.ra --emit exe -o game
./game
```

The process exits with status zero when one ship is alive. Checking never runs the application. The executable runs without Python. Only compile and run trusted programs.

## Declarations

Read `.ra` files in command order as one translation unit. Declare types before use, globals before their readers. Functions get prototypes automatically. Kernel files can appear anywhere on the command line. Names are ASCII identifiers. Reserve C keywords, implementation names and the `ra_`, `rillpriv_` and `__` prefixes. Use `//` comments.

| Form | Meaning |
|---|---|
| `i8`, `u16`, `i32`, `u64` | Signed or unsigned integers of width 8, 16, 32 or 64 |
| `f32`, `f64`, `char`, `str` | Float, double, C char and pointer to constant char |
| `type I=i32;`, `enum{A,B=7}` | Alias and integer constants |
| `rec P{I x,y;}` | Record with the target C ABI layout |
| `P p={1,2},q; I grid[3][4];` | Variables or fields, grouped by type |
| `P* a,b;` | Two pointers to P |
| `keep I ticks;` | Persistent local. Globals and persistent locals default to zero |
| `add(I a,b):I=a+b;` | Private expression function. Parameter type carries to the next name |
| `pub set(P* p,I x){p->x=x;}` | Export a function. Omit result for void |
| `host sin(f64 x):f64;` | External symbol resolved at link time |
| `callback Pass(I a,b,c);` | Name a function pointer type |

## Statements and expressions

Use assignments, calls, `return`, `if(cond) ... else ...`, `while(cond)`, `switch(n){case 1:break;default:break;}` and `continue`. A conventional `for(i32 i=0;i<n;++i)` accepts one initializer, a condition and a step. `for i:n{...}` starts at zero. `for i=a:b{...}` evaluates a then b once as signed 32-bit bounds before binding the counter. It excludes b, increments by one and requires braces.

Use `P{.x=1,.y=2}` for a record value, `I[]{1,2}` for an array literal, `T(expr)` for a cast and `sizeof name` for a variable. Use decimal, binary or hex integers and decimal floats. A leading zero stays decimal. Use `u` for unsigned integers. C-style indexing, member access, pointer operators and calls bind tightly.

From low to high, assignment, conditional, logical OR, logical AND, comparisons, bitwise OR, XOR, AND, shifts, addition and multiplication. Write `mask&4!=0` to test bit 2. Parenthesize consecutive comparisons. Assignment and conditional associate right.

## Argument order since alpha 8

Inside a function, direct calls to named fixed-arity functions evaluate their arguments once from left to right. This includes fixed-arity `host` imports, parenthesized function names and generated `one_` and `rill_` kernel helpers. Nested calls follow the same rule. A skipped conditional or short-circuit branch runs no calls.

For example, compile these two units together with `./rill app source.ra use.ra`.

```text
// source.ra
i32 n;
next():i32=++n;
pair(i32 x,y):i32=10*x+y;
```

```text
// use.ra
pub ticket():i32=pair(next(),next());
pub rolled(u8 n):i32=u8(n+13)<7;
```

The first ticket is 12. Do not redeclare `next` or `pair` in the second file. Use `host` only for external definitions. Comparisons produce integer 0 or 1. Application arithmetic uses C promotions, so the cast in `rolled` narrows the sum before comparison. For `n=243` this gives 1. Without the cast, 256 would compare greater than 7. Kernels wrap at lane width.

### Callback selection since alpha 9

Inside a function, a call through a callback variable first captures its value once, then evaluates arguments once from left to right. The rule follows a declared variable through type aliases, grouping, indexing, record fields (`.` and `->`), pointer dereference, address-of and pointer increment or decrement. A nested call follows its own rule. A skipped branch still has no effects.

```text
callback Mix(i32 a,b):i32;
Mix active;
other(i32 a,b):i32=100+pair(a,b);
take():i32{active=other;return next();}
pub demo():i32{n=0;active=pair;return active(take(),take());}
```

With `source.ra` above, `demo()` returns 12. The two calls to `take` leave `active` pointing to `other` for the next call. Likewise `table[next()](next(),next())` selects an entry before consuming its arguments. The index must be in bounds. Conventional `table[i]` and the C spelling `i[table]` select the same element. Both preserve callback order and direct literal bounds checks on declared arrays. Prefer the conventional spelling in new code.

For computed callees such as `factory()->send`, casts, pointer arithmetic or a conditional choice, first store the callback in a typed variable. Explicitly dereferencing a function name such as `(*pair)(...)` and calling a variadic import still use host order. Split dependent effects in those arguments, arithmetic operands, assignments and aggregate initializers. For example, `i32 a=next(),b=next();` evaluates initializers in declaration order.

## Compilation contract

The frontend parses the source, then GCC or Clang checks lowered C11. `--emit c` exposes it for integration. Match `-std=c11 -ffp-contract=off -fwrapv -fno-builtin` in the final build. Checks use an unoptimized compile with warnings elevated, including missing returns. Optimized builds can surface additional diagnostics. JSON errors include a file and location when available. Compiler columns refer to lowered C and lines map to source statements.

Use C integer promotions and conversions in applications. Signed addition, subtraction and multiplication use the toolchain's wrapping mode. Keep shifts valid, divisors nonzero, signed quotients and float-to-integer conversions representable, pointers live and array indices in range. Follow C11 effective type and aliasing rules. A cast does not let you read or write an integer object through a float pointer. Use correctly aligned pointers and keep pointer arithmetic within the same array or one past its end. Never dereference a one-past pointer. There are no automatic runtime bounds or lifetime checks. Initialize automatic locals. Split side effects across statements when order matters. Outside the call-order rules, evaluation order can differ by target. Pointer widths also vary.

### Integer width examples

For `u8` and `u16` inputs the promoted operand type is `i32`. A return type converts the result after evaluation. Choose the calculation width before an operation that needs it.

| Goal | Expression | Boundary |
|---|---|---|
| Keep byte carry | `a+b` | 255 + 255 gives 510 |
| Wrap the same sum | `u8(a+b)` | 254 |
| Multiply two `u16` values exactly | `u64(a)*b` | 65,535 squared gives 4,294,836,225. Casting the product comes too late. |
| Compare `i32 x` to `u32 bound` mathematically | `i64(x)<i64(bound)` | −1 is below every unsigned bound |
| Square the span of signed `i32` values | `u64 d=u64(i64(hi)-lo);return d*d;` | Widen before subtracting and square unsigned |
| Shift a byte by 40 bits | `u64(x)<<40` | The left operand must be wide enough before the shift |

With `dot(x,y):u32=x*y` in a kernel file, call `one_dot(x,y)` for a single reduction lane or `rill_dot(&x,&y,1)` for the array ABI. Map kernels use the array ABI directly. Respect kernel length and aliasing rules. The application path inlines C11 kernel definitions. Standalone kernel commands retain their existing specialized assembly paths.

Select `portable` (default host), `x86-64`, `avx2` or `aarch64` with the appropriate GCC toolchain. `--target wasm32 --emit obj -o game.o` uses freestanding Clang. Use wasm-ld and supply imports, memory helpers and exports as needed. Native executable linking includes libm. Use object output for other host libraries. See [the working game port](../demos/last-berth/app/) and its [build script](../demos/last-berth/build).

### Check speed in alpha 4

GCC checks can stop after writing intermediate code to the null device. This avoids generating unused machine instructions. The compiler falls back to the full check when it recognizes unavailable LTO options. The WebAssembly check and optimized build paths are unchanged. Keep `-fno-builtin` for arbitrary host bindings. The Linux game specifically opts into standard C library behavior in its final host compilation because its math functions have that contract.

## Development loop

Query source before choosing what to read. Run these from the checkout.

```sh
./rill app symbols bench/application/trials/ship.ra
./rill app context damage main bench/application/trials/ship.ra
./rill app context fleet bench/application/trials/ship.ra --json
./rill app bench/application/trials/ship.ra --json
```

`symbols` lists declarations. `context` takes one or more exact names followed by all input files in build order. It returns the requested declarations and direct dependencies, following types and constants in signatures. Calls show signatures. Query the callee by name for its body. Plain text strips indentation and line comments from requested source. JSON includes file, line, signature, kind and source on targets, plus dependency records. Newlines normalize to LF. Grouped globals are presented individually. The index omits long strings (over 128 characters including quotes), large brace initializers (span over 512) and very large fragments (over 16,384 after elision). Omission markers are for reading only. Kernel entries show the callable ABI. These are parser queries. Run a check for target diagnostics and type errors. Batch accepts both queries and returns structured results by default.

Plain output shows shared enum source once. Dependencies follow the requested value, including any earlier constant that determines an implicit value. For long groups the index can display an individual value relative to its last explicit predecessor. JSON retains one entry per requested name. Queries can inspect incomplete projects with unresolved names.

### Build once

```sh
./rill app game.ra --emit obj -o game.o --save-asm game.s
./rill app game.ra --dev --emit exe -o preview
./rill app game.ra --emit obj -o game.o --save-asm game.s --also-wasm web.o --reuse both.receipt
./rill app game.ra --target wasm32 --emit obj -o web.o --reuse web.receipt
```

Use `--also-wasm web.o` with native `--emit obj -o game.o` to parse once and compile both targets concurrently. GCC handles the native target and Clang handles wasm32. Link each object with its own tools. Both builds use the same optimization mode. With `--reuse` the entire pair shares a receipt. A change to either toolchain, preprocessed program or output invalidates the pair. For lower peak resource use or independent invalidation, issue separate builds with distinct receipts. A single native build needs no Clang.

`--save-asm` assembles the exact native listing it saves. Use distinct regular output paths. Files are staged beside their destinations. Failure before publication leaves the old files intact. If a later rename fails, the driver attempts to restore prior outputs. A group of file renames has no crash or concurrent writer guarantee.

`--dev` selects O1 for object, assembly and executable builds. Use it for iteration. Measure runtime on the default O3 build. Run the same tests on both. Never ship a development object by mistake.

`--reuse` names a private, trusted receipt per object build. The driver still parses, checks source diagnostics and preprocesses the program. It hashes the lowered and preprocessed code, target, flags, version, working directory, environment and tool identities. It verifies the current object and any requested listing by SHA-256. A match skips code generation and preserves modification times. On a miss it rechecks the dependency key before publication. Keep the toolchain and headers stable during each invocation. A changed input which lowers identically can reuse results. Receipt files store hashes only.

Use a new receipt after changing a compiler installation, wrapper behavior or shared libraries in place. Tool identity uses file metadata for the driver and, with GCC, cc1 and as. Arbitrary external dependencies of compiler plugins and wrappers are outside the contract. Omit the option for a clean build. Keep the directory private, with one writer per output set. The driver does not cache links, host code, generated assets, tests or packages.

### Source diagnostics

- Direct literal dimensions must be positive. Direct literal indices into named arrays must fit known dimensions. `i32 a[6];` allows `a[5]` and the one-past address `&a[6]`. It rejects a read of `a[6]` before target selection. This includes grouped and multidimensional direct accesses. For `i32 a[]={1,2};` the inferred length is two. A byte string includes its terminating zero and counts UTF-8 bytes and ordinary byte escapes. Inference also covers fully braced rows and records. Computed dimensions, ambiguous brace elision, universal escapes and potentially wrapping unsigned negation can escape checking.
- Direct access through named records and their type aliases preserves known member dimensions. Given `rec Hull{i32 slots[2];}` and a `Hull* p`, `p->slots[2]` fails and `&p->slots[2]` is a valid one-past address. The compiler can check `slots` in `p[i].slots[1]` even when it cannot check `i`. Validate dynamic indices yourself. Pointer arithmetic, casts, calls returning records and untracked aliases can lose the bounds information.
- Context queries retain a name or signature when a whole declaration is omitted. C11 trigraphs inside strings report the source file, line and column before lowering. Escape a question mark with `\?` to represent it literally. Source filenames may contain UTF-8 characters.
- Declare names in the supplied files, including `host` imports. A missing name now reports the first use even if the C headers define a macro with that name. Avoid header macro names in declarations. Long diagnostic messages are clipped after 768 characters and the compiler suppresses long C source excerpts. For backend errors use the reported file and line. The column refers to generated C.
- Place globals before their readers. A later global produces a hint pointing to its declaration. Function calls can refer forward. A second global, function or host declaration of the same name is an error, even if an earlier compiler merged it.
- `sizeof name` requires a visible variable. `pub data():i32*=&a[0];` is accepted. Adjacent `*=` stays compound multiplication in expressions.
- For a WebAssembly object, explicitly list exports when linking. For example, with `pub sum(i32 a,b):i32=a+b;` use `wasm-ld --no-entry --export=sum web.o -o web.wasm`. Verify imports and exports in the host and replay identical actions on native and browser builds. Large zero-filled buffers can inflate intermediate objects. Report final download size and runtime memory separately.
