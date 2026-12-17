# RillASM core reference

This covers the kernel and scalar subset. See the [0.9 contract](contract.md) for modules, records, expressions and lifetimes, and the [application reference](apps.md) for strings, buffers, effects and intrinsic calls.

A UTF-8 program needs a function or a record, possibly imported. Python 3 indentation, comments, expression precedence and integer literal syntax apply. The parser accepts a restricted AST. Use explicit sibling imports, @export, @kernel and @record classes with scalar fields. Attributes address record fields. Comprehensions, arbitrary decorators, dynamic execution, default arguments and keyword arguments are unavailable. Use ASCII identifiers and avoid built-in names. Functions cannot start with priv_. Live local bindings cannot be redeclared in a nested scope. Function lookup is separate from local variables. Where the compiler permits a function with a built-in name, a call resolves to the declared function first. Functions may refer to later functions or recurse.

## Kernels

The shorthand applies only to a function with no return annotation and a single `return sum(expr)` or `store(dest, expr)`. Untyped arguments default to `In[u32]` except the store destination, which defaults to `Out[u32]`. Annotate scalar arguments. The return is u32 for sum and void for store. The following definitions are equivalent, so use only one.

```python
def dot(a, b): return sum(a * b)
```

```python
@kernel
def dot(a: In[u32], b: In[u32]) -> u32:
    return sum(a * b)
```

For other types, use the explicit @kernel form. All parameters must have the same element type T. At least one buffer is required. A store has exactly one output, named as its first operand. A sum has none. Scalar parameters and literals broadcast. Each input name reads its current lane. Kernels allow + - * and unsigned & | ^ << >>. Unsigned comparisons produce 0 or 1. Conditional lanes take a single comparison. Shift distances are masked by lane width minus one. An empty sum is zero. Empty stores touch nothing. Every arithmetic step is in T, including the sum. Float sums accumulate in index order. There is no implicit widening.

## Ordinary functions

```python
def locate(a: In[u8], x: u8) -> u64:
    for i in range(len(a)):
        if a[i] == x:
            return i
    return len(a)

def main() -> u32:
    data: Buf[u8] = zeros(16)
    data[7] = 9
    print(locate(data, 9))
    return 0
```

- Annotations on u64 parameters, inferred locals, void procedures and main are optional. Use `x: u64 = 0` followed by `x = x + 1`. Locals have block scope. Scalar parameters are local copies. Scalar functions return on all paths. Void functions may fall through or use bare return.
- Numeric types are unsigned u8, u16, u32, u64, signed i32, i64 and binary f32, f64. Use void only as a result. Types must match. Integer arithmetic wraps modulo 2^width. Integer // and % trap on zero. Shift distances are masked modulo the left operand width. Both operands use the same type. Float division uses /. GCC compiles without fast math or fused contraction. Unary minus and integer ~ work in ordinary functions.
- Literals take the surrounding type and must fit. Use u64(x) etc. for explicit integer width changes, integer to float, and float width changes. There is no float-to-integer cast. For an expression without an expected type, a typed operand supplies the type. Unconstrained integers default to u64. Unconstrained decimal literals default to f64. Use explicit widths to control rounding.
- Use if/elif/else, while and for i in range(n). The exclusive u64 bound is evaluated once. Loop indices are read-only u64. Conditions accept integer truth, single comparisons (== != < <= > >=), not and short-circuit and/or. See apps.md for additional loop forms, break, continue and compound assignment. Loop else is unavailable.
- `In[T]` parameters are read-only. `Out[T]` parameters are write-only and require a void function. `Buf[T]` locals use zeros(N) with a positive literal and at most 64 KiB of buffers per function. Use len(a) and u64 indices. A single u8, u16 or u32 name also works as an index. Out-of-bounds accesses trap. Stack depth and termination are the caller's responsibility.
- Pass In and Out arrays by name. These typed arrays in one call must have the same statically known extent or share the incoming count. Lowercase buf arguments can instead be independently sized slice expressions. A local buffer can fill either role. No output may alias any other argument. Read-only arguments may coincide.
- Void calls and print(expr) are statements allowed in void functions and main. Print writes a decimal number and newline. Only main can use `ch: u32 = read_byte()` as a declaration. EOF or input error gives 4294967295. Executables require `def main() -> u32:`. The process returns the low eight bits. Main cannot be called from RillASM. Programs use libc for startup and I/O.

## Native interface

Run `rill header module.rill` for exact C11 prototypes. Each public function has a rill_ prefix, target C calling convention (System V AMD64 or AAPCS64) and source argument order. For In or Out arguments, append one uint64_t count in elements. A lowercase buf instead passes a pointer and its own byte length by value in rl_buf. Supply valid naturally aligned storage for count elements per buffer, and honor the disjoint output contract, including in non-kernel functions. No SIMD alignment needed. Invalid foreign pointers or aliasing can produce undefined behavior. Standalone arithmetic kernels require no RillASM runtime. Compiler helpers can still be needed.

Supply a live non-null byte pointer for rl_buf even for zero length. Pass text as non-null NUL-terminated strings. A returned text pointer is borrowed and can alias a supplied argument. Keep its source alive throughout use. Never free a borrowed return. C callers should avoid process argument and option access because the application launcher initializes that state. Span, vector and imported-module signatures are internal. Use a library without main when linking a separate C entry point.

`rill c` emits the reference C lowering. `rill asm` emits GNU assembly, Intel syntax on x86 except portable. Defaults follow the host (x86-64, aarch64, otherwise portable). `--target avx2` requires AVX2 at execution. `--target native` is specific to the compilation host. Auto uses the direct AVX2 route where supported, GCC elsewhere. Direct supports at most five u32 parameters plus count and has a finite register budget. Use --unroll 1, 2, 4 or 8. Tune compares the GCC AVX2 route with those four variants for standalone u32 kernel modules. It uses synthetic data. With one --sizes length, --emit-best file.s selects a route for each kernel by median time, then emits one combined assembly file. --brief omits timing samples. Validation checks different lengths from the performance samples. No command sandboxes untrusted programs.

## Unsigned lane expressions

```rill
def scramble(o,a):store(o,(a^a>>16)*7)
def hits(a,k:u32):return sum(a>k)
def clamp(o,a,k:u32):store(o,a if a>k else k)
def high(a,b)->u64:return mulhi(a,b)
```

All operands inside a kernel use its lane type, including constants in comparisons. A u32 kernel compares (1<<32) to 1 as equal. An ordinary unconstrained literal comparison uses u64 and yields false. Give width-sensitive operands explicit types when porting a scalar loop. Kernel output must be disjoint from all other inputs. A scalar loop using overlapping buffers cannot be replaced by a kernel without changing its contract. The scalar primitive mulhi(a,b) returns the upper 64 bits of the unsigned 128-bit product of two u64 inputs. Older functions with the same name keep their existing call behavior.
