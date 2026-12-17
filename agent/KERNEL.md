# Compact kernels · experimental

From the repository root, run `./rill-k check FILE.rk --json`. One definition per line. Order matters. For a map use `:=` and omit the output. For a wrapping sum use `=`. Inputs are distinct lowercase array letters except scalar `k`. Reserve `o` for the map output. Use `condition?true:false` with a **single unsigned comparison** as the condition.

```text
dot xy=x*y
split xyk:=y>=k?y-x:x<<y
level yxk:=x<k?(y==0?9:k-x):y+2
```

## Generate a library

```sh
./rill-k expand bench/compact/motion.rk
./rill-k header bench/compact/motion.rk -o motion.h
./rill-k asm bench/compact/motion.rk --target x86-64 -o motion.s
gcc -O2 -I. bench/compact/motion.c motion.s -o motion
./motion
```

The [motion demo](../bench/compact/README.md) includes expected results, an image output and measurements. Choose `--target avx2 --backend direct` for direct AVX2 emission on compatible x86-64 machines. Try `--target aarch64` with the cross toolchain. The default backend is auto. Direct AVX2 has a limit of five explicit arguments including the output and may reject complex expressions. Select `--backend gcc` for the general backend. Use `--unroll 1|2|4|8` for direct emission. See [platforms](../docs/PLATFORMS.md).

## Keep an edit compatible

```sh
printf 'mix ykx:=y*k+x\n' > original.rk
printf 'mix ykx:=y*k\n' | ./rill-k check - --against original.rk --json
```

Even when x becomes unused, keep it in the declaration. `--against` checks the entire set of kernel names, output kind, parameter names, order and types against a saved compact library. `mix yk:=y*k` and `mix xky:=y*k` both fail. Changing declaration order across lines is fine. Signatures alone cannot verify the intended computation. Use an independent caller to check values.

## Rules and limits

- ASCII. Each nonblank line contains a RillASM function name, whitespace, the ordered input letters, the result marker and a lane expression. At least one array is required. No comments, assignments inside expressions, calls, indexing, user-defined types or entry point.
- Unsigned 32-bit lanes. Decimal literals 0 through 4294967295. Arithmetic and reductions wrap. Shift counts are masked by 31. Comparisons produce 0 or 1. Parentheses group expressions.
- Precedence from strongest to weakest is `*`, `+ -`, `<< >>`, `&`, `^`, `|`, `== != < <= > >=`, then `?:`. Bitwise operators bind **more tightly** than comparisons. Binary operators associate left. Comparisons cannot chain. Ternaries associate right. Prefer parentheses when nesting.
- `x?1:0` is invalid. Use `x!=0?1:0`. For combined flags use `((x<k)&(y==0))!=0?9:0` or nested comparisons. Validation covers both branches. The condition diagnostic points to the question mark in the original file.
- A map writes to `o`, the first pointer in the generated C signature. Input array pointers are read-only. Follow the generated `restrict` contract, use a separate output buffer and supply the shared lane count last as `uint64_t`. A reduction returns `uint32_t`. See the [stable kernel contract](../skills/rillasm/references/language.md).
- `check`, `expand`, `header`, `c` and `asm` all accept a file or stdin (`-`), `--against BASE.rk` and optional `-o FILE`. `--json` formats errors and check results. `expand` emits ordinary checked 1.1 source. Only `asm` and `c` accept a target. Use `./rill` for general programs and 1.1 syntax. This experiment is available from the source checkout only.
