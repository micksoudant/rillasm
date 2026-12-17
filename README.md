# RillASM 2.0

**An experimental native language for coding agents.** Created by [Mick Soudant](https://github.com/micksoudant). Write the operation for one element and let the compiler generate the loop, vector instructions and tail handling.

[Agent skill](skills/rillasm/SKILL.md) · [Language](docs/LANGUAGE.md) · [Demos](demos/) · [Evidence](docs/LEDGER.md) · [Roadmap](docs/ROADMAP.md) · [Apache 2.0](LICENSE)

This entire program converts raw grayscale pixels into four shades.

```text
main(src,!dst):u8:=(src>>6)*85
```

That's **15 source tokens** including the newline on both tested tokenizers. The compiler supplies the byte stream driver. The expression selects the top two bits of each pixel and scales them to 0, 85, 170 or 255.

## Run it

On Linux, use Python 3.10+, a POSIX shell and GCC with libc development files. The compiler needs no pip packages. The native executable runs without Python. Only run trusted programs.

```sh
git clone https://github.com/micksoudant/rillasm.git
cd rillasm
./rill --version
./rill build demos/posterize.rk -o posterize
printf '\000\077\100\177\200\277\300\377' | ./posterize | od -An -tu1
printf 'Hello, RillASM!\n' | ./rill run demos/rot13.rk
```

Expect `RillASM 2.0.0-dev`, the eight values `0 0 85 85 170 170 255 255` and `Uryyb, EvyyNFZ!`. [Both demos](demos/README.md) process binary streams with bounded memory.

## Generate a native library

```text
dot xy=x*y
clip xk:=x>k?k:x
gain(src,!dst,$m,$b):u16:=src*m+b
```

`dot` sums products. `clip` caps each unsigned input at scalar `k`. `gain` multiplies and adds with 16-bit wrap. Name the output with `!` and broadcast scalars with `$`.

```sh
./rill check demos/kernels.rk --json
./rill header demos/kernels.rk -o kernels.h
./rill asm demos/kernels.rk -o kernels.s
printf 'dot xy=x*y\n' | ./rill asm - --target avx2 --backend direct
```

The compiler parses `.rk` directly into typed operations. On Linux x86-64, eligible u32 kernels can go straight to AVX2 assembly. Other supported kernels use C11 and GCC. Linux AArch64 kernels have run under QEMU. See [targets and calling rules](docs/LANGUAGE.md).

## What we have verified

| Check | Result |
|---|---:|
| 968 integer kernels across three routes | 993,168 calls passed |
| 13 typed kernels across four routes | 8,736 calls passed |
| Independent CLI and C interface checks | 10,356 calls passed |
| Byte filters | All 256 byte values, empty inputs and long streams passed |

Counts include repeated cases across configurations. [Reproduce the measurements](docs/LEDGER.md). The first 2.0 baseline measures correctness, source size and local timings. Comparative speed and total agent cost remain open.

## Development status

**2.0 is a development preview.** Today it supports native map and sum kernels and stateless byte filters. Calls between kernels, general control flow, mutable state, widening reductions and modules are open design questions. The syntax can change.

[ADR-0052](docs/adr/0052-clean-slate.md) starts a separate language on main. The [prototype archive](https://github.com/micksoudant/rillasm/tree/archive/prototype) preserves the old compiler, application portfolio, agent trials and benchmarks. Its `.rill` source and project files are outside 2.0. No migration or compatibility mode is included.

See [project rules](AGENTS.md), [contributing](CONTRIBUTING.md) and [decision records](docs/adr/README.md). Copyright © 2026 Mick Soudant. Distributed under [Apache 2.0](LICENSE) with [attribution](NOTICE).
