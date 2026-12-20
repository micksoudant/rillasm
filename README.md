# RillASM 2.1

**A native language for coding agents, created by [Mick Soudant](https://github.com/micksoudant).** Describe one element. RillASM supplies the loop, selects vector instructions where possible and handles the tail.

[**Get 2.1.0**](https://github.com/micksoudant/rillasm/releases/tag/v2.1.0) · [2.x stability promise](docs/STABILITY.md) · [Quick start](#run-it)

The documented kernel and application languages now have a stable core on Linux x86-64. The compiler emits assembly directly for selected kernels and uses a C11 toolchain for applications and other kernels.

[Agent skill](skills/rillasm/SKILL.md) · [Language](docs/LANGUAGE.md) · [Demos](demos/) · [Evidence](docs/LEDGER.md) · [Roadmap](docs/ROADMAP.md) · [Apache 2.0](LICENSE)

See the [2.1 release notes](docs/releases/2.1.0.md) for the optional ABI guide and [Python batch client](docs/LANGUAGE.md#python-build-scripts).

## Run it

How many of the bytes 0, 127, 128 and 255 are greater than 127? Here is the whole program.

```text
u64=x>127
```

On Linux x86-64, use Git, Python 3.10+, a POSIX shell, GNU binutils and GCC with libc development headers. The compiler needs no pip packages. Native programs run without Python. Only run trusted code.

```sh
git clone --branch v2.1.0 --depth 1 https://github.com/micksoudant/rillasm.git
cd rillasm
./rill --version
printf '\000\177\200\377' | ./rill run demos/count.rk
```

Expect `RillASM 2.1.0` and **2**. The shell sends raw bytes. Only 128 and 255 match. The compiler supplies the input loop and adds one for each match.

**Try one edit.** Give your agent the [stream guide](skills/rillasm/STREAM.md) and `demos/count.rk`. Ask it to write a new `inclusive.rk` that counts bytes **at least** 127. Keep the original unchanged. Review the program before running it.

```sh
printf '\000\177\200\377' | ./rill run inclusive.rk
printf '\176' | ./rill run inclusive.rk
printf '\177' | ./rill run inclusive.rk
./rill run inclusive.rk </dev/null
```

Expect **3, 0, 1, 0**. The single-byte probes check 126 and 127. The [other stream demos](demos/README.md) include grayscale filtering and summing squares.

Run the [included checker](tools/check_counter.py) with `python3 -B tools/check_counter.py inclusive.rk` for all byte values and a block boundary. [Report a reproducible problem](CONTRIBUTING.md) with the version, command, expected result and actual output. Omit private prompts and logs.

On main, the [optional local installer and platform matrix](bench/install23/README.md) cover a movable Linux x86-64 copy. The v2.1.0 tag runs directly from source as shown above.

Run `python3 -B tests/test_stable.py -v` for the public contract checks. For an agent, choose the smallest guide that fits the task.

| Task | Start with |
|---|---|
| Transform or sum a byte stream | [Stream](skills/rillasm/STREAM.md) |
| Write unsigned array kernels for a given C signature | [ABI](skills/rillasm/ABI.md) alone |
| Write array kernels | [Kernel](skills/rillasm/SKILL.md) |
| Export small native functions | [Native](skills/rillasm/NATIVE.md) |
| Build a stateful application | [Application](skills/rillasm/APP.md) |

## Does shorter code save an agent tokens?

In a [four-session pilot](bench/author-cost/README.md), two models solved the same native task in RillASM and Rust. All four drafts passed. RillASM used 131 source tokens versus Rust’s 217. Counting visible prompts and replies, including a RillASM guide, reversed the result to 830 versus 597 on o200k_base. Rust built both objects faster. Runtime varied by author.

In a [two-file study](bench/matched21/README.md), agents could request instructions and source. The optional ABI guide cost 269 visible o200k_base tokens per correct stage versus 385.7 for the general kernel guide and 432.5 for Rust. Rust cost least on first use and built faster. The [reserved task](bench/matched21/signal/README.md) also favored the ABI guide for author cost. In both tests one Sol session with the general guide repeated the export prefix. These are small samples with full-file submissions.

## What does one line buy you?

```text
u64=x>37?x-37:37-x
```

This complete program reads bytes and prints the sum of their distances from 37. The compiler recognizes the arithmetic and uses SSE2. Rust can also use that instruction through explicit intrinsics.

| Linux x86-64 · 64 MiB + 37 bytes | Source tokens | Build | Run |
|---|---:|---:|---:|
| RillASM | **13** | **35.74 ms** | **14.14 ms** |
| Rust iterator | 142 | 131.39 ms | 36.98 ms |
| Rust with explicit SSE2 | 292 | 144.93 ms | 15.27 ms |

[Two runs, sources, raw data and limitations](bench/rust-alpha11/results.md) · [Rust and Go comparisons](#how-it-compares-with-rust-and-go)

These medians use alpha 11 and rustc 1.100.1 on one Ryzen 9 7940HS. The source counts use o200k_base and include explicit Rust I/O. RillASM supplies the stream driver. Total agent effort across languages remains unmeasured. Rust built all five native object files faster and won the range calculation. The ROT13 winner changed between runs.

## What stays stable

2.x preserves documented syntax, defined behavior, basic commands and native interfaces on Linux x86-64. [Read the contract](docs/STABILITY.md) for memory, arithmetic and toolchain requirements. [The release audit](bench/stable/README.md) includes fresh agent submissions and the fix for an indexed callback that could evaluate arguments in the wrong order.

## Count an entire stream in six source tokens

```text
u64=x>127
```

This [program](demos/count.rk) counts input bytes above 127, then prints one decimal total. The compiler widens each byte to 64 bits before arithmetic. The sum carries across read boundaries.

```sh
printf '\000\177\200\377' | ./rill run demos/count.rk
```

The result is `2`. On 64 MiB + 37 bytes the direct SSE2 program ran in **5.57–5.72 ms** across three trials on one Ryzen 9 7940HS. Hand-vectorized Rust took 5.70–6.16 ms and packed Go took 10.68–11.38 ms. The RillASM and Rust results were close. The third trial used the revised high-bit loop. [Compare all six implementations and the build timings](bench/widen/README.md).

## Five tokens to sum squares

```text
u64=x*x
```

Feed [energy](demos/energy.rk) two bytes with values 3 and 4 and it prints 25. Every multiplication uses widened inputs. The default x86-64 build uses SSE2. Choose `--target avx2` for a machine with AVX2.

```sh
printf '\003\004' | ./rill run demos/energy.rk
```

| 64 MiB + 37 bytes, lower is better | RillASM | Hand-vectorized Rust | Unrolled Go |
|---|---:|---:|---:|
| [SSE2 trials](bench/energy/README.md) | **5.53–5.56 ms** | 5.87–6.01 ms | 24.82–24.90 ms |
| [AVX2 trials](bench/energy/avx/README.md) | **5.04–5.20 ms** | 5.56–5.72 ms | Unmeasured |

These ranges span two run medians on a Ryzen 9 7940HS including startup and file I/O. The earlier GCC path took 11.44–11.46 ms. At 64 KiB the SSE2 kernel alone improved **4.75–4.76×**. Some short calls regressed. RillASM provides a built-in driver. The other programs supply their own.

## Play The Last Berth

[Play The Last Berth on Linux or in an offline browser](https://github.com/micksoudant/rillasm/releases/tag/last-berth-v0.2.0). Take the helm, fire a broadside, and walk the deck to meet your crew. [Controls and source](demos/last-berth/README.md).

One line of RillASM decides whether a sailor can save you a watch.

```text
fare(base,mask,skill):u32=base-((mask&skill)>0)
```

An independent agent wrote the [three voyage rules](demos/last-berth/rules.rk) on its first attempt with the alpha 2 skill. A fourth [41-token rule](demos/last-berth/pigment.rk) now mixes watercolor samples across the frame. The released game uses C for physics, drawing and input. Linux and WebAssembly agreed on state and available weapons at [55,468 combat checkpoints](bench/helm/README.md).

## From one pixel to a playable game

The [application language](docs/APPLICATIONS.md) lets an agent write the voyage, combat, animation, watercolor drawing and interface in RillASM. Here is a complete fleet check.

```text
rec Ship{i32 hp;f64 x,y;}
Ship fleet[8];
alive(i32 i):i32=fleet[i].hp>0;
pub main():i32{fleet[0]=Ship{18,0,0};i32 n=0;for i:8{n+=alive(i);}return n!=1;}
```

Save as `game.ra` and run `./rill app game.ra --emit exe -o game`. Use `--emit asm` to inspect native output. The [four-file port](demos/last-berth/app/) still uses a C host for platform services. It used **3.20% fewer source tokens than compact C** on both tested tokenizers. See [controls, timing and tradeoffs](bench/application/README.md).

In the earlier [turn-based control](bench/agent-game/README.md), inline rules reduced median simulation time from **163 to 120 ns per voyage**. That comparison excludes rendering and real-time combat.

## Link a host application

Alpha 2 adds [native and WebAssembly library outputs](docs/LANGUAGE.md#native-and-webassembly-libraries). The [host skill supplement](skills/rillasm/LINK.md) covers the linking commands.

```sh
./rill obj demos/berth/tides.rk -o tides.o
./rill wasm demos/berth/tides.rk -o tides.wasm
```

The [headless voyage benchmark](bench/berth/README.md) measured 1.53× faster route calculations and 1.22× faster damage calculations on the recorded AVX2 workload. Four-element controls got slower. These timings exclude graphics.

## Generate a native library

```text
dot xy=x*y
clip xk:=min(x,k)
gain(src,!dst,$m,$b):u16:=src*m+b
```

`dot` sums products. `clip` caps each unsigned input at scalar `k`. `gain` multiplies and adds with 16-bit wrap. Name the output with `!` and broadcast scalars with `$`. Use `d(x,y):u8->u64=x*y` for a byte dot product with 64-bit products and accumulation.

```sh
./rill check demos/kernels.rk --json
./rill header demos/kernels.rk -o kernels.h
./rill asm demos/kernels.rk -o kernels.s
printf 'dot xy=x*y\n' | ./rill asm - --target avx2 --backend direct
```

The compiler parses `.rk` directly into typed operations. On Linux x86-64, standalone byte filters can go straight to SSE2 assembly and eligible u32 kernels to AVX2. Other supported kernels use C11 and GCC. Linux AArch64 kernels have run under QEMU. See [targets and calling rules](docs/LANGUAGE.md).

## Send only the expression that changes

```sh
./rill sig demos/kernels.rk --only clip
printf 'max(x,k)\n' | ./rill edit demos/kernels.rk --only clip -o changed.rk
```

This turns a ceiling into a floor. The compiler checks the new expression, preserves the public interface and writes a separate file. To edit several functions, send one `NAME EXPR` line per change. See the [edit guide](skills/rillasm/EDIT.md).

In a [blind comparison](bench/edit/README.md), GPT-6.3 Astra and GPT-6.2 Sol each completed all six edits in both formats. Replies fell from **72–74 tokens to 32**. Including instructions, signatures, commands and receipts, costs fell from **280–282 to 251**. The first pilot failed. We changed the guide and added unsigned `min` and `max` before testing on fresh tasks.

For frequent builds, `./rill prepare` caches checked Python bytecode. In the [final repeat](bench/startup2/README.md), median ROT13 builds fell from 35.43 ms to 28.90 ms, or 23.22 ms after preparation. Preparation itself took 41.54 ms. Unprepared checks got slightly slower.

## Earlier measurements since the first 2.0 preview

| Work | First preview | Measured revision | Change |
|---|---:|---:|---:|
| Check 32 distinct files, including interface replies | 704 ms | 24.6 ms batched | **28.6×** |
| Build 16 distinct edited filters | 1,444 ms | 96.7 ms batched | **14.9×** |
| Build ROT13 in one fresh process | 90.7 ms | 38.2 ms | **2.37×** |
| Run ROT13 on 8 MiB + 37 bytes | 3.86 ms | 2.19 ms | **1.76×** |
| Run posterization on the same input | 3.85 ms | 2.04 ms | **1.89×** |
| Source tokens for both demos | 49 | 33 | **33% fewer** |
| Visible tokens per correct result, follow-up | 80 | 70 | **12.5% fewer** |

[Local medians](bench/speed/README.md) on Linux x86-64, Ryzen 9 7940HS. The original CLI launched once per job. [Batch mode](docs/LANGUAGE.md#batch-compilation) shares startup and compiles each input anew. Repeated individual checks took slightly longer. The [small agent comparison](bench/author/transfer/README.md) used the same compiler for both guides, one four-task brief and o200k_base. Both arms passed 16/16 after an [earlier pilot failed](bench/author/README.md). These rows compare RillASM revisions or guides.

## How much does an agent need to read?

The [current skill](skills/rillasm/SKILL.md) teaches the named form in **103 o200k_base tokens**. In the [guide comparison](bench/author/width/examples/README.md), GPT-6.3 Astra and GPT-6.2 Sol each solved ten tasks on the first attempt with every guide. The full exchange fell from 499 to 462 tokens per author versus the original 140-token guide. Submitted source used 116 tokens in each case. The tests found identical native assembly on four targets.

We also tried [packing width digits](bench/author/width/README.md) and [using one numeric suffix](bench/author/width/uniform/README.md). Shorter source sometimes introduced errors. The checkout grammar still supports grouped u32 and fully named signatures.

## How it compares with Rust and Go

On the same Ryzen 9 7940HS, both filters built faster in RillASM. Tuned Rust tied on large ROT13 streams. Rust also led on most array operations. Go took longer on every array case tested.

| Metric, lower is better | RillASM | Rust | Go |
|---|---:|---:|---:|
| Source tokens, both tuned filters | **33** | 359 | 483 |
| Build ROT13, ms | **37.35** | 107.23 | 92.87 |
| Build posterize, ms | **39.98** | 118.49 | 114.00 |
| ROT13, 64 MiB + 37 bytes, ms | 16.23 | 16.25 | 29.02 |
| Posterize, 64 MiB + 37 bytes, ms | **13.59** | 15.41 | 18.48 |
| Clamp 4,096 u32 values, baseline x86-64, ns | 440 | **369** | 1,757 |
| Dot product of 4,096 pairs, AVX2 / v3, ns | 116.9 | 115.9 | 953.1 |

[Methods, all array results, original programs and both tuned trials](bench/peers/README.md) · [Raw filter samples for this table](bench/peers/repeat.json)

Medians on one Linux machine, RillASM b9347e0, rustc 1.100.1 and Go 1.27.5. Complete filters include process startup and file I/O. Arrays time repeated function calls. Rust had lower medians in 11 of 12 array comparisons, several within sample variation. Token counts use o200k_base and include explicit Rust and Go I/O. RillASM supplies that code. The original, shorter peer programs used 287 Rust and 337 Go tokens. Total agent effort across languages remains unmeasured.

## What we have verified

| Check | Result |
|---|---:|
| 968 integer kernels across three routes | 993,168 calls passed |
| 13 typed kernels across four routes | 8,736 calls passed |
| Independent CLI and C interface checks | 10,356 calls passed |
| Byte filters | All 256 byte values, empty inputs and long streams passed |

Counts include repeated cases across configurations. [Reproduce the measurements](docs/LEDGER.md). Broader application performance and total agent cost remain open.

## Development history

The following studies are pinned to their original compiler revisions.

### Alpha 11 · Faster feedback for native development

For small Linux object files, start an agent with the [158-token native guide](skills/rillasm/NATIVE.md). Here is a complete example that widens before multiplying.

```text
pub energy(u16* p,i32 n):u64{
 u64 s=0;
 for i:n{s+=u64(p[i])*p[i];}
 return s;
}
```

| Measured cost | Before | After |
|---|---:|---:|
| Native guide, o200k_base | 315 | **158** |
| Ten author sessions, counted tokens | 6,077 | **4,442** |
| Correct first attempts | 10/10 | 10/10 |
| Fresh context query | 105.3 ms | **68.3 ms** |
| Fresh application check | 94.8 ms | **76.8 ms** |

[The study](bench/alpha11/README.md) held the compiler fixed for the author trials. Most of the **26.9%** saving came from the guide. Counts include standardized commands and replies, excluding guide selection, reasoning and tool metadata. A separate alpha 10 versus 11 comparison timed ten alternating pairs on a small Linux project without prepared bytecode. With prepared bytecode, object builds were essentially flat. See [measurements and limitations](docs/LEDGER.md).

### Alpha 10 · One instruction for 16 byte differences

```text
u64=x>37?x-37:37-x
```

This program sums the absolute distance of each input byte from 37. Both baseline agents wrote `u64=(x>37)*(x-37)+(x<37)*(37-x)` instead. The compiler checks all 256 byte values and emits the same SSE2 loop for both spellings. The `psadbw` instruction computes 16 differences and two partial sums. A scalar loop handles the tail.

| Same agent-written expression, Linux x86-64 | Alpha 9 | Alpha 10 |
|---|---:|---:|
| 16 MiB stdin, median | 17.02 ms | **3.59 ms** |
| Fresh build, median | 105.29 ms | **48.10 ms** |
| Executable size | 16,296 B | **4,888 B** |
| One-byte kernel call, median | **1.45 ns** | 2.09 ns |

The **4.74×** whole-program speedup applies to the comparison-mask form above on a Ryzen 9 7940HS. The shorter conditional form sped up 2.78×. A plain threshold control was essentially unchanged. See [measurements, controls and limits](bench/alpha10/README.md).

For standalone stdin tasks, give an agent the [59-token stream guide](skills/rillasm/STREAM.md) on its own. For libraries use the [kernel skill](skills/rillasm/SKILL.md). For applications use the [application guide](skills/rillasm/APP.md).

### Alpha 9 · Select a callback before it changes

```text
callback Map(i32 a,b):i32;
rec Port{Map send;}
pub flush(Port* p,i32 count):i32{
 i32 s=0;
 for i:count{s+=p[i].send(gather(),gather());}
 return s;
}
```

Here `gather` is supplied by another file. Each iteration selects the current port’s mapping before gathering either sample, even if gathering replaces that mapping. [See the precise limits and a runnable example](docs/APPLICATIONS.md#callback-selection-since-alpha-9).

| Four callback tasks × two models | Alpha 8 | Alpha 9 |
|---|---:|---:|
| Correct first attempts | 8/8 | 8/8 |
| Final source tokens | 484 | **376** |
| Guide, brief, task, drafts and replies | 4,802 | **4,678** |

[Thirty fresh author sessions](bench/alpha9/README.md) tested the compiler and guides. The matched endpoints used **22.3% fewer source tokens** and **2.6% fewer counted tokens** on o200k_base. Tool wrappers, feedback and reasoning are excluded. All 24 optimized object pairs matched byte for byte across x86-64, AArch64 and WebAssembly. Median paired-target build time rose from 204 to 212 ms on a noisy host. These small tasks show a writing benefit. The generated instructions were identical.

### Alpha 8 · One order across Linux and WebAssembly

```text
i32 n;
next():i32=++n;
pair(i32 a,b):i32=10*a+b;
pub ticket():i32=pair(next(),next());
```

The first ticket is **12** on both targets. Before alpha 8 this expression returned 21 on native GCC and 12 on WebAssembly Clang. Named fixed-arity calls now evaluate arguments from left to right. See [the precise rule](docs/APPLICATIONS.md#argument-order-since-alpha-8) for the later callback extension and exceptions.

We ran [24 fresh agent trials](bench/alpha8/README.md) with GPT-6.3 Astra and GPT-6.2 Sol. Six matched model/task pairs compared the previous release with the final candidate.

| Three tasks × two models | Alpha 7 | Alpha 8 |
|---|---:|---:|
| Correct on first draft | 5/6 | 6/6 |
| Final source, o200k_base | 390 | **324** |
| Guide, brief, task, drafts and replies | 3,833 | **3,582** |

The six pairs produced **12 identical object comparisons** across native and WebAssembly builds. The measured token saving falls from 6.5% to 2.6% if we remove one baseline retry. Counts exclude tool wrappers, reasoning and feedback. These small tasks give early evidence. [Game timing](docs/LEDGER.md) showed no clear speed change.

### Alpha 7 · Faster source queries and byte streams

A single spelling change used to move some byte reductions off the direct assembly path. The compiler now recognizes `u64=(x&128)!=0` as a high-bit count. It emits the same binary as `u64=x>127` on Linux x86-64.

| [Median measurements](bench/alpha7/README.md) | Alpha 6 | Alpha 7 |
|---|---:|---:|
| Archipolia camera query, 20 files | 627 ms | **252 ms** |
| Peak memory for that query | 246.7 MiB | **29.1 MiB** |
| Public query with a 1 MiB string | 260 ms | **119 ms** |
| High-bit count, 16 MiB | 8.47 ms | **5.28 ms** |
| `u64=x*x%65536`, 16 MiB | 5.81 ms | **3.49 ms** |

The camera query returned identical text. Both stream cases previously missed optimizations available to shorter expressions. The [full build comparison](docs/LEDGER.md) was mixed on this busy machine. The paired build had a slower median than alpha 6. Keep existing parallel scripts for speed.

### One build for Linux and the browser

Compile both objects from the same source and keep the assembly. The second command needs GCC and Clang with wasm32 support.

```sh
./rill app context damage bench/application/trials/ship.ra
./rill app bench/application/trials/ship.ra --emit obj -o ship.o --save-asm ship.s --also-wasm web.o
```

See the [alpha 6 experiments](bench/alpha6/README.md) for sequential and parallel controls and the [first alpha](docs/adr/0067-alpha-mixed.md) for mixed-backend dispatch.

#### Read just the code you need

Use `app context` to request the implementation and signatures of direct dependencies. In one blind crew-capacity edit, the supplied source fell from **10,058 to 119 tokens**. Both agents passed the same native and WebAssembly checks on their first attempt. The full guide and answers bring the measured reduction to about 20× for this task. [Results and limitations](bench/alpha5/README.md) include slower clean builds against an existing workaround and a mixed large-array result. See the [application guide](skills/rillasm/APP.md) for the syntax.

## Why 2.0?

The [1.x releases](https://github.com/micksoudant/rillasm/releases/tag/v1.0.0) preserve our Python-inspired prototype. Version 2.0.0 is the first stable release of the redesigned language. Use the guides from the same checkout as the compiler.

## Project and license

[ADR-0052](docs/adr/0052-clean-slate.md) starts a separate language on main. The [prototype archive](https://github.com/micksoudant/rillasm/tree/archive/prototype) preserves the old compiler, application portfolio, agent trials and benchmarks. Its `.rill` source and project files are outside 2.0. No migration or compatibility mode is included.

See [project rules](AGENTS.md), [contributing](CONTRIBUTING.md) and [decision records](docs/adr/README.md). Copyright © 2026 Mick Soudant. Distributed under [Apache 2.0](LICENSE) with [attribution](NOTICE).
