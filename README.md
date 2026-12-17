# RillASM

**Created by [Mick Soudant](https://github.com/micksoudant)** · [Download 1.0.1](https://github.com/micksoudant/rillasm/releases/tag/v1.0.1) · [Apache 2.0](LICENSE) · [Cite RillASM](CITATION.cff)

RillASM is a programming language for coding agents. It compiles compact programs to native code for Linux x86-64 and AArch64. General programs use GCC. Selected integer kernels can emit AVX2 assembly directly.

Write a short expression. Check its meaning. Compile it into a native function. Measure different ways of executing it on the target machine.

```python
def dot(a, b): return sum(a * b)
```

This defines a dot product of two equal-length arrays of unsigned 32-bit integers. Each product and the sum wrap modulo 2³². The result for length zero is zero. The same 12 source tokens specify every array length, including the scalar tail after a SIMD loop.

[Application syntax](skills/rillasm/references/apps.md) · [Language and ABI](skills/rillasm/references/language.md) · [Examples](examples/) · [Assembly](examples/kernels.s) · [Measurements](MEASUREMENTS.md) · [Codex skill](skills/rillasm/SKILL.md)

## Quick start

On Linux x86-64 with Python 3.10+, GCC, libc development files and GNU binutils, try the example project.

```sh
git clone https://github.com/micksoudant/rillasm.git
cd rillasm
./rill test examples/projects/rollup --json
printf 'a\nb\n' | ./rill run examples/lines.rill
```

Expect three passing tests and a line count of 2. To give an agent the compiler, copy the complete [skill directory](skills/rillasm/) including its license and notice. See the [installation guide](INSTALL.md) for the standalone archive.

## License and credit

Copyright © 2026 Mick Soudant. RillASM is available under the [Apache License 2.0](LICENSE). You can use, modify and distribute it, including commercially, under those terms. See the [notice](NOTICE), [authors](AUTHORS.md), [contribution guide](CONTRIBUTING.md) and [naming guidelines](TRADEMARK.md).

## Project

[Release verification](bench/stable/README.md) · [Install the standalone distribution](INSTALL.md) · [Create and verify an archive](bench/releases/README.md)

[Semantics, modules, records and diagnostics](skills/rillasm/references/contract.md) · [Project examples](examples/projects/) · [Target support and C caller](docs/PLATFORMS.md)

[Experimental agent syntax](agent/README.md) · [Agent effectiveness governs language design](docs/adr/0011-agent-first.md). Human readability carries zero weight. Test correctness, assembly quality and the agent cost of writing and repairing programs.

Read [AGENTS.md](AGENTS.md), [the ADR index](docs/adr/README.md), [the delivery plan](docs/adr/0008-delivery.md) and [the 1.0 roadmap](docs/adr/0010-road-to-1-0.md). Record every change in a numbered ADR. Enable the reviewed local hook with `git config --local core.hooksPath .githooks`. See the [original portfolio plan](docs/FUTURE.md).

## Stable interface

The [compatibility policy](docs/COMPATIBILITY.md) defines the stable 1.x contract and migration checks. See the [1.0 release notes](RELEASE.md). The [0.5 baseline](docs/adr/0028-baseline.md) retains ordinary source. Dense ASCII and Han remain experimental. See the [complete comparison](bench/surface/README.md). Try the [compact arithmetic study](bench/lanes/README.md) or run `./rill test examples/projects/rollup`. Unsigned kernels support shifts, comparisons and conditional selection. Grouped and inferred operand declarations remain research formats.

## Current evidence

The [progress ledger](docs/LEDGER.md) records source tokens, builds, runtime and regressions for all eleven apps, line counting, kernel comparisons, and three independent agent rebuilds. The [benchmark guide](bench/README.md) explains how to rerun them and interpret the Rust and Go comparisons. Run `python3 -B tools/check_evidence.py` to verify the saved results.

## Application demos

The [application folder](apps/) also includes wc, fixed-string line counting, field selection, P6 transpose, PBM Life, LZ4 frame decompression, [grayscale JPEG decoding](bench/jpeg/README.md), unsigned factorization and [weather aggregation](bench/stations/README.md). Each implements the [scoped workload](docs/adr/0009-campaign.md).

[Skylark frame and gameplay checks](bench/sky/README.md) · [Performance and correctness report](docs/APPS.md) · [Raw samples](bench/apps.json)

```sh
mkdir -p bin
./rill build apps/base64.rill --target dispatch -o bin/rill64
printf 'RillASM' | bin/rill64 | bin/rill64 -d
./rill build apps/skylark.rill -o bin/skylark
bin/skylark
```

The Base64 demo reads standard input or one file. It supports -d, -i and -w. Dispatch selects the VBMI path on compatible x86-64 CPUs and scalar code elsewhere. The game requires SDL3 development files. Hold Space, Up or the left mouse button to climb through rings. Release to descend. Three misses end the flight. P pauses and Esc exits.

![Skylark](docs/skylark.png)

## Run the compiler examples

Linux x86-64, Python 3.10+ and GCC with GNU assembler. Tested with Python 3.14 and GCC 16.2.1. No pip dependencies. Run these commands from the directory containing this file.

```sh
./rill run examples/demo.rill
printf 'one\ntwo\n' | ./rill run examples/lines.rill
./rill check examples/kernels.rill --json
./rill asm examples/kernels.rill -o kernels.s
./rill header examples/kernels.rill -o kernels.h
gcc -c kernels.s -o kernels.o
```

The demo prints 884 and 12 on separate lines. The second program counts two newline bytes. The last three commands produce native code with a C11 interface. Function names have a rill_ prefix, with one trailing element count shared by typed In and Out arrays. Each lowercase buf carries its own byte count.

For an AVX2 machine, try a direct compile and a measured compile.

```sh
./rill asm examples/kernels.rill --target avx2 --backend direct -o vector.s
./rill tune examples/kernels.rill --sizes 4096 --emit-best fast.s --brief
./rill build examples/demo.rill --target native -o demo
./demo
```

The tuner checks candidate outputs on 78 lengths and times five implementations per function. It writes one implementation per function based on the requested size. The resulting functions still accept any valid length. Use `--sizes 31,4096,262144` without `--emit-best` to investigate tradeoffs. Check close results in the real application. The tuner runs native code and its decisions depend on the machine, data, alignment and current load.

## What the compiler does

- A restricted Python syntax tree gives the agent familiar expressions, indentation and precedence. The compiler enforces its own types and semantics. There is no Python interpreter in the compiled program.
- General functions support typed scalar arithmetic, conditions, loops, recursion, local arrays, explicit casts, standard input and numeric output. The general backend emits C11 and uses GCC -O3 to produce assembly. Use `./rill c file.rill` to inspect the lowering.
- On AVX2 the direct backend handles u32 array maps and reductions with up to five source parameters and enough vector registers. It generates Intel-syntax GNU assembly directly, including independent accumulators, broadcast invariants, folded memory operands, four-wide and single-element tails. A repeated square evaluates its shared operand once. A constant factor can move outside a wrapping sum.
- The default is the host baseline on Linux x86-64 and AArch64. With `--target avx2` or compatible `--target native`, auto mode uses direct lowering when available. `--backend gcc` forces the reference path. `--backend direct` reports unsupported kernels. Ordinary functions always use GCC.
- The generated arithmetic kernels have no language runtime dependency. Executables use the system C startup and libc for I/O. Only run trusted programs. The command line provides no isolation.

## Teach a new agent

The [skill directory](skills/rillasm/) includes the whole compiler. Copy that directory as a unit into a skill search path on another machine. The top-level launcher simply locates the same scripts. Agents without skill discovery can read SKILL.md and call the compiler directly.

Try this request in a session with the skill loaded.

> Use $rillasm to write a u32 squared-distance kernel. Test empty inputs and overflow against an independent implementation. Tune for 4,096 elements on this machine. Save the selected assembly and its C header.

See the [CLI and schema 1 reference](docs/schema/1/README.md) for accepted flags, exit statuses and machine-readable contracts. `check --json` returns the inferred ABI on stdout or one structured diagnostic on stderr with code, location, message and hint. `--brief` trims timing samples. Keep assembly in files unless an instruction-level inspection is needed. The compiler and examples are local. Nothing is submitted to model providers.

## Reproduce the checks

```sh
python3 -B -m unittest discover -s tests -v
python3 bench/compare.py > new-results.json
```

The benchmark needs AVX2. The tests skip native AVX2 execution if unavailable. The optional tokenizer experiment uses Node.js and js-tiktoken 1.0.21. Run `node bench/tokens.cjs` for kernels and `node bench/app_tokens.cjs` for the two apps with that package available. See [measurements](MEASUREMENTS.md) for what the numbers cover.

## Scope

Linux x86-64 runs natively. Linux AArch64 passed the portable application and C ABI checks under emulation. macOS arm64 is cross-link only. See the [matrix](docs/PLATFORMS.md). The original microbenchmarks cover the 0.1 subset. See the [application report](docs/APPS.md) for 0.2 and [migration data](docs/LEDGER.md) for 0.3. Concurrency and wider platform support remain future work.
