# RillASM

**A native programming language for coding agents.** Created by [Mick Soudant](https://github.com/micksoudant).

[Download 1.1.0](https://github.com/micksoudant/rillasm/releases/tag/v1.1.0) · [Quick start](#quick-start) · [Agent skill](skills/rillasm/SKILL.md) · [Language reference](skills/rillasm/references/language.md) · [Apache 2.0](LICENSE)

This is a complete dot product in **12 source tokens**.

```python
def dot(a, b): return sum(a * b)
```

On x86-64, the direct AVX2 backend turns that line into a [vector loop](examples/kernels.s#L17-L32) that processes 32 pairs of integers per iteration. The compiler handles leftover elements and emits a [C header](examples/kernels.h) so you can call the function from an existing application.

## New in 1.1 · A smaller starting point for agents

Start with [148 tokens](skills/rillasm/SHORT.md). Ask for just the operations you need with `./rill ref loops,bytes`. A call with the wrong number of arguments now has a short diagnostic showing the exact positional signature. Use `./rill check FILE -q` to see it.

**With the short profile, all 12 first drafts from each model passed.** Each group of three fresh agents tackled the same four CLI tasks. The table counts visible tokens per correct solution, including instructions, references, failed attempts and feedback. Lower is better.

| Model | RillASM 1.0.1 | 1.1 short profile | Reduction vs 1.0.1 | Rust | Go |
|:--|--:|--:|--:|--:|--:|
| GPT-6.3 Astra | 811.42 | 180.75 | 77.7% | 174.58 | **144.50** |
| GPT-6.2 Sol | 917.25 | 187.33 | 79.6% | 185.00 | **167.92** |

All six 1.0.1 agents opened a long reference. That choice explains much of the difference. With the short profile, agents wrote less source than either peer, but both peers still used fewer total tokens. We missed our target of a 30% lead. These small trials use `o200k_base` and exclude private reasoning, orchestration and billing data.

[Trial and timings](bench/transfer/README.md) · [Repair results](bench/blueprints/README.md#follow-up-results) · [1.2 research roadmap](docs/ROADMAP-1.2.md) · [120-context syntax study](bench/syntax/RESULTS.md) · [Language ideas](docs/LANGUAGE-RESEARCH.md) · [Release notes](RELEASE.md)

## Experimental · Compact kernels

Try the [motion detector](bench/compact/README.md) from a source checkout. Its three kernels take **32 source tokens instead of 52** with o200k_base. Both forms emitted identical assembly on each tested route. After [startup tuning](docs/LEDGER.md#compact-cli-startup-with-named-signatures), the experimental CLI took 1.1–2.6% longer to emit assembly to stdout in this demo.

```text
delta yx:=y>x?y-x:x-y
overlay ykx:=x>k?255:y>>1
changed xk=x>k
```

The [79-token card](skills/rill-k/SHORT.md) covers grouped u32. For named arguments and six widths, use the [128-token checkout skill](skills/rill-k/SKILL.md). The [typed fixtures](bench/basics/typed/README.md) include multiple scalars and an output in the second position. The 13 kernels used 247 versus 449 o200k source tokens.

```text
gain(src,!dst,$scale,$bias):u16:=src*scale+bias
energy(left,right):f32=left*right
```

Run `./rill-k expand bench/compact/motion.rk` to see the equivalent 1.1 source. The [kernel guide](agent/KERNEL.md) explains how to emit assembly and check edits against an existing interface. The released `./rill` command is unchanged.

## RillASM vs Rust and Go

In the 1.0 study we gave coding agents ten tasks, from streaming input to repairing a grayscale renderer. **RillASM had the shortest median build time on all ten tasks.** Builds took 13% less time than Rust and 23% less than Go overall. At runtime, RillASM and Rust were effectively tied, winning five tasks each. Go took **1.77× as long** to run.

![Ten-task comparison. Build times in milliseconds were 93.4 for RillASM, 107.1 for Rust and 121.3 for Go. All values are available in the tables below.](docs/benchmarks.svg)

**Where the tokens went.** Agents wrote **21% fewer source tokens than Rust** and **13% fewer than Go** across 30 solutions per language. Go used the fewest visible tokens per correct solution once we included the instructions, starter code and feedback. These counts exclude private reasoning, orchestration and cache usage.

**Where speed depended on the job.** Transforming a 2 MiB byte buffer took **3.17 ms** in RillASM, 3.60 ms in Rust and 9.18 ms in Go. Rust won the checksum task at **3.82 ms** against 4.25 ms for RillASM and 6.43 ms for Go.

<details>
<summary><strong>See all ten tasks, the numbers behind the chart and how we measured</strong></summary>

The chart compares values within each row. Shorter bars mean lower values. Bold entries in the task tables mark the lowest measured median. Small differences can fall within run-to-run variation.

<!-- benchmark-tables -->

| Lower is better | RillASM | Rust | Go |
|:--|--:|--:|--:|
| Build time (ms · fresh directory) | 93.4 | 107.1 | 121.3 |
| Run time (ms · 2 MiB input) | 3.87 | 3.88 | 6.87 |
| Peak memory (KiB · median peak RSS) | 3,720 | 4,328 | 6,592 |
| Source tokens (total · 30 solutions) | 1,589 | 2,012 | 1,819 |
| Visible tokens (per correct solution) | 219.6 | 212.4 | 199.4 |

**Run time in milliseconds**

| Task | RillASM | Rust | Go |
|:--|--:|--:|--:|
| Wrapping checksum | 4.255 | **3.816** | 6.429 |
| Rotate 16-bit words | 3.000 | **2.857** | 4.986 |
| Count digit runs | **2.897** | 3.034 | 6.942 |
| Encode byte deltas | 3.239 | **3.036** | 4.428 |
| Validate frames | 2.928 | **2.914** | 5.322 |
| Transform a byte buffer | **3.167** | 3.602 | 9.178 |
| Mirror and invert pixels | 3.812 | **3.513** | 5.857 |
| Update a running sum | **3.733** | 3.778 | 8.606 |
| Aggregate records | **3.315** | 3.671 | 5.753 |
| Update two record layouts | **14.540** | 15.113 | 16.897 |

**Build time in milliseconds**

| Task | RillASM | Rust | Go |
|:--|--:|--:|--:|
| Wrapping checksum | **89.272** | 95.409 | 127.566 |
| Rotate 16-bit words | **93.998** | 101.414 | 126.213 |
| Count digit runs | **82.904** | 97.269 | 126.069 |
| Encode byte deltas | **82.159** | 116.921 | 113.707 |
| Validate frames | **95.071** | 99.848 | 126.155 |
| Transform a byte buffer | **96.653** | 97.283 | 116.194 |
| Mirror and invert pixels | **100.472** | 108.025 | 116.233 |
| Update a running sum | **93.393** | 95.181 | 115.741 |
| Aggregate records | **98.002** | 124.005 | 128.121 |
| Update two record layouts | **104.206** | 146.368 | 117.992 |

<!-- /benchmark-tables -->

**Performance.** We reran the saved programs with RillASM 1.0.0, GCC 16.2.1, Rust 1.100.1 `-O` and Go 1.27.5 on one logical CPU of an AMD Ryzen 9 7940HS running Linux x86-64. The 1.0.1 release changes packaging and version labels. For each task we took the median of three authors’ medians, with three timed builds and seven timed runs per author after warm-up. The chart uses geometric means of the ten task times and the median of ten task peak memory figures. Each author had one separate memory run per task.

Builds include source staging and linking in fresh directories with warm dependencies. Go could reuse cached packages. Runs include startup, supplied callers and file I/O on one 2 MiB fixture per task. Implementations can differ. These results cover one machine and this workload.

**Agent study.** Three fresh contexts per language each solved the same ten tasks. All 30 submissions per language passed on the first attempt. Two tasks required complete programs. The other eight supplied callers. Counts use `o200k_base` from the original authoring study, with ordinary RillASM syntax. Visible tokens are a proxy for agent cost.

[Task definitions](bench/ten/cases.py) · [Trial design](bench/ten/README.md) · [Token counts](bench/ten/metrics.json) · [Timing samples and spread](bench/stable/ten.json) · [Reproduce the results](bench/stable/README.md)

</details>

## Quick start

On Linux x86-64, install Python 3.10+, GCC, libc development files and GNU binutils. No pip dependencies are required.

```sh
git clone https://github.com/micksoudant/rillasm.git
cd rillasm
./rill run examples/demo.rill
```

The [demo](examples/demo.rill) prints `884` and `12`. It combines two arrays with `mix`, calls `dot` on the result, then computes the greatest common divisor of 84 and 36.

```python
def mix(out, a, b, gain: u32): store(out, a * gain + b)

def gcd(a: u64, b: u64) -> u64:
    while b != 0:
        t: u64 = a % b
        a = b
        b = t
    return a
```

`store` writes one result per element. The compiler infers unsigned 32-bit arrays for this kernel. The scalar function uses explicit 64-bit integers and a familiar loop. Both compile to native code. Python is only needed at build time.

### From a kernel to a command-line tool

This is the entire [line counter](examples/lines.rill). It reads standard input in chunks of up to 64 KiB and counts newline bytes. It can process a file larger than memory.

```python
def main():
    n=0
    for b in chunks(65536): n+=count(b,10)
    print(n)
    return 0
```

```sh
printf 'a\nb\n' | ./rill run examples/lines.rill
./rill test examples/projects/rollup --json
```

The first command prints `2`. The second runs three tests against a [multi-file version](examples/projects/rollup/) that separates input from counting. Agents can inspect an imported function with `./rill symbols examples/projects/rollup --name add` before editing the caller.

### Inspect the assembly

The dot product uses equal-length unsigned 32-bit arrays. Multiplication and addition wrap modulo 2³². Empty inputs return zero. The [token comparison](bench/tokens.cjs) counts the function alone using `o200k_base`, without a prompt or skill.

```sh
./rill check examples/kernels.rill --json
./rill asm examples/kernels.rill --target avx2 --backend direct -o vector.s
./rill header examples/kernels.rill -o kernels.h
```

Here is the first group of eight products from the generated AVX2 loop. Four independent accumulators let the CPU work on several groups at once.

```asm
vmovdqu ymm4, [rdi + rax*4]
vpmulld ymm4, ymm4, YMMWORD PTR [rsi + rax*4]
vpaddd ymm0, ymm0, ymm4
```

For general programs RillASM emits C11 and uses GCC to generate assembly. Linux x86-64 runs natively. Linux AArch64 passed execution tests under QEMU. macOS arm64 has only been cross-linked. See the [target matrix](docs/PLATFORMS.md) and [installation guide](INSTALL.md).

## Teach a new agent

Copy [skills/rillasm](skills/rillasm/) into your agent’s skill directory. It includes the compiler, [language reference](skills/rillasm/references/language.md) and [application library](skills/rillasm/references/apps.md). Agents without skill discovery can read [SKILL.md](skills/rillasm/SKILL.md) and call the compiler directly.

Try this request in a session with the skill loaded.

> Use $rillasm to write a u32 squared-distance kernel. Test empty inputs and overflow against an independent implementation. Tune for 4,096 elements on this machine. Save the selected assembly and its C header.

See the [CLI and schema 1 reference](docs/schema/1/README.md) for accepted flags, exit statuses and machine-readable contracts. `check --json` returns the inferred ABI on stdout or one structured diagnostic on stderr with code, location, message and hint. `--brief` trims timing samples. Keep assembly in files unless an instruction-level inspection is needed. The compiler and examples are local. Nothing is submitted to model providers.

## Application demos

[Skylark](apps/skylark.rill) is a flight game written in RillASM. Its software renderer draws the terrain, aircraft and instruments into a pixel buffer. SDL3 puts the frame on screen and handles input.

![Skylark flying through rings above the hills](docs/skylark.png)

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

## Tune a kernel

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

## Stable interface

The [compatibility policy](docs/COMPATIBILITY.md) defines the stable 1.x contract and migration checks. See the [1.1 release notes](RELEASE.md). The [0.5 baseline](docs/adr/0028-baseline.md) retains ordinary source. Dense ASCII and Han remain experimental. See the [complete comparison](bench/surface/README.md). Try the [compact arithmetic study](bench/lanes/README.md) or run `./rill test examples/projects/rollup`. Unsigned kernels support shifts, comparisons and conditional selection. Grouped and inferred operand declarations remain research formats.

## Reproduce the checks

The [progress ledger](docs/LEDGER.md) records source tokens, builds, runtime and regressions for all eleven apps, line counting, kernel comparisons, and three independent agent rebuilds. The [1.0 guide](bench/stable/README.md) covers the ten-task comparison. The [earlier portfolio](bench/README.md) compares complete apps with system tools and other languages. Run `python3 -B tools/check_evidence.py` to verify the saved results.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B tools/check_evidence.py
python3 -B tools/readme_bench.py
python3 bench/compare.py > new-results.json
```

The last command needs AVX2. After changing the evidence, regenerate the chart and tables with `python3 -B tools/readme_bench.py --write`. The tests skip native AVX2 execution if unavailable. The optional tokenizer experiment uses Node.js and js-tiktoken 1.0.21. Run `node bench/tokens.cjs` for kernels and `node bench/app_tokens.cjs` for the two apps with that package available. See [measurements](MEASUREMENTS.md) for what the numbers cover.

## License and credit

Copyright © 2026 Mick Soudant. RillASM is available under the [Apache License 2.0](LICENSE). You can use, modify and distribute it, including commercially, under those terms. See the [notice](NOTICE), [authors](AUTHORS.md), [citation](CITATION.cff), [contribution guide](CONTRIBUTING.md) and [naming guidelines](TRADEMARK.md).

## Project and contributions

[Release verification](bench/stable/README.md) · [Install the standalone distribution](INSTALL.md) · [Create and verify an archive](bench/releases/README.md)

[Semantics, modules, records and diagnostics](skills/rillasm/references/contract.md) · [Project examples](examples/projects/) · [Target support and C caller](docs/PLATFORMS.md)

[Experimental agent syntax](agent/README.md) · [Agent-first design](docs/adr/0042-agent-priority.md). We measure how reliably agents write and repair fast programs, counting every visible attempt. Human-friendly formatting is optional.

Read [AGENTS.md](AGENTS.md), [the ADR index](docs/adr/README.md), [the delivery plan](docs/adr/0008-delivery.md) and [the 1.0 roadmap](docs/adr/0010-road-to-1-0.md). Record every change in a numbered ADR. Enable the reviewed local hook with `git config --local core.hooksPath .githooks`. See the [original portfolio plan](docs/FUTURE.md).
