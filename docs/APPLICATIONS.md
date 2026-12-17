# Applications in RillASM 2.0

Use [the application skill](../skills/rillasm/APP.md) for a short example. Keep [kernels](LANGUAGE.md) for regular work over arrays. Use an application when the program needs state, control flow, records or a host interface.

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

## Compilation contract

The frontend parses the source, then GCC or Clang checks lowered C11. `--emit c` exposes it for integration. Match `-std=c11 -ffp-contract=off -fwrapv -fno-builtin` in the final build. Checks use an unoptimized compile with warnings elevated, including missing returns. Optimized builds can surface additional diagnostics. JSON errors include a file and location when available. Compiler columns refer to lowered C and lines map to source statements.

Use C integer promotions and conversions in applications. Signed addition, subtraction and multiplication use the toolchain's wrapping mode. Keep shifts valid, divisors nonzero, signed quotients and float-to-integer conversions representable, pointers live and array indices in range. There are no automatic bounds or lifetime checks. Initialize automatic locals. Split side effects across statements when order matters. C argument evaluation order and pointer widths can differ by target.

With `dot(x,y):u32=x*y` in a kernel file, call `one_dot(x,y)` for a single reduction lane or `rill_dot(&x,&y,1)` for the array ABI. Map kernels use the array ABI directly. Respect kernel length and aliasing rules. The application path inlines C11 kernel definitions. Standalone kernel commands retain their existing specialized assembly paths.

Select `portable` (default host), `x86-64`, `avx2` or `aarch64` with the appropriate GCC toolchain. `--target wasm32 --emit obj -o game.o` uses freestanding Clang. Use wasm-ld and supply imports, memory helpers and exports as needed. Native executable linking includes libm. Use object output for other host libraries. See [the working game port](../demos/last-berth/app/) and its [build script](../demos/last-berth/build).

### Check speed in alpha 4

GCC checks can stop after writing intermediate code to the null device. This avoids generating unused machine instructions. The compiler falls back to the full check when it recognizes unavailable LTO options. The WebAssembly check and optimized build paths are unchanged. Keep `-fno-builtin` for arbitrary host bindings. The Linux game specifically opts into standard C library behavior in its final host compilation because its math functions have that contract.
