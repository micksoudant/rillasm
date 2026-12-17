# Experimental RillASM kernel syntax

Use [the checkout skill](../skills/rill-k/SKILL.md) for both forms or the [79-token short card](../skills/rill-k/SHORT.md) for grouped u32 alone. Run `./rill-k check FILE.rk --json` at the repository root. This frontend targets **standalone numerical kernels**. Use ordinary 1.1 for general programs, calls, loops, records, I/O and modules.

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

The two examples have identical interfaces. **Moving to a named signature requires marking the scalar and output explicitly.** For example `f(x,k):u32=x+k` takes two arrays. A named map may fill an output from just a scalar, as in `paint($value,!dst):u32:=value`. A grouped declaration needs at least one array input. Every sum needs at least one input array. All arguments have the same element type. An output cannot be read, even in an unused branch.

## Grammar

One ASCII declaration per nonblank line. Spaces and tabs separate tokens. A space or tab is required between a grouped name and its input letters. Identifiers and adjacent markers such as `$bias`, `!dst`, `:=` and `<<` cannot be split. No comments, indexing, function calls, unary operators or statements in expressions.

```text
declaration = name WS letters result expr
            | name "(" arg {"," arg} ")" ":" width result expr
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
product     = atom {"*" atom}
atom        = name | number | "(" expr ")"
```

- A name begins with an ASCII letter or underscore, followed by letters, digits or underscores. Use distinct argument names and unique kernel names. The 1.1 reserved names and Python keywords still apply. Avoid `main` and the `priv_` prefix for kernels. Grouped letters are unique lowercase ASCII letters.
- Binary operators associate left. Bitwise operators bind **more tightly** than comparisons. Comparison chains are invalid. Ternaries associate right and require one unsigned comparison at the root of their condition. Write `x!=0?1:0`. For a combined flag use `((x<k)&(y==0))!=0?9:0`. Both branches are checked.
- Unsigned operations and sums wrap at the declared width. Shifts mask distances by width minus one. Comparisons produce 0 or 1. Counting 256 matches with a u8 sum yields zero. There is no implicit widening.
- Numbers are unsigned decimal digits (leading zeros allowed), `0x` hex or `0b` binary. Floating widths also accept a decimal point and decimal exponents such as `.25` and `1e-3`. Use literals in range. Floating expressions allow only `+ - *`. Products and sums round separately. Use `0-x` for subtraction from zero. See the [1.1 reference](../skills/rillasm/references/language.md) for lowering and caller requirements.
- The parser has finite nesting limits. The [operator checks](../bench/basics/README.md) cover every ordered binary pair and selected nested ternaries. The [typed checks](../bench/basics/typed/README.md) cover all six widths. Neither proves arbitrary compositions or all floating-point edge cases.

## Build and check an edit

```sh
./rill-k expand bench/compact/motion.rk
./rill-k header bench/compact/motion.rk -o motion.h
./rill-k asm bench/compact/motion.rk --target x86-64 -o motion.s
gcc -O2 -I. bench/compact/motion.c motion.s -o motion
./motion

printf 'mix ykx:=y*k+x\n' > original.rk
printf 'mix(!o,y,$k,x):u32:=y*k\n' | ./rill-k check - --against original.rk --json
```

The edit retains x. `--against` checks the full set of kernel names, output kind, parameter names, order and types against a saved compact library. Changing declaration order across lines is fine. Removing x or silently changing k from scalar to array fails. Test actual values separately.

`check`, `expand`, `header`, `c` and `asm` accept a file or stdin (`-`), `--against BASE.rk` and optional `-o FILE`. `--json` formats errors and check results. `expand` emits checked 1.1 source. Use the generated C prototypes, naturally aligned same-length inputs and a disjoint output. The trailing count is `uint64_t`.

Only `asm` and `c` accept a target. Use `--target avx2` with default auto to mix direct and GCC emission. Direct AVX2 requires u32, at most five arguments before count and enough registers. `--backend direct` requires every kernel to qualify. `--backend gcc` selects general lowering. Direct unroll choices are 1, 2, 4 and 8. For ARM try `--target aarch64` with the cross toolchain. See [platforms](../docs/PLATFORMS.md) and the [motion demo](../bench/compact/README.md).
