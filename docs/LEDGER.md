# RillASM evidence ledger

17 December 2026 · Baseline **0.2** (`369c7dd`) · Original campaign skill, compiler and demos **0.2.1** (`c52d113`)

[Reproduce the measurements](../bench/README.md) · [Raw data](../bench/) · [Decisions and reviews](adr/0009-campaign.md) · [Blind trial brief](../bench/blind/brief.md)

All measurements come from one Linux x86-64 AMD Ryzen 9 7940HS with GCC 16.2.1. Peer builds use rustc 1.100.1 and Go 1.27.5. JSON paths are relative to `bench/`. The raw files contain samples, output hashes and, where available, median absolute deviations (MAD).

**Reading the tables.** Application and build times are median milliseconds unless specified. Ratios divide comparison time by RillASM time. For descriptive counts, unrounded ratios from 0.95 to 1.05 inclusive count as ties. This band is a reporting choice and carries no statistical significance. Compare implementations within a row. Inputs, processor affinity and load vary across sessions.

**File method.** Seven fresh processes per variant in shuffled order with warm file input through stdin, regular file output and no fsync. Updated harnesses verify status and output outside the timed interval. CPU 2 unless specified. Peer builds use five timed commands after one warm-up per compiler, fresh source and executable paths and a changed comment. Go dependencies use a private warm cache. Rust uses neither Cargo nor incremental builds.

## Literal search with comparable implementations

`matched.json` compares the RillASM literal-search program against the Rust and Go `fastgrep` implementations and the reference tool. The test counted lines containing one literal on a 25,600,000-byte fixture. It included 30 correctness checks. Input hashes, output hashes and statuses match the corresponding cases in `peers.json` and `blind/results.json`.

| Literal | RillASM ± MAD | Rust ± MAD | Go ± MAD | Reference ± MAD | Rust / RillASM | Go / RillASM |
|---|---:|---:|---:|---:|---:|---:|
| ERR | 7.157 ± 0.147 | 6.861 ± 0.441 | 7.573 ± 0.088 | 6.351 ± 0.236 | 0.959× | 1.058× |
| not-found | 6.969 ± 0.104 | 6.953 ± 0.432 | 7.516 ± 0.121 | 6.413 ± 0.290 | 0.998× | 1.079× |
| aa | 9.794 ± 0.156 | 10.012 ± 0.089 | 10.907 ± 0.417 | 10.160 ± 0.163 | 1.022× | 1.114× |

Rust and RillASM tied in all three cases. Go took 6–11% longer. The reference beat RillASM on `ERR` and `not-found` and tied on `aa`. Median builds took 128.636 ms for RillASM, 187.798 ms for Rust and 141.803 ms for Go. Linked text was 1,392, 250,043 and 634,033 bytes respectively. Runtime linkage differs, so these sizes cannot establish total deployment or memory cost.

The earlier Rust implementation in `peers.json` took 9.62 times as long as RillASM on `ERR`. The matched Rust version took 0.96 times as long in its own session. The earlier gap depended on implementation choice. Keep the two sets separate.

## Source and context costs

All token pairs below are **o200k_base / cl100k_base** from `ledger.json`. Authored counts use the saved source. Compact and expanded forms are mechanical transformations. Compare like forms across revisions.

| Program | 0.2 authored | Current authored | 0.2 compact | Current compact | Current expanded |
|---|---:|---:|---:|---:|---:|
| base64 | 1,595 / 1,603 | 1,576 / 1,582 | 1,447 / 1,450 | 1,428 / 1,429 | 1,850 / 1,856 |
| skylark | 3,897 / 3,906 | 3,584 / 3,593 | 3,477 / 3,486 | 3,170 / 3,174 | 4,231 / 4,232 |
| wc | — | 309 / 308 | — | 275 / 274 | 398 / 398 |
| grep | — | 211 / 210 | — | 190 / 189 | 258 / 258 |
| cut | — | 728 / 729 | — | 714 / 714 | 916 / 916 |
| transpose | — | 449 / 450 | — | 416 / 416 | 552 / 552 |
| life | — | 912 / 912 | — | 823 / 822 | 1,104 / 1,104 |
| unlz4 | — | 1,396 / 1,398 | — | 1,329 / 1,333 | 1,757 / 1,757 |
| gray | — | 2,381 / 2,365 | — | 2,312 / 2,299 | 3,096 / 3,093 |
| factor | — | 1,415 / 1,412 | — | 1,354 / 1,351 | 1,842 / 1,842 |
| weather | — | 1,141 / 1,134 | — | 1,072 / 1,068 | 1,410 / 1,410 |
| lines | 74 / 74 | 33 / 33 | 56 / 56 | 30 / 30 | 45 / 45 |
| scan | — | 126 / 125 | — | 117 / 116 | 170 / 170 |
| kernels | 74 / 74 | 74 / 74 | 59 / 60 | 59 / 60 | 137 / 137 |

* Base64 and Skylark together fell from 5,492 / 5,509 to 5,160 / 5,175 authored tokens, and from 4,924 / 4,936 to 4,598 / 4,603 compact tokens. That is a 6.0% authored reduction and a 6.6% compact reduction on o200k_base. Both source and compiler changed.
* Across the two demos and nine portfolio programs, the current totals are 14,102 / 14,093 authored, 13,083 / 13,069 compact and 17,414 / 17,418 expanded. This excludes the separate lines, scan and kernel examples. The compact form saved 7.2% against current authored source on o200k_base.
* Loading `SKILL.md` alone grew from 453 / 452 to 541 / 540 tokens. Including the application and language references brings those totals to 3,045 / 3,043 and 3,730 / 3,724. The additional 685 o200k_base tokens for all three documents exceed the 332 authored tokens saved on the two original demos. Actual context use depends on which documents are loaded and reused.

| Authored program | RillASM | Rust | Go |
|---|---:|---:|---:|
| Matched grep | 211 / 210 | 692 / 690 | 430 / 426 |
| Earlier grep | 211 / 210 | 190 / 189 | 221 / 215 |
| Lines | 33 / 33 | 146 / 146 | 116 / 115 |
| Transpose | 449 / 450 | 462 / 463 | 445 / 443 |
| Kernels | 74 / 74 | 408 / 400 | — |

The earlier Rust grep was shorter than authored RillASM. Go transpose was also slightly shorter. Counts describe these source files and exclude toolchains, dependencies and model interactions.

## Blind reconstruction of literal search

Three agents received the same `blind/brief.md`, fresh contexts and separate directories. Agent A received 0.2 and B and C received 0.2.1. The filesystem was shared. Instructions separated the agents from each other and the evaluator, without operating-system access controls. The brief allowed eight compiler invocations and locally generated tests. Package and evaluation hashes are in `blind/freeze.json`.

**All three first submissions and all three final submissions built and passed 111/111 held-out checks each** (`blind/results.json`). The reference solution also passed. All 15 logged development builds succeeded. Invocation counts include optimization experiments. This is one task with one baseline and two current attempts, too few to attribute differences to a skill version.

| Agent | Skill | Invocations | First source | Final source | Added-line token total |
|---|---|---:|---:|---:|---:|
| A | 0.2 | 7 | 434 / 429 | 763 / 758 | 1,388 / 1,384 |
| B | 0.2.1 | 5 | 350 / 350 | 446 / 446 | 944 / 944 |
| C | 0.2.1 | 3 | 182 / 182 | 426 / 426 | 599 / 599 |

`ledger.json` records full source snapshots and `added_lines` separately. The latter counts tokens in the first file and then only added lines in each successive diff. A changed line counts in full. An unchanged copy adds zero. This proxy omits deleted lines, prompts, tool traffic, reasoning and any unsaved revisions. Exact per-agent chat and tool token counts were unavailable.

| Agent | First | Repair 1 | Repair 2 | Repair 3 | Repair 4 | Repair 5 | Repair 6 | Final file |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 434 / 429 | 200 / 201 | 173 / 173 | 116 / 116 | 263 / 264 | 97 / 97 | 105 / 104 | 0 / 0 |
| B | 350 / 350 | 74 / 74 | 115 / 115 | 174 / 174 | — | — | — | 231 / 231 |
| C | 182 / 182 | 274 / 274 | 143 / 143 | — | — | — | — | 0 / 0 |

**Separate revision audit.** `blind/audit.json` tested 48 supplemental cases on each of 15 distinct source revisions. Fourteen passed all 48. C’s `repair1.rill` failed eight dense-match cases. Adding a pending match to an all-ones mask wrapped to zero, losing the count on a long matching line. C fixed it by retaining the pending match across blocks without LF. The first and final versions passed all 48. A and C copied their last repair unchanged to the final file. B’s final file was a distinct fifth build. See `blind/c/log.md` for the reproducer.

| Final runtime | A | B | C | Repository grep | GNU |
|---|---:|---:|---:|---:|---:|
| ERR | 11.455 | 7.692 | 8.337 | 6.066 | 5.773 |
| not-found | 11.569 | 7.451 | 8.470 | 5.817 | 5.675 |
| aa | 12.008 | 8.470 | 8.421 | 8.481 | 9.579 |

The repository grep hash matches the current authored file in `ledger.json`. All three submissions trailed both references for `ERR` and `not-found`. B and C tied repository grep on `aa` and led GNU there. Their final files were longer than their own first drafts and the repository solution.

## Runtime and builds against 0.2

The two race sessions matched input and output hashes on each case. The first pair comes from `race-first.json`. The last four columns use `race.json`. The common input was 16,777,217 bytes and decoding consumed the 22,369,624-byte encoded file.

| Case | First 0.2 / current | 0.2 | Current | GNU | 0.2 / current |
|---|---:|---:|---:|---:|---:|
| lines | 47.373 / 6.672 | 45.490 | 5.826 | 5.306 | 7.81× |
| scan | 16.699 / 6.912 | 14.128 | 4.836 | 4.400 | 2.92× |
| encode | 14.678 / 14.519 | 11.687 | 11.696 | 17.988 | 1.00× |
| decode | 14.711 / 15.328 | 11.523 | 11.433 | 29.119 | 1.01× |

ADR-0009 records edits to the line counter and both demos alongside compiler changes. These comparisons include both effects. Lines and scan improved against 0.2 but trailed GNU. Base64 tied 0.2 both ways and beat GNU. Lines took 5.826 ms against Rust’s 9.996 ms. Native variants measured 5.247 vs 6.004 ms. Skylark’s replay hash matched both sessions and the historical replay. The median of seven frame medians rose from 62.838 to 66.274 µs in the rerun and from 71.931 to 80.010 µs in the first session.

Clean build medians from the rerun, in ms, using five observations each. The assembly row measures a separate output stage.

| Build | 0.2 | Current | Rust | 0.2 / current |
|---|---:|---:|---:|---:|
| lines | 148.61 | 202.52 | 201.55 | 0.73× |
| scan | 135.47 | 158.34 | — | 0.86× |
| base64 | 641.04 | 372.72 | — | 1.72× |
| skylark | 544.55 | 593.44 | — | 0.92× |
| assembly | 58.45 | 55.53 | 63.70 | 1.053× |

Base64 built faster while lines, scan and Skylark built slower than 0.2. Native lines builds reversed direction against Rust between sessions (377.77 vs 220.74 ms first, 183.37 vs 203.67 rerun). No stable native build advantage established.

## Earlier Rust and Go controls

`peers.json` records 10 line checks, 30 search checks and 5 transpose checks. The JSON labels the additional implementation “reference”. Its grep/ERR input and output hashes match the CPU 0 grep fixture. Other rows and CPU assignments differ across studies. These comparisons apply to the particular implementations measured.

| Runtime case | RillASM | Rust | Go | Reference | Rust / RillASM | Go / RillASM |
|---|---:|---:|---:|---:|---:|---:|
| lines/random | 5.015 | 9.166 | 5.288 | 4.388 | 1.828× | 1.054× |
| lines/dense | 5.316 | 9.111 | 5.232 | 4.501 | 1.714× | 0.984× |
| lines/none | 4.833 | 8.665 | 5.466 | 4.628 | 1.793× | 1.131× |
| grep/ERR | 5.940 | 57.118 | 9.030 | 5.838 | 9.615× | 1.520× |
| grep/not-found | 5.843 | 50.327 | 8.929 | 5.981 | 8.614× | 1.528× |
| grep/aa | 8.651 | 11.075 | 9.255 | 9.633 | 1.280× | 1.070× |
| transpose/2049x2047 | 30.056 | 30.617 | 35.379 | 124.213 | 1.019× | 1.177× |
| transpose/4096x256 | 8.785 | 8.771 | 12.210 | 33.711 | 0.998× | 1.390× |
| transpose/257x4095 | 8.495 | 9.388 | 11.869 | 29.796 | 1.105× | 1.397× |

For these earlier implementations only, RillASM runtime wins / ties / losses were **7 / 2 / 0 against Rust**, **8 / 1 / 0 against Go** and **4 / 3 / 2 against the reference**. Rust edged ahead at 4096 × 256 and Go on dense lines, both inside the tie band. The two clear losses were reference line counts on random and dense data.

These build times use the same warm-dependency method as the matched comparison.

| Build | RillASM | Rust | Go | Rust / RillASM | Go / RillASM |
|---|---:|---:|---:|---:|---:|
| lines | 128.152 | 123.152 | 134.432 | 0.961× | 1.049× |
| grep | 123.642 | 172.882 | 140.659 | 1.398× | 1.138× |
| transpose | 154.773 | 152.312 | 141.584 | 0.984× | 0.915× |

Build wins / ties / losses were **1 / 2 / 0 against Rust** and **1 / 1 / 1 against Go**. Grep built faster than both. Go won transpose. Rust had lower line and transpose medians within the tie band. Linked text ranged from 1,392–2,356 bytes for RillASM, 247,371–249,819 for Rust and 632,081–636,689 for Go. Different runtime linkage limits interpretation. These figures do not represent total installation or memory costs.

## Portfolio • nine workloads

`docs/adr/0009-campaign.md` records 34 passing tests, 2,360 matched GNU decode cases and 48 sanitizer round trips per codec path with leak checks disabled. Updates include checked terminal LZ4 sequences, field and factor parsing fixes, little-endian word transfers, batched GCD, JPEG block shortcuts and narrower x86 headers. The harness checks output and status outside timed intervals.

CPU 0 for the next two tables. Earlier and latest input and output hashes match across all 18 cases. Reference times moved between sessions. Changes across sessions cannot isolate individual optimizations.

### Text and image programs

`portfolio.json` gives earlier dispatch values. Other columns use `current.json`. The text fixture is 25,600,000 bytes. Word counting assumes C locale and POSIXLY_CORRECT unset. Search uses one literal without a newline. Field selection uses a single byte other than LF.

| Mode | Earlier dispatch | Reference | Portable | Dispatch | Ref / dispatch |
|---|---:|---:|---:|---:|---:|
| wc | 8.340 | 28.377 | 31.749 | 7.118 | 3.99× |
| grep | 7.481 | 7.481 | 7.588 | 7.474 | 1.00× |
| cut | 19.812 | 27.548 | 20.064 | 19.887 | 1.39× |
| transpose | 43.232 | 162.223 | 38.869 | 35.628 | 4.55× |
| life | 5.133 | 42.286 | 4.231 | 4.177 | 10.12× |

Grep tied. Portable wc lost. Dispatch wc linked text was 11,678 bytes against 2,851 portable. Image cases cover P6 RGB8 transpose and one P1/P4 Life generation only.

### Codecs and number theory

RillASM columns follow `before-more.json`, `batched.json` and `more.json`. References and ratios come from the last session alone. The reference programs were lz4 1.11.1, djpeg from libjpeg-turbo 3.2.1 and GNU factor 9.12.

| Case | Early | Interim | Latest | Reference | Ref / latest |
|---|---:|---:|---:|---:|---:|
| unlz4/runs | 12.565 | 10.367 | 9.314 | 18.281 | 1.96× |
| unlz4/records | 12.833 | 10.965 | 9.686 | 18.572 | 1.92× |
| unlz4/random | 29.132 | 22.000 | 21.181 | 39.815 | 1.88× |
| gray/flat50 | 9.344 | 4.113 | 3.174 | 2.905 | 0.92× |
| gray/flat90 | 9.237 | 4.298 | 3.378 | 2.846 | 0.84× |
| gray/flat98 | 9.339 | 4.443 | 3.182 | 2.962 | 0.93× |
| gray/texture50 | 18.969 | 13.175 | 11.125 | 6.272 | 0.56× |
| gray/texture90 | 22.361 | 14.154 | 12.531 | 7.646 | 0.61× |
| gray/texture98 | 21.541 | 13.293 | 12.642 | 8.538 | 0.68× |
| factor/small | 3.344 | 3.358 | 2.777 | 2.716 | 0.98× |
| factor/prime | 5.197 | 5.539 | 4.882 | 4.070 | 0.83× |
| factor/power | 7.220 | 7.455 | 3.340 | 3.631 | 1.09× |
| factor/semiprime | 45.014 | 7.360 | 6.167 | 5.223 | 0.85× |

* LZ4 led on three independent-frame decodes of 16 MiB each. Compressed input is buffered and output can precede a final checksum error.
* Grayscale JPEG lost all six cases. Scope is single-component, single-scan sequential 8-bit Huffman JPEG without restarts, up to 100 million pixels.
* Unsigned 64-bit factorization led on powers, tied on small inputs and lost on primes and semiprimes. Bounded retries can fail. The semiprime change coincided with linked text growing from 6,961 to 8,273 bytes.

### Weather aggregation

CPU 6, named file, captured output, fresh processes including OpenJDK 21.0.13.1 startup. One million rows used five timed runs after warm-up with alternating order. The billion-row test used **one observation each**. RillASM uses integer tenths and up to 10,000 UTF-8 keys of 1–100 bytes.

| JSON file | Rows | Portable | Java baseline | Java gonix | Baseline / portable | gonix / portable |
|---|---:|---:|---:|---:|---:|---:|
| million.json | 1,000,000 | 33.004 | 491.810 | 178.207 | 14.90× | 5.40× |
| million-current.json | 1,000,000 | 18.923 | 470.817 | 166.236 | 24.88× | 8.79× |
| billion.json | 1,000,000,000 | 27,892.015 | 108,169.350 | 13,160.950 | 3.88× | 0.47× |
| billion-current.json | 1,000,000,000 | 13,856.304 | 111,713.148 | 12,429.065 | 8.06× | 0.90× |

The Java source hashes match upstream revision `db064194be375edc02d6dbcd21268ad40f7e2869`. The early and current fixtures at each scale differ in byte counts and input and output hashes. Each row compares programs on the same input. RillASM led both Java programs on both million-row fixtures, where fresh JVM startup matters. On the current billion-row input, RillASM took 13.856 s against 12.429 s for gonix and 111.713 s for baseline. It took 11.5% longer than gonix. There is no estimate of dispersion from a single observation.

The first accepted billion-row output hash began `4fd58fe7fcd6` after a UTF-8 locale fix. A separate 14.41 s probe on a different core matched that digest. The current billion-row output begins `e39df4536ba3`. Peak resident memory includes mapped file pages. Multicore scaling remains unmeasured.

## Kernel measurements

`race.json` records nine samples and 78 verified lengths on CPU 2 with AVX2. Units are ns/element. Both u4 columns use fixed four-way unrolling. Tuned is the fastest measured variant per row, chosen on the timed data. C uses the factored control for checksum. This selection favors RillASM and cannot predict a fixed default.

| Kernel | Elements | 0.2 u4 | Current u4 | Tuned | Variant | Rust | C |
|---|---:|---:|---:|---:|---|---:|---:|
| dot | 31 | 0.08991 | 0.08990 | 0.08301 | u1 | 0.13143 | 0.09682 |
| dot | 4,096 | 0.04428 | 0.04454 | 0.04435 | u8 | 0.04442 | 0.04434 |
| dot | 262,144 | 0.07406 | 0.07633 | 0.07382 | u2 | 0.07665 | 0.07342 |
| mix | 31 | 0.09187 | 0.09190 | 0.08482 | u2 | 0.12724 | 0.10098 |
| mix | 4,096 | 0.08381 | 0.08548 | 0.08384 | u1 | 0.08343 | 0.08597 |
| mix | 262,144 | 0.10153 | 0.10228 | 0.10192 | u8 | 0.10171 | 0.10041 |
| distance | 31 | 0.10269 | 0.09687 | 0.08997 | u2 | 0.17829 | 0.10387 |
| distance | 4,096 | 0.04464 | 0.04441 | 0.04420 | u1 | 0.04478 | 0.04513 |
| distance | 262,144 | 0.07523 | 0.07460 | 0.07460 | u4 | 0.07595 | 0.07609 |
| checksum | 31 | 0.09738 | 0.09687 | 0.08307 | u2 | 0.16770 | 0.09699 |
| checksum | 4,096 | 0.02219 | 0.02258 | 0.02258 | u4 | 0.02307 | 0.02829 |
| checksum | 262,144 | 0.03629 | 0.03573 | 0.03573 | u4 | 0.03626 | 0.03601 |

With fixed u4 the current build had lower medians than Rust on 9 of 12 rows and lower medians than 0.2 on 6 of 12. Several differences were very small. The selected variant led Rust and 0.2 on all four 31-element cases. Larger cases were within the tie band against Rust and 0.2, including slightly slower mix medians. At 4,096 elements the checksum ratio was 1.25× against factored C, 1.02× against Rust and 0.98× against 0.2.

## Earlier checkpoints

* `61ac90e` introduced typed Python-like source, GCC lowering and direct AVX2 kernels. In `results.json` the 4,096-element checksum ratio fell from 1.61× against plain C to 1.27× against factored C. Large mix lost to C. A subsequent run in `kernels-new.json` gave 1.25× against factored C and lost on large distance.
* `89039a3`, `apps.json`, ADRs 0005–0006. Nine samples per Base64 case on CPU 2, 33,554,433-byte payload. Dispatch against GNU 9.12 measured 1.93–3.86× with tmpfs output and 3.64–8.72× with discarded output. Portable plain encoding lost with both sinks. Skylark rendered 1,200 headless 480 × 270 frames at 0.0764 ms median and 0.2074 ms p99. Replay and SDL dummy tests passed. Physical display and input latency remain unmeasured.
* `369c7dd` froze 0.2 with 23 tests passing. Explicit and compact forms produced identical assembly per demo (`app_tokens.json`). `01cfa7e` integrated five more programs with 29 tests passing. Before streaming, grep and cut trailed their references at 0.31× and 0.64× (`before-streaming.json`). The early `before-more.json` copy matched byte for byte (`e8c69ac24ff5`). The intermediate run is preserved once as `batched.json` (`f7893458a925`).


## Change log and next measurements

| Change | Evidence to keep | Remaining question |
|---|---|---|
| SSE2 and AVX2 byte masks | Same scan source on both compilers, 14.13 to 4.84 ms in race.json | How much comes from byte comparisons and how much from I/O on other CPUs? |
| Short buffer calls and untyped u64 parameters | Base64 lost 19 authored tokens. Build time fell with narrower GCC headers. | Does a smaller reference card offset the extra skill context? |
| Constant tables for glyphs and witnesses | Skylark lost 313 authored tokens. Replay was identical. | Can the renderer recover the frame-time regression without extra state? |
| Streaming chunks, records and byte counts | 33-token line counter, three successful literal-search reconstructions | How do memory and throughput change on long LF-free streams and short pipe reads? |
| Unaligned word transfers and lookup tables | Faster JPEG and weather sessions, with Java and djpeg controls | Can textured JPEG close its remaining gap? |
| Batched GCD, powers of two and trial division | Three separate factor sessions with the same four input classes | Which classes benefit from a wider modular arithmetic backend? |

For the next checkpoint, repeat independent builds with balanced groups and more tasks, record compiler invocations automatically and keep a separate holdout for tuning. Track records and modules in [issue 4](https://github.com/micksoudant/rillasm/issues/4) and an executed second architecture in [issue 5](https://github.com/micksoudant/rillasm/issues/5). The current results establish neither a universal language ranking nor a hardware limit.

## 2026-12-17 — Dense syntax pilot

[ADR 0011](adr/0011-agent-first.md) keeps the current default pending replication. Token pairs below use o200k_base / cl100k_base.

[Mechanical conversion](../bench/density/corpus.json) of 11 apps reduced compact source from 13,083 / 13,069 tokens to 11,401 / 11,331 with dense ASCII and 11,581 / 11,552 with dense Han. Shortening local names brought ASCII to 11,087 / 11,021 (15.3% / 15.7% below compact) and Han to 11,266 / 11,241. The five examples separately went from 433 / 436 compact to 367 / 364 ASCII and 371 / 370 Han. All six forms produced identical assembly per program and target across 16 x86-64 builds, four dispatch builds and one direct AVX2 build. In uncompiled controls, replacing keywords alone saved zero tokens with ASCII and added 109 / 471 with Han against authored apps.

[Direct authoring](../bench/density/trial/submissions.json) used two fresh contexts per syntax, each solving two streaming tasks and one repair. All 18 first drafts built and passed 45 hidden cases apiece. All six solutions for each task shared one assembly hash, three hashes overall.

| Syntax | First pass | Final pass | Final source total | Proxy total | Proxy per correct |
|---|---:|---:|---:|---:|---:|
| Plain | 6/6 | 6/6 | 304 / 303 | 1,318 / 1,315 | 219.7 / 219.2 |
| ASCII | 6/6 | 6/6 | 240 / 230 | 1,252 / 1,236 | 208.7 / 206.0 |
| Han | 6/6 | 6/6 | 244 / 234 | 1,262 / 1,258 | 210.3 / 209.7 |

The [proxy](../bench/density/trial/results.json) counts one brief, card and edit input per context plus all drafts and feedback. Against plain, ASCII saved 5.0% / 6.0% and Han saved 4.2% / 4.3%. Charging the card per task cuts ASCII savings to 1.4% / 1.8% and makes Han 0.5% more expensive on cl100k_base. Other tool traffic and reasoning are excluded. No retries occurred. Time, build latency, runtime and memory remain unmeasured. Repeat on new tasks and models with longer edits and full token accounting.

Only 10 distinct draft strings occurred. Both authors in each dense group submitted identical source per task. The supplied repair closely resembled the examples. The authors shared a filesystem and were separated by instructions and fresh contexts. This study has six sessions on three small tasks. It cannot establish that unfamiliar syntax is equally reliable in general.

## 2026-12-17 — Shared image parser and weather records

The [harness](../bench/migrations.py) rebuilt the single-file controls in `apps/` and the [projects](../examples/projects/) with the same x86-64 compiler. Life and transpose share `pnm.rill`. Weather stores station statistics in a `Totals` record array. [Raw samples and hashes](../bench/migrations.json) cover 11 shuffled rounds after one warm-up per build on Ryzen 9 7940HS logical CPU 0 with GCC 16.2.1. Each process used warm file input and regular file output without fsync.

Arrows run from control to project. Source tokens include dependencies per build, in o200k_base / cl100k_base order. Times show median ± MAD.

| Fixture | Source tokens | Control ms | Project ms | Linked `.text` bytes | Allocation calls |
|---|---:|---:|---:|---:|---:|
| Life, 4096 × 4096 P4 | 912 / 912 → 926 / 926 | 9.185 ± 0.313 | 9.211 ± 0.449 | 3,764 → 3,700 | 4 → 3 |
| Transpose, 2048 × 2048 P6 | 449 / 450 → 463 / 464 | 32.504 ± 0.414 | 32.426 ± 0.814 | 2,356 → 2,484 | 3 → 2 |
| Weather, 1 million rows | 1,141 / 1,134 → 1,106 / 1,101 | 63.421 ± 4.126 | 59.520 ± 2.539 | 5,362 → 5,218 | 4 → 5 |

**Reuse and losses.** Each image build costs 14 extra source tokens on both encodings. Counting the 210-token parser once across the pair reduces 1,361 / 1,362 to 1,179 / 1,180, saving 182 tokens each. Both image runtimes fall in the tie band. Life took 0.3% longer and transpose added 128 bytes of linked code. Weather took 6.2% less time and added one allocation call at both 10,000 and 1 million rows.

**Correctness.** Every warm-up and timed run exited 0 and matched the control output SHA-256. All ten [project](../tests/test_projects.py) and [record](../tests/test_records.py) tests passed, including comparisons with `pbmlife` and `pamflip -transpose` at four sizes each, expected weather output for rounding and Unicode ordering, and four malformed-row rejections.

**Limits.** Weather repeats one 10,000-row block 100 times. Separate instrumented builds count program calls to `malloc`, `calloc` and `realloc`, excluding libc internals. Peak memory, build latency, total agent cost including retries, and peer or original runtimes remain unmeasured for these fixtures.

## 2026-12-17 — 0.3.0 conformance

The [Linux and macOS matrix](PLATFORMS.md) records 18 functional cases per route and an independent C caller. Linux x86-64, GCC portable on x86-64 and static AArch64 under QEMU all passed. macOS arm64 linked only. No timing claims follow from these checks. The weather source measured above is pinned at 5814824. The newer project version additionally rejects station names spanning line breaks. Its validation check runs only on insertion, after a failed key lookup. The archived control in apps/ continues to assume valid input.

## 2026-12-17 — #15 agent repair pilot

Four fresh authors corrected the same streaming digit counter. Both single-file 0.2.1 controls and both new multi-file solutions passed 13/13 held-out cases each on the first edited draft. The new projects passed their manifest tests. [Recorded commands](../bench/edit/attempts.json) show 2 and 4 calls for projects versus 4 and 6 for controls. Mean cumulative compiler process time was 285 versus 496 ms. Different test choices and help requests confound time comparisons.

The [cost proxy](../bench/edit/results.json) per success increased from 3,116 to 3,183.5 o200k_base and from 3,113 to 3,178.5 cl100k_base. The new project drafts each cost 55 o200k_base tokens versus 96 for each single-file draft. One project author read two references and reached 4,048 tokens. The other reached 2,319. This is a small loss on average despite fewer calls. [Method and exclusions](../bench/edit/README.md) include incomplete telemetry, whole-file charges and one task. No competitive or runtime conclusions.

## 2026-12-17 — #15 shorter repair instructions

Two more authors repeated the digit counter repair. [Packet hashes](../bench/edit/lean-freeze.jsonl) differ from the [prior project packets](../bench/edit/freeze.jsonl) at `aca06e3` only for the [skill card](../bench/edit/lean.md). Both [attempt logs](../bench/edit/lean-attempts.json) show the same three commands (`symbols`, `test`, `run`) and identical first edits. Each passed both manifest tests and 13/13 held-out cases. Each zero score belongs to the broken input seen during symbol lookup.

The [proxy per success](../bench/edit/lean-results.json) fell **80.8% on both encodings** against the earlier project means, from 3,183.5 / 3,178.5 to 610 / 611 tokens (o200k_base / cl100k_base). Each charged 455 / 455 for brief, card (289 / 289) and caller, 100 / 99 for commands and feedback, and 55 / 57 for the edited file. Most savings came from context. Mean calls held at three. Compiler subprocesses including executed programs totaled 277 and 273 ms. This [proxy](../bench/edit/README.md) assumes no extra reference reads in the new pair and omits reasoning and other tool traffic. Two identical solutions to one task give no estimate of retry costs.

## 2026-12-17 — #16 assembly cache and clean builds

The [harness](../bench/rebuild.py) timed 20 fresh processes per condition on Ryzen 9 7940HS logical CPU 0 with warm files. Time pairs give median / nearest-rank p95 in ms. Source writes and output verification were outside timing. The [first run](../bench/rebuild-first.json) and [rerun](../bench/rebuild.json) used different cache miss paths. The rerun compiled the preprocessed input already used for the cache key.

| Rollup build | First off | First on | Rerun off | Rerun on | Rerun off / on median |
|---|---:|---:|---:|---:|---:|
| Unchanged, hit | 132.805 / 136.821 | 87.929 / 92.838 | 130.201 / 144.640 | 86.570 / 97.341 | 1.504× |
| Caller edit, miss | 133.711 / 141.234 | 151.244 / 161.944 | 129.469 / 131.904 | 141.139 / 145.285 | 0.917× |
| Import edit, miss | 134.049 / 138.692 | 150.945 / 156.583 | 130.663 / 170.706 | 141.626 / 163.278 | 0.923× |

[Rollup](../examples/projects/rollup/) uses 54 / 54 source tokens across two files, excluding the manifest. After priming the cache, the harness alternated build order between pairs. All 60 pairs per session matched byte for byte and passed a count check. The lists of ELF hashes matched across sessions. The cache still checks, preprocesses and relinks. In the rerun it saved 33.5% on unchanged builds and cost 9.0% on caller edits and 8.4% on import edits. Import p95 fell despite the median loss. With 20 samples p95 is the second slowest observation. Session differences cannot isolate the cache change.

| Separate command | First | Rerun |
|---|---:|---:|
| Rollup `check`, invalid argument | 56.216 / 66.926 | 57.405 / 63.777 |
| Rollup `test --cache`, original source restored | 95.208 / 101.088 | 95.618 / 99.481 |
| Clean lines, RillASM | 131.663 / 139.217 | 131.843 / 141.059 |
| Clean lines, Rust | 128.645 / 136.466 | 128.968 / 138.892 |
| Clean lines, Go | 133.522 / 139.133 | 132.886 / 145.258 |

Single-file lines sources cost 33 / 33 (RillASM), 146 / 146 (Rust) and 116 / 115 (Go) before benchmark comments. Builds rotated order after one warm-up per compiler, with fresh paths, changed comments, direct optimized rustc and a warm private Go dependency cache. Every executable reported 73. Both sessions tied within 5%. Rerun Rust / RillASM and Go / RillASM medians were 0.978× and 1.008×. Peer edits, cold starts, larger projects and application runtime remain unmeasured here.

## 2026-12-17 — Kernel syntax and high multiply

The [source comparison](../bench/lanes/results.json) counts six u32 computations in one file. Token pairs use o200k_base / cl100k_base. The separate [blind trial](../bench/lanes/answers.json) gave two authors per form the same two creations and one ABI-preserving edit. All eight complete submissions passed on the first attempt.

| Form | Six-function file | Mean trial draft | Mean proxy per successful submission |
|---|---:|---:|---:|
| Scalar loops | 238 / 241 | — | — |
| Kernel | 93 / 94 | 56 / 56 | 298 / 299 |
| Dense ASCII | 74 / 75 | 47 / 46 | 289 / 288 |
| Positional | 54 / 53 | 40 / 37 | 277 / 272 |
| Grouped declarations | 61 / 60 | 38 / 35 | 273 / 268 |

The four kernel forms produced identical C headers and byte-identical assembly per route across baseline x86, portable, AArch64 under QEMU and both GCC and direct AVX2. On each route the [C caller](../bench/lanes/check.c) verified 18,576 kernel calls and as many loop calls on disjoint buffers, including repeats. [Assembly against `07ec6e3`](../bench/lanes/compat.json) matched for all 59 source and target pairs, including 32 across all 11 demos. Cross SDL was excluded.

Removing the last use of `b` drops it from the positional ABI. Both authors kept `b & 0`, producing [three distinct direct AVX2 outputs](../bench/lanes/before.json) across six drafts. After simplification all eight drafts matched per target. Grouped declarations retain unused inputs for restricted signatures. This follow-up reused the task after seeing the original results. The eight authors used one model and produced five distinct drafts. The [proxy](../bench/lanes/cost.json) counts instructions, starter and draft once each. It excludes reasoning and tool traffic. No retries occurred.

[Unsigned high multiply](../bench/lanes/product.json) passed 100,121 input pairs per native implementation and the same pairs for AArch64 `umulh` under QEMU. Each of 15 rounds on CPU 0 timed eight million chained calls including overhead. Median ns per call ± MAD was 2.327 ± 0.012 for split arithmetic (59 / 59 tokens), 1.719 ± 0.030 for `mulhi` (13 / 13) and 1.679 ± 0.037 for Rust (43 / 44 including ABI declarations). The new primitive cut median time by 26.1% and trailed Rust by 2.4%, within the tie band. No Go comparison, build timing or demo runtime measurements here.

## 2026-12-17 — #18 streaming heatmap

The [brief](../bench/heatmap/brief.txt) combined a new streaming byte counter with an edit to a supplied renderer. Each form had two authors per sample. All [ten first submissions](../bench/heatmap/answers.json) and [six follow-ups](../bench/heatmap/short-answers.json) passed 34 cases each against the [byte oracle](../bench/heatmap/study.py) on Linux x86-64. All 12 RillASM submissions also passed under AArch64 QEMU. The oracle checks output and exit status. It cannot establish bounded memory or preservation of the input buffer by itself.

Mean tokens per success use o200k_base / cl100k_base. The [first sample](../bench/heatmap/results.json) and [shorter card follow-up](../bench/heatmap/short-results.json) charge the brief, card, original renderer and both submitted files once each. No retries occurred. Reasoning and tool traffic are excluded. The follow-up reused a known task and omitted Rust and Go.

| Form | First source | First proxy | Follow-up source | Follow-up proxy |
|---|---:|---:|---:|---:|
| Plain RillASM | 114.5 / 114.5 | 471.5 / 470.5 | 147.5 / 147.5 | 414.5 / 414.5 |
| Dense ASCII | 99.5 / 99.5 | 476.5 / 475.5 | 157 / 157 | 417 / 416 |
| Dense Han | 103 / 102.5 | 480 / 482.5 | 102.5 / 101.5 | 362.5 / 361.5 |
| Rust | 274.5 / 275.5 | 512.5 / 514.5 | — | — |
| Go | 171 / 163.5 | 395 / 384.5 | — | — |

ASCII saved 15 source tokens over plain on each encoding in the first sample. The longer card added 20 tokens, leaving a five-token loss. Plain had the lowest RillASM proxy, 19.4% / 22.4% above Go. With shorter cards, both ASCII authors and one plain author wrote the 13 header bytes individually, increasing source cost. Both Han authors used a string. Two drafts per form on one task leave the effect of syntax unresolved.

[Native timings](../bench/heatmap/timing.json) cover only the first sample on Ryzen 9 7940HS CPU 0. Values are pooled median ± MAD in ms across six RillASM, two Rust and two Go submissions. Each had one warm-up, five shuffled builds with warm dependencies and nine shuffled fresh processes per input with warm file input and regular file output. Builds include source staging and dense expansion where applicable. Go may reuse packages.

| Language | Build | 8 MiB random | 8 MiB repeated X | 16,383 random bytes |
|---|---:|---:|---:|---:|
| RillASM | 136.37 ± 2.91 | 8.146 ± 0.564 | 9.854 ± 1.922 | 1.679 ± 0.110 |
| Rust | 141.22 ± 2.40 | 7.595 ± 0.509 | 23.168 ± 0.438 | 1.953 ± 0.137 |
| Go | 139.46 ± 8.54 | 7.442 ± 0.575 | 8.160 ± 1.624 | 2.447 ± 0.259 |

Build medians tied within 5%. RillASM took 7.3% longer than Rust and 9.5% longer than Go on 8 MiB random input. Repeated X took 57.5% less time than Rust and 20.8% more than Go, with high dispersion. The small input took 14.1% less time than Rust and 31.4% less than Go. Three distinct RillASM assembly hashes per target in the first sample reflect different renderer implementations. These timings mix implementation differences with process startup and I/O. No earlier RillASM or original application was timed.

## 2026-12-17 — #19 first set bit in a bitmap

The [userspace probe](../bench/bitmap/probe.py) passed the same 81,930 guarded cases per implementation on native Linux x86-64 and emulated AArch64. The [oracle](../bench/bitmap/check.c) scanned bit by bit for ten patterns at every length from 0 through 8,192 bits. With matched GCC options restricting register use, the two-argument scan matched the [C control](../bench/bitmap/control.c) byte for byte, 87 bytes on x86-64 and 80 on AArch64. This comparison covers only the scan function. The RillASM object also exports a three-argument function.

Both o200k_base and cl100k_base counted 51 tokens for [RillASM](../bench/bitmap/first.rill) plus 47 for its [C adapter](../bench/bitmap/entry.c), 98 versus 113 for C as written. The 13.3% saving covers authored source only. The default ARM build used vector registers, the generated C still includes hosted headers and a separate [population count](../bench/bitmap/weight.rill) needed an external helper on both targets. No kernel build, Linux implementation comparison, build or runtime timing, total agent cost, Rust or Go measurement was performed.

## 2026-12-17 — #20 checked indexed updates

Replacing a widened temporary and repeated indexing with `if h[x]<255:h[x]+=1` reduced [heatmap main](../examples/projects/heatmap/main.rill) from 55 to 46 tokens versus [submission 9, zero-based](../bench/heatmap/answers.json). Including the unchanged 56-token renderer, both o200k_base and cl100k_base fell from 111 to 102 tokens, down 8.1%. This was a manual edit to a known solution. Agent cost, build time, runtime and peer comparisons were not remeasured.

Original and edited programs emitted identical assembly within each target. The x86-64 and AArch64 assembly hashes also matched the frozen study. The edited project passed the same 34 byte-exact inputs on x86-64, portable, dispatch, AVX2, native and emulated AArch64, 204 runs including repeated machine code.

## 2026-12-17 — #21 checked big-endian reads and grayscale JPEG

The [baseline profile](../bench/jpeg/profile.json) placed 362 of 1,527 textured-image samples on the generated AC symbol test. Sampling identifies a region and does not isolate a single instruction's cost. The [updated decoder](../apps/gray.rill) reads ahead in 64-bit windows and tries a 13-bit prefix table before the full lookup. It retains the public C header and adds marker and table checks.

[Source counts](../bench/jpeg/tokens.json) in o200k_base / cl100k_base fell from 2,381 / 2,365 to 2,335 / 2,319 with just the endian read changes. Standalone peek fell from 91 to 52 on both with identical assembly on x86-64 and AArch64. The whole program's assembly changed. The complete optimized decoder grew to 2,600 / 2,584, up 219 tokens on each. Mechanical dense ASCII took 2,141 / 2,116 and Han took 2,177 / 2,159. No fresh author, full agent cost, Rust or Go measurement here.

[Wall time](../bench/jpeg/timing.json) in ms, median ± MAD across 15 shuffled fresh processes per case on Linux x86-64, Ryzen 9 7940HS CPU 0, GCC 16.2.1. Warm file input and regular file output include startup and I/O. All 750 timed outputs matched djpeg 3.2.1, including six historical fixtures and four new cases.

| Input | ed79f14 | Current | djpeg | Time change vs ed79f14 |
|---|---:|---:|---:|---:|
| Flat 50 | 2.998 ± 0.187 | 2.988 ± 0.097 | 2.706 ± 0.116 | −0.3% |
| Flat 90 | 2.910 ± 0.087 | 3.004 ± 0.111 | 2.722 ± 0.075 | +3.2% |
| Flat 98 | 2.988 ± 0.131 | 3.007 ± 0.118 | 2.765 ± 0.107 | +0.6% |
| Texture 50 | 10.997 ± 0.399 | 8.334 ± 0.115 | 6.331 ± 0.144 | −24.2% |
| Texture 90 | 11.992 ± 0.132 | 9.402 ± 0.147 | 7.566 ± 0.167 | −21.6% |
| Texture 98 | 12.114 ± 0.192 | 11.109 ± 0.120 | 8.355 ± 0.059 | −8.3% |
| Ramp | 5.902 ± 0.175 | 5.542 ± 0.131 | 3.533 ± 0.123 | −6.1% |
| Mixed | 12.411 ± 0.120 | 9.942 ± 0.162 | 6.991 ± 0.102 | −19.9% |
| Noise | 18.224 ± 0.165 | 13.363 ± 0.099 | 10.111 ± 0.113 | −26.7% |
| Tiny | 1.687 ± 0.018 | 1.702 ± 0.019 | 1.693 ± 0.023 | +0.9% |

The prefix table alone cut the noise median by 18.2% against the otherwise identical full lookup, but raised flat 90 by 5.8%. Noise p90 fell from 18.69 to 13.81 ms against ed79f14. Every current median still exceeded djpeg's, by 0.5% to 56.9%. Small differences and tails need replication. Median peak RSS on noise rose from 6,664 to 6,792 KiB versus 2,580 for djpeg, measured separately with piped output in three runs. Seven builds after warm-up rose from 415.57 ± 1.61 to 427.51 ± 6.10 ms (+2.9%). Linked .text grew from 8,826 to 9,396 bytes (+6.5%). No build or linked-size comparison with djpeg and no ARM hardware timings.

[Cross-target checks](../bench/jpeg/check.json) passed 1,410 strict pixel comparisons and 414 truncation rejections per target. Native AddressSanitizer and UndefinedBehaviorSanitizer matched all 1,410 images first with leak checking disabled and again with default leak detection outside the sandbox. Four wire-read routes (native and emulated, each normal and forced byte-wise) checked 423,226 full values each. The 82-test suite passed, the previous 59 assembly samples were unchanged on their original inputs and the target matrix reproduced [the recorded result](../bench/lanes/conformance.json).

## 2026-12-17 — #22 Skylark software rendering

The [profile](../bench/sky/profile.json) placed hills or ridge in 1,194 of 1,780 samples. [Skylark](../apps/skylark.rill) now visits one ridge layer at a time, reuses neighboring heights, copies only visible sky rows and uses checked rectangular fills. The loop control expands those fills while retaining the other changes.

Linux x86-64 on a Ryzen 9 7940HS, GCC 16.2.1, SDL 3.4.22. Each cell shows 643bb2f → current. Frame values are medians of per-process percentiles in µs over 15 shuffled runs of 1,200 headless frames. The ± values give MAD. Builds use seven runs after warm-up.

| Logical CPU | Frame p50 | Frame p99 | Whole run ms | Build ms |
|---|---:|---:|---:|---:|
| [0](../bench/sky/timing.json) | 68.29 ± 2.70 → 39.85 ± 3.32 | 110.39 → 73.98 | 104.82 → 66.42 | 560.82 → 554.38 |
| [2](../bench/sky/repeat.json) | 61.56 ± 1.66 → 34.43 ± 1.03 | 92.61 → 54.31 | 89.48 → 54.33 | 566.09 → 525.09 |

Frame p50 fell 41.7% and 44.1% respectively, including 18.3% and 21.7% against the loop control. The [first helper](../bench/sky/inline.json) cut p50 by 47.3% in its own run but raised build time by 29.2%. Final linked .text grew 14,723 → 15,075 bytes. Median peak RSS across three runs stayed within 56 KiB of baseline. Launch through snapshot output fell 3.45 → 3.29 ms and 2.82 → 2.67 ms. No physical display latency, native ARM timings, Rust or Go comparison.

[Authored tokens](../bench/sky/tokens.json) fell 3,584 → 3,395 on o200k_base and 3,593 → 3,406 on cl100k_base. Decimal literals alone saved 149 and 147 with identical assembly. Compact source saved only three on each. Dense Han grew three on o200k_base. No full agent cost measured.

[Verification](../bench/sky/check.json) covered all 256 glyphs, 1,023 terrain and 1,023 scene comparisons, 51 independent terrain checks and 672 scripted gameplay frames on native x86-64 and emulated AArch64 with SDL calls substituted. SDL dummy mode and the original 360-frame replay passed separately. Replacing only the benchmark timing print with framebuffer output in separate builds yielded identical bytes across all three stages for all 1,200 frames.

## 2026-12-17 — #23 weather aggregation

The [weather app](../apps/weather.rill) now buffers output, hashes the middle of long names and validates UTF-8 and line boundaries on insertion. Most [profile samples](../bench/stations/profile.json) lacked symbols. The [staged controls](../bench/stations/run.py) give stronger evidence. On CPU 6, buffering alone cut the previous record implementation from 47.98 to 15.52 ms on the historical input. Adding full-key hashing and validation brought shared-endpoint names from 37.80 to 2.80 ms but raised mixed Unicode time from 18.84 to 21.79 ms.

Linux x86-64, Ryzen 9 7940HS, GCC 16.2.1. Each cell gives [41d009a](../bench/stations/baseline.rill) → current in ms, median ± MAD of 11 shuffled fresh processes after warm-up with regular file I/O. [CPU 2](../bench/stations/timing.json) overlapped Java on another core. [CPU 6](../bench/stations/repeat.json) repeated without that load.

| Input | CPU 2 | CPU 6 | Speedup on CPUs 2 / 6 |
|---|---:|---:|---:|
| Historical, 1M rows | 49.930 ± 0.217 → 16.676 ± 0.148 | 47.680 ± 0.325 → 15.799 ± 0.224 | 2.99× / 3.02× |
| Short names, 1M | 16.357 ± 0.150 → 13.287 ± 0.067 | 15.530 ± 0.140 → 12.541 ± 0.167 | 1.23× / 1.24× |
| Same ends, 30k | 50.412 ± 0.223 → 2.891 ± 0.120 | 49.028 ± 0.131 → 2.807 ± 0.078 | 17.44× / 17.46× |
| Mixed Unicode, 800k | 29.682 ± 0.153 → 22.431 ± 0.126 | 28.535 ± 0.183 → 21.602 ± 0.169 | 1.32× / 1.32× |
| 100-byte names, 25k | 32.936 ± 0.100 → 3.246 ± 0.072 | 31.710 ± 0.132 → 2.864 ± 0.101 | 10.15× / 11.07× |

Seven clean builds after warm-up rose from 260.61 ± 13.38 to 296.74 ± 22.29 ms on CPU 2 (+13.9%) and 227.73 ± 0.24 to 255.04 ± 0.58 ms on CPU 6 (+12.0%). Linked .text grew 5,362 → 6,763 bytes (+26.1%). Peak RSS changed by −128 to +148 KiB across paired cases, one separate sample each.

The [billion-row run](../bench/stations/billion.json) used one 13.80 GB file and matching output hashes across five programs. Portable RillASM took 14.443 s vs 15.034 s for the previous app and 15.297 s for its [record variant](../bench/stations/records.rill). That was 7.19× the throughput of baseline Java (103.790 s) but 7.0% more time than optimized Java gonix (13.497 s). One fixed-order sample each on CPU 4 of a shared host, including JVM startup. No spread estimate or matched Rust and Go runs.

[Authored tokens](../bench/stations/tokens.json) grew 1,141 → 1,162 on o200k_base and 1,134 → 1,156 on cl100k_base. Compact, dense ASCII and Han versions took 1,099 / 1,096, 912 / 901 and 928 / 921 respectively, with identical assembly per target. These are source counts only.

All 660 timed outputs across six stages matched the [oracle](../bench/stations/check.json). On each of native x86-64 and emulated AArch64, both updated programs together passed 456 valid cases and rejected 44 malformed inputs. The reader passed 121 cases over 13,124,306 bytes and the UTF-8 validator matched Python on 1,365,233 inputs per target.

## 2026-12-17 — #24 blind development and maintenance

The [frozen trial](../bench/ten/README.md) at 88cd4d8 used 18 fresh contexts, three per group. All [171 first submissions](../bench/ten/answers.json) passed three public cases, 17 hidden cases and a 2 MiB input each on x86-64. The 90 current RillASM submissions also passed under AArch64 emulation. The [reference spellings](../bench/ten/freeze.json) produced identical assembly per target. The five current groups each solved 30/30, clearing the 27/30 threshold. With no rejected drafts, this trial tells us little about recovery from compiler errors.

[Token counts](../bench/ten/metrics.json) charge the packet once per author plus each draft and feedback. Source totals cover 30 solutions each. The two proxy columns give tokens per correct solution. Relative figures divide each peer by the named RillASM variant, Rust first and Go second. Values above one favor RillASM. Timing columns use geometric means of ten task ratios.

| Format | o200k source | o200k proxy | cl100k proxy | o200k peer ratios | Build ratios | Runtime ratios |
|---|---:|---:|---:|---:|---:|---:|
| Plain | 1,589 | 219.57 | 220.43 | 0.967 / 0.908 | 0.959 / 1.084 | 1.011 / 1.794 |
| ASCII | 1,369 | 213.03 | 212.93 | 0.997 / 0.936 | 0.959 / 1.084 | 1.005 / 1.782 |
| Han | 1,400 | 214.67 | 215.10 | 0.989 / 0.929 | 0.959 / 1.084 | 1.013 / 1.797 |
| Rust | 2,012 | 212.37 | 211.07 | — | — | — |
| Go | 1,819 | 199.43 | 198.87 | — | — | — |

ASCII used 32.0% fewer source tokens than Rust and 24.7% fewer than Go. Including the longer packet left it 0.3% above Rust and 6.8% above Go. The 25% proxy saving and 100× ambitions remain unmet. Whole-author resampling gave overlapping o200k ranges for ASCII (212.8–213.4) and Rust (210.7–213.5). Three contexts per group, one model family, fixed tasks and repeated code limit inference. The proxy excludes orchestration, reasoning and cache telemetry.

[Native timings](../bench/ten/timing.json) used Linux, Ryzen 9 7940HS CPU 6, GCC 16.2.1, rustc 1.100.1 -O and Go 1.27.5. Each task compares the median across authors of three timed builds and seven timed runs per author after warm-up. Warm dependencies and possible Go cache reuse affect builds. Runs include startup, regular-file I/O and supplied callers. Plain built faster than Rust on tasks 4, 9 and 10 and faster than Go on eight tasks, losing 7 and 10. Plain ran faster than Rust on 3, 5, 6, 8, 9 and 10 and faster than Go on all ten. Its largest runtime advantage over both was the module transform on 6 (1.14× and 2.94×). Rust won grayscale repair on 7 (3.47 vs 3.83 ms). Median task peak RSS was 3,720 KiB for plain, 4,336 for Rust and 6,592 for Go, one separate sample per author and task. Rust used less on 10.

On the seven tasks supported by 0.2.1, all 21 historical submissions passed. Current plain used 1,097 source tokens versus 1,110 previously. Its packet included three additional tasks. The historical/current geometric ratios were 0.959 for builds and 1.000 for runtime. Task 4 build time rose 5.4% and task 7 runtime rose 7.0%. Different submitted programs and one timing session prevent attributing those changes to the compiler alone.

The [identical-source rerun](../bench/ten/repeat.json) matched all 21 linked .text hashes across the two compilers. Grayscale runtime changed by −0.6% and all task medians stayed within 4%. Clean builds took 3.7–5.005% longer on current, with the largest cost on task 4. Carry this measured compiler overhead forward.

## 2026-12-17 — #25 compiler startup (ADR-0020)

The [paired build run](../bench/startup/build.json) reused the [ten-task submissions](../bench/ten/answers.json) on Linux x86-64 CPU 6. Geometric means of task medians were **92.21 ms** for plain RillASM, 110.46 ms for `16b0eba` (1.198×), 107.62 ms for optimized Rust (1.167×) and 121.41 ms for Go (1.317×). RillASM led on all ten medians. Under the ledger’s 5% band it won eight against Rust and tied on 6 and 8. The [earlier trial](../bench/ten/timing.json) measured 0.959× and 1.084× against Rust and Go in a separate session.

[Four timed rounds after warm-up](../bench/startup/run.py) yielded 480 shuffled builds across three authors per group, including source staging with warm dependencies and possible Go cache reuse. All 600 executables passed the large cases. All 30 RillASM pairs matched byte for byte. This measures a 16.5% build-time reduction against the paired control. Source costs stayed fixed and application runtime was unmeasured.

[Single-shot CLI medians](../bench/startup/check.json) on CPU 2 fell from 52.66 to 31.45 ms for the streaming check, 52.64 to 32.91 ms for invalid input, 56.15 to 35.33 ms for records and 98.53 to 79.38 ms for the streaming build (historical 94.37 ms). The [harness](../bench/startup/check.py) checked diagnostics and binaries across 15 timed processes per variant after warm-up.

## 2026-12-17 — #26 shared storage checks (ADR-0021)

The [guarded C caller](../bench/storage/check.c) passed **28,896 calls per compiler** for the same four functions on the storage revision and `9aba5b1`. The [reports](../bench/storage/results.json) matched byte for byte, including the header and eight assembly hashes. Each route tested lengths 0–257, coincident, partially overlapping and disjoint inputs, and separate outputs. Four GCC configurations included emulated AArch64. Direct AVX2 used unroll factors 1, 2, 4 and 8 with GCC wrappers. The [current](../bench/startup/compat.json) and [archived](../bench/lanes/compat.json) assembly controls also matched all 66 and 59 entries respectively.

[Fresh CLI medians](../bench/storage/check.json) on Ryzen 9 7940HS CPU 2 rose from 31.39 to 31.76 ms for the streaming check, 33.47 to 33.63 ms for invalid input, 35.39 to 35.99 ms for weather and 79.74 to 80.66 ms for the streaming build. All four rose by 0.5–1.7% in one shuffled session of 15 timed samples per variant after warm-up. Current median absolute deviations ranged from 0.11 to 0.69 ms. Diagnostics and the executable matched. Application sources stayed fixed. Runtime, agent cost and Rust or Go comparisons were outside this retest.

The [seeded stress run](../bench/storage/stress.json) passed all 95,000 calls, including 70,832 direct calls and 24,168 GCC calls. Larger unroll factors increased fallback frequency.

## 2026-12-17 — #27 shared input position (ADR-0022)

The [byte-sum benchmark](../bench/streams/sum.rill) used identical source with `93d63a9` and the shared input queue. On 16 MiB, [median runtime](../bench/streams/results.json) fell from **48.360 to 8.603 ms (5.62×)**, with median absolute deviations of 0.225 and 0.173 ms. On 8,193 bytes the medians were 1.592 and 1.553 ms (deviations 0.061 and 0.038 ms), within the 5% tie band. Linked .text grew from 431 to 646 bytes.

The [replay](../bench/streams/replay.py) timed 15 shuffled fresh processes per version and size after warm-up on Linux x86-64, Ryzen 9 7940HS CPU 6, GCC 16.2.1, with warm regular files and no fsync. Every result matched Python’s byte sum. [Separate tests](../tests/test_streams.py) covered source changes, mixed readers and early loop exits on native x86-64 and emulated AArch64. All 66 current and 59 archived assembly controls matched. This measures byte-at-a-time input only. No timing for mixed readers, build costs, agent cost or peer languages was collected here.

## 2026-12-17 — #28 optional graphics dependencies (ADR-0023)

Ordinary functions named foo_rl_window and foo_SDL_bar previously failed ARM builds with different diagnostics. The [regression program](../tests/test_dependencies.py) now prints the expected bytes on native x86-64 and emulated ARM. The [Skylark replay](../bench/sky/check.json) matched all 622,080,000 benchmark raster bytes by digest on x86-64. Headless gameplay matched 672 frames on each Linux CPU. SDL dummy mode also passed on x86-64. All 125 current and archived assembly comparisons and the ten-task results matched. No application source changes, new authoring costs or timing claims.

## 2026-12-17 — #29 blind Skylark reconstruction (ADR-0024)

Both fresh contexts [submitted once](../bench/rebuild/answers.json) and [passed](../bench/rebuild/results.json) with the eb2777f package under [protocol 807748c](../bench/rebuild/README.md). Each matched the snapshot, SDL dummy run, 360 video frames, 1,200 benchmark frames, C interface and 64 extra scenes. The simulated display matched 1,008 interactive frames per author on each of native x86-64 and emulated AArch64. Physical display latency and repair cost remain untested.

| [Measurements](../bench/rebuild/timing.json) | Shipped game | Author one | Author two |
|---|---:|---:|---:|
| Source tokens, o200k_base | 3,395 | 3,016 | 2,978 |
| Clean build, ms | 465.27 | 494.49 | 498.77 |
| Linked .text, bytes | 15,075 | 14,835 | 14,499 |
| Process time for 1,200 frames, ms (MAD) | 52.69 (0.26) | 69.61 (0.59) | 62.97 (0.32) |
| Mean frame time, µs | 34.39 | 47.88 | 42.36 |
| Frame p95 / p99, µs | 39.04 / 46.26 | 53.27 / 60.32 | 48.57 / 55.92 |

Medians on Ryzen 9 7940HS CPU 6 with GCC 16.2.1, seven shuffled builds and 15 timed runs after warm-up. Median peak RSS was 4,104 KiB for all three over three launches each. The two drafts used 11.2% and 12.3% fewer source tokens but took 6.3% and 7.2% longer to build, 32.1% and 19.5% longer per process and 39.2% and 23.2% longer per mean frame. Keep the shipped renderer.

The [visible proxy](../bench/rebuild/metrics.json) averaged 11,374 o200k_base tokens per correct game and 11,371.5 on cl100k_base. Both loaded all three references, costing 5,641 o200k_base tokens each beyond the 2,510-token brief and entry skill. Try shorter task-specific guidance. The proxy excludes private work, orchestration, caching and billing telemetry. Two contexts in one model family with a detailed specification cannot establish general transfer or savings over the original authoring session. No Rust or Go comparison was run here.

## 2026-12-17 — #30 short graphics guide (ADR-0024)

Both fresh authors [passed the frozen checks](../bench/guide/results.json) on their first draft. Both also loaded the application and contract references. One loaded the full language reference too. Source fell to 2,938 and 2,920 o200k_base tokens. The [visible cost per passing game](../bench/guide/metrics.json) fell from 11,374 to 11,013 on o200k_base (3.17%) and from 11,371.5 to 11,016 on cl100k_base (3.13%). Both missed the 25% target.

The [extra scripted test](../bench/guide/testmode.json) exposed a source error on both x86-64 and emulated AArch64. During `--test`, author one discarded live keys outside the forced thrust frames. The original, both prior authors and author two passed. A separate one-line manual repair passed both suites. Excluding that repair, strict success was **1/2** and the proxy rose to 22,026 and 22,032 tokens per correct game respectively. Actual model usage remains unknown.

The [first run](../bench/guide/timing.json) and [repeat](../bench/guide/repeat.json) each compared both author pairs on Ryzen 9 7940HS CPU 6 with GCC 16.2.1. Each program had seven shuffled builds and 15 timed processes after warm-up. Medians across the two author medians include the unrepaired draft. Compared with the prior pair, the guide pair took 5.8% and 6.0% longer to build, 17.1% and 17.6% longer per 1,200-frame process, and 20.7% and 21.0% longer per mean frame. Mean frame times in the repeat were 55.87 µs with the guide, 46.16 µs for the prior pair and 35.29 µs for the shipped game. Different implementations on one known task cannot isolate a documentation effect. Keep the existing skill route. No Rust or Go comparison was run.

## 2026-12-17 — #31 CLI diagnostics and schemas (ADR-0025)

The [CLI checks](../tests/test_cli.py) cover 22 invalid option combinations. They now return exit 2 with `E_USAGE` and file `<cli>` before reading source. Replayed the [schema checks](../tools/check_schemas.cjs) including both tuning reports. All 66 [assembly comparisons](../bench/startup/compat.py) matched 1675ee8 byte for byte across 22 x86-64, 22 dispatch, 21 AArch64 and one AVX2 build.

| [Invocation](../bench/contract/check.json) | 0.2.1 c52d113 | 1675ee8 | Revised |
|---|---:|---:|---:|
| Stream check | 48.96 (0.37) | 32.10 (0.33) | 32.35 (0.24) |
| Invalid stream source, JSON | — | 33.78 (0.19) | 34.03 (0.15) |
| Weather check, JSON | — | 36.17 (0.07) | 36.51 (0.29) |
| Stream build | 95.37 (0.32) | 81.53 (0.32) | 81.31 (0.50) |

Median milliseconds (MAD), 15 shuffled fresh processes per cell after warm-up, no assembly cache, Ryzen 9 7940HS CPU 2 and GCC 16.2.1. All three checks took 0.7–1.0% longer than 1675ee8. The 0.3% build improvement reversed on independent replay, so there is no clear build speed change. The stream executable matched both controls exactly. These runs measured compiler latency only. Application runtime, token costs and Rust or Go comparisons remain unmeasured here.

## 2026-12-17 — #32 scalar width inference (ADR-0026)

The [tone curve](../bench/contract/tone.rill) now compacts from 71 to 63 source tokens on both o200k_base and cl100k_base, a reduction of 11.3%. Four local f32 annotations became redundant. Compiler 71198c5 needed all four for its compact output and rejected the shorter source with `E_MISMATCH`. The [comparison](../bench/contract/tone.py) verified identical C headers and byte-identical assembly per target for the old explicit form and both new forms.

The [replay](../bench/contract/tone.json) matched the independent binary32 oracle on 65,546 inputs each on native x86-64 and emulated AArch64. One binary per target exercised the shared assembly through a C caller. This measures mechanical compression on one function. Build time, runtime, total agent cost and Rust or Go comparisons remain unmeasured here.

The separate [CLI probe](../bench/contract/inference-check.json) measured the same streaming and weather sources as #31 against 71198c5. The stream build went from 80.62 ms (MAD 0.56) to 80.50 ms (MAD 0.41). Check medians moved by −0.40% to +0.24%. Same host, CPU, samples and method as #31. The [compatibility grid](../bench/contract/differential.json) retained matching output for 230 changed lowerings on both tested CPUs, with 592 new acceptances and 18 newly rejected mixed-width conditional tests.

## 2026-12-17 — #33 successive repairs (ADR-0027)

All [15 fresh authors](../bench/repair/answers.json) fixed the supplied type error and then implemented gain with carry on their first edit per stage. The [replay](../bench/repair/scores.json) passed 840 native x86-64 checks across all forms and 504 emulated AArch64 checks for RillASM. The [frozen controls](../bench/repair/freeze.json) agreed on assembly across RillASM spellings within each stage and target.

| Form | Final function tokens¹ | Tokens per correct pair¹ | Clean build, ms | Unchanged rebuild, ms | 3 MiB process, ms |
|---|---:|---:|---:|---:|---:|
| Plain | 102 | 751.00 | 108.92 / 108.04 | 109.05 / 109.26 | 8.75 / 8.81 |
| ASCII | 90 | 735.00 | 108.45 / 108.21 | 108.10 / 108.50 | 8.93 / 8.81 |
| Han | 90 | 748.67 | 109.36 / 108.03 | 108.69 / 108.21 | 8.80 / 8.74 |
| Rust | 102 | 705.00 | 121.79 / 122.21 | 122.26 / 122.56 | 9.34 / 9.26 |
| Go | 86 | 653.33 | 116.56 / 115.11 | 103.73 / 102.54 | 10.29 / 10.21 |

¹ [o200k_base](../bench/repair/metrics.json), median final source and mean visible cost including instructions, starter, edits and feedback. ASCII saved 2.1% over plain but cost 4.3% more than Rust and 12.5% more than Go. On cl100k_base the saving was 1.9%. Private work, orchestration, caching and billing remain unknown. One task, three contexts per form and one model family limit transfer.

[First run](../bench/repair/timing.json) / [repeat](../bench/repair/repeat.json) with compiler 5909303, Ryzen 9 7940HS CPU 6, GCC 16.2.1, Rust 1.100.1 and Go 1.27.5. Medians across author medians from five shuffled builds and eleven fresh processes after warm-up, including caller and file I/O in runtime. Rust took 1.12× / 1.13× as long to build cleanly as plain and 1.07× / 1.05× as long to run. Go took 1.07× / 1.07× and 1.18× / 1.16× respectively. Plain took 5.1% / 6.6% longer on unchanged rebuilds where Go could reuse its main package. RillASM's optional cache was off.

## 2026-12-17 — #34 RillASM 0.5.0 compatibility baseline (ADR-0028)

The [single-file comparison](../bench/surface/results.json) covered seven forms of eleven demos and five examples. All six alternatives matched the original C header for each file and its assembly and backend choices across 100 program and route combinations. That gives 96 header comparisons and 600 assembly comparisons. The [revision check](../bench/surface/compat.json) also matched 66 assembly outputs against 7d5dfd8, including project files.

| Complete source | Authored | Compact | Dense ASCII, short names | Han, short names |
|---|---:|---:|---:|---:|
| Demos, o200k_base | 14,153 | 13,330 | 11,340 | 11,503 |
| Demos, cl100k_base | 14,147 | 13,317 | 11,271 | 11,471 |
| Examples, o200k_base | 527 | 433 | 367 | 371 |
| Examples, cl100k_base | 526 | 436 | 364 | 370 |

Short ASCII saved 14.9% and 15.4% over compact demo source. The [repair trial](../bench/repair/metrics.json) saved only 2.1% and 1.9% over plain on its visible cost proxy. Keep ordinary source as the compatibility baseline. Multi-file packing, full agent cost and transfer across model families remain open.

All 116 tests passed. The [matrix](../bench/surface/conformance.json) passed 18 cases and a C caller per Linux route on native x86-64, host portable and emulated AArch64. macOS arm64 linked only. The [Skylark replay](../bench/sky/check.json) and [userspace bitmap probe](../bench/bitmap/results.json) reproduced their saved results.

[Compiler timing](../bench/surface/check.json) used 15 shuffled samples per cell after warm-up on Ryzen 9 7940HS CPU 2, GCC 16.2.1, without assembly caching. Stream build medians were 93.75 ms (MAD 0.42) at c52d113, 81.13 (0.87) at 7d5dfd8 and 80.89 (0.20) at 0.5.0 with identical executables. Stream check time fell 33.8% from c52d113. All three check medians moved within 0.4% of 7d5dfd8. No new application runtime, Rust or Go measurements in this comparison.

## 2026-12-17 — #35 Standalone RillASM 0.5.0 distribution (ADR-0029)

Two builds of 9fe4665 produced [the same 317,440-byte tar](../bench/releases/0.5.0.json). All 62 payload files matched the pinned Git blobs. Both archives contained only those files and the manifest, with identical modes, owners and timestamps. The relocated installation exposed the imported signature after E_ARITY, passed all three repaired project cases and logged cache miss, hit and miss after a dependency edit. The [0.5 matrix](../bench/surface/conformance.json) reproduced exactly. Each Linux route passed 18 fixtures and its C caller, including emulated AArch64. macOS arm64 linked only.

Adding Python's `-E` flag to the skill increased its complete entry text from 289 to 291 tokens on both o200k_base and cl100k_base. [Launcher timing](../bench/releases/launcher.json) compared 968b434 with 9fe4665 on Ryzen 9 7940HS CPU 2 and GCC 16.2.1 using 15 shuffled samples per cell after warm-up with caching disabled. Stream build time moved from 81.17 ms (MAD 0.31) to 80.87 (0.57). The weather check rose 1.2% from 36.10 (0.29) to 36.54 (0.18). No new application runtime, total agent cost or peer measurements. Reproducibility covers the source distribution. Native binaries depend on the target and toolchain.

## 2026-12-17 — #36 RillASM 0.9.0 compatibility candidate (ADR-0030)

The [migration check](../bench/candidate/migration.json) preserved exact C headers, function names and kernel classifications across 16 entries from c52d113 and 22 from 232c2d0. That covers 67 and 82 function declarations respectively, including repeated dependencies. Execution of those historical sources remains a separate check. The new [C caller](../examples/abi/caller.c) passed on native x86-64 and emulated AArch64. It checked borrowed text identity, signed conversion, guarded byte mutation, overlapping read-only inputs and wrapping arithmetic. The [candidate matrix](../bench/candidate/conformance.json) matched 0.5.0 apart from the version.

| Complete text | o200k_base | cl100k_base |
|---|---:|---:|
| Skill entry, 5777861 → candidate | 291 → 292 | 291 → 292 |
| Three-symbol JSON, 5777861 → candidate | 130 → 155 | 127 → 149 |
| New optional signature reference | 743 | 741 |

Count each complete UTF-8 file or response including its final newline. With `rill symbols - < examples/abi/library.rill`, the only added data was the explicit argument order for each of three functions. This costs 25 and 22 tokens respectively and preserves call order through JSON key sorting. The [signature reference](../skills/rillasm/references/signatures.txt) contains 73 intrinsic call forms plus language forms. No total agent cost or success-rate comparison was made.

[CLI timings](../bench/candidate/check.json) used 15 shuffled samples per cell after warm-up on Ryzen 9 7940HS CPU 2 and GCC 16.2.1 with caching off. Stream build time rose 0.5% from 80.94 ms (MAD 0.63) to 81.34 (0.48). All three check medians moved within 1%. No new application runtime or peer measurements.

The [0.9.0 distribution](../bench/releases/0.9.0.json) at 821bf8d is 327,680 bytes, up 10,240 from the 0.5.0 tar. Four new files add the compatibility policy, signature list and C example pair. Both archives built from 821bf8d matched. The installed matrix reproduced the candidate results. All four damaged extractions failed inspection.

## 2026-12-17 — #37 Independent 0.9.0 replay (ADR-0031)

All [three fresh authors](../bench/replay/answers.json) used three of eight allowed compiler calls, obtained the supplied E_ARITY error, looked up the imported signature and passed on their first edit. [Replay](../bench/replay/scores.json) passed 384 checks across six public and 26 hidden inputs per author on x86-64, portable, dispatch and emulated AArch64. The [chunk-reset control](../bench/replay/freeze.json) passed every public example but failed 18 hidden cases per route. All three drafts used the same algorithm and produced identical assembly per route.

The [visible proxy](../bench/replay/cost.json) averaged 856.67 o200k_base and 856.00 cl100k_base tokens per correct repair. Median submitted source was 71 and 73 tokens respectively. Median time from opening the packet to passing the project tests was 8.16 s (7.90–8.37). One starter, one model family and instruction-based isolation limit transfer. Shell syntax, assigned paths, orchestration, private work, cache and billing telemetry are excluded. Standalone builds, runtime and peer costs were unmeasured.

The [historical replay](../bench/replay/history.json) with compiler 821bf8d passed 84 non-graphical process checks on c52d113 sources, 114 on 232c2d0 and 114 on the package, including repeated fixtures across six Linux routes. The separate [C caller](../bench/replay/caller.c) exercised seven functions on eleven configurations per revision, including forced AVX2 at four unroll widths. All three Skylark versions retained the snapshot, 360-frame video and 672-frame interactive digests. The interactive test substituted display calls on x86-64 and emulated AArch64. Native SDL used the dummy driver. [Additional probes](../bench/replay/probes.json) matched 45,056 map and reduction pairs across eleven configurations, matched vector and aliased record outputs on six routes and rejected eleven invalid binding or scope cases.

**Historical edit latency (ADR-0027).** On 5909303, the [first run](../bench/repair/timing.json) and [repeat](../bench/repair/repeat.json) measured plain RillASM second-stage builds at 108.05 / 108.22 ms. Rust took 1.130× / 1.130× as long and Go 1.075× / 1.066×. Go won unchanged rebuilds at 0.951× / 0.939×. Ratios divide peer time by plain time, using the median of three author medians from five measured builds each. Go could reuse its unchanged main package and RillASM's optional cache was off.

## 2026-12-17 — #38 RillASM 1.0.0 (ADR-0032)

Two builds of 097c186 produced [identical 327,680-byte archives](../bench/releases/1.0.0.json). All 67 payload files matched Git. The relocated installation passed three project tests after repair, recorded cache miss, hit and miss after an edit and rejected four altered extractions. All [124 regressions](../bench/stable/suite.txt) passed. The [matrix](../bench/stable/conformance.json) retained 18 fixtures and a C caller per Linux route on native x86-64, host portable and emulated AArch64. macOS arm64 linked only.

The [release replay](../bench/stable/receipt.json) reproduced the candidate audit after version and commit substitutions. The three original repair drafts again passed 384 checks. The 312 historical and current process checks passed, Skylark retained its snapshot, video and interactive digests, and the probes matched 45,056 paired computations and rejected all eleven invalid cases. This reuses the 0.9 authors. The [source comparison](../bench/surface/results.json) reproduced equal assembly for seven spellings on 100 program and route combinations, plus [66 comparisons](../bench/surface/compat.json) against the candidate.

The [original ten-task study](../bench/ten/metrics.json) counted 1,589 plain RillASM, 2,012 Rust and 1,819 Go o200k_base source tokens over 30 correct submissions each. With briefs and feedback, visible tokens per correct solution were 219.57, 212.37 and 199.43 respectively. Even experimental ASCII at 213.03 and Han at 214.67 trailed both peers. Those historical proxies omit private work and cache telemetry. No new authoring cost was measured.

The [native rerun](../bench/stable/ten.json) used Linux x86-64 on Ryzen 9 7940HS CPU 6, GCC 16.2.1, rustc 1.100.1 -O and Go 1.27.5. All 171 saved programs matched the 2 MiB speed fixtures. After warm-up, take each author's median of three fresh-directory builds and seven runs, then the median across three authors per group. Builds include staging and linking with warm dependencies and possible Go cache reuse. Runs include startup, callers and file I/O. Ratios divide peer time by plain 1.0 time. The table gives geometric means and task ranges. Values above one favor 1.0.

| Peer | Tasks | Build ratio | Runtime ratio | Tasks where peer ran faster |
|---|---:|---:|---:|---|
| Rust | 10 | 1.148 (1.007–1.423) | 1.002 (0.897–1.137) | 1, 2, 4, 5, 7 |
| Go | 10 | 1.299 (1.132–1.521) | 1.774 (1.162–2.898) | None |
| RillASM 0.2.1 | 7 | 1.151 (1.135–1.167) | 1.007 (0.978–1.046) | 1, 4, 7 |

Rust runtime was effectively tied overall. Rust won the checksum at 3.82 ms versus 4.25 ms. Plain won the module transformation at 3.17 ms versus 3.60 ms for Rust and 9.18 ms for Go. Median task peak RSS was 3,720 KiB for plain, 4,328 for Rust and 6,592 for Go, using one extra run per author and task. Rust used less on task 10. Author implementations differ across groups, including the seven historical tasks. One machine, one fixture per task and one timing session limit inference. The 100× goals remain unmet.

[Repair](../bench/stable/timing.json) and [repeat](../bench/stable/repeat.json) reused the two edits from #33 on the same host. For each phase, take the median across three authors of five measured builds each. Use eleven measured runs per author for the 3 MiB execution. Ratios divide peer time by plain 1.0 time. Both sessions used warm dependencies with optional RillASM caching off. Go could reuse its unchanged main package.

| Phase | Plain ms, first / second | Rust ratio | Go ratio |
|---|---:|---:|---:|
| Diagnostic | 35.00 / 35.09 | 1.048 / 1.039 | 1.186 / 1.180 |
| Repair | 107.40 / 107.69 | 1.145 / 1.133 | 1.089 / 1.092 |
| Next edit | 109.27 / 108.28 | 1.138 / 1.137 | 1.076 / 1.086 |
| Unchanged | 109.33 / 108.76 | 1.138 / 1.137 | 0.949 / 0.948 |
| Fresh | 109.87 / 109.16 | 1.120 / 1.133 | 1.073 / 1.072 |
| Runtime | 8.77 / 8.95 | 1.063 / 1.037 | 1.180 / 1.147 |

Plain runtime median absolute deviations across individual authors ranged from 0.042 to 0.174 ms. Go rebuilt unchanged programs faster in both sessions. Across the ten tasks, visible token ratios were 0.967× Rust and 0.908× Go. Source-only ratios were 1.266× and 1.145×. Distinguish fewer source tokens from fewer tokens per correct solution.

The packaged [bitmap scan](../bench/bitmap/README.md) reproduced the userspace results on both targets, including the 81,930 guarded cases per implementation and byte-identical scan bodies against the C control. The default ARM vector registers and external population-count helper remain obstacles. No kernel execution or speed measurement.

## 2026-12-17 — #39 First public distribution (ADR-0033)

The [RillASM 1.0.1 release](https://github.com/micksoudant/rillasm/releases/tag/v1.0.1) credits Mick Soudant. Both builds from edb56d8 and the anonymous download matched the [release receipt](../bench/releases/1.0.1.json). The 368,640-byte tar contains 75 payload files plus the manifest. The standalone skill carries exact copies of the Apache 2.0 license and attribution notice.

All 125 tests passed. The 66 assembly comparisons matched 1.0.0. Native x86-64, host portable and emulated AArch64 each passed 18 fixtures and a C caller. macOS arm64 linked only. The compiler changes only its version labels. No new token, build or runtime measurements were collected.

## 2026-12-17 — #41 Agent efficiency baseline (ADR-0035)

The [1.0.1 package](../bench/releases/1.0.1.json) at edb56d8 reproduced all 384 checks on the [three archived streaming repairs](../bench/replay/answers.json). The [replay breakdown](../bench/efficiency/baseline.json) totals 2,570 o200k_base tokens across three correct solutions, or 856.67 each (856.00 on cl100k_base). Each opening response cost 473 tokens including the 292-token skill. The diagnostic, signature and test responses cost 73, 65 and 17. Instructions and commands added 157. Submitted source averaged 71.67. This replay used the original drafts without recruiting new authors.

Historical visible o200k_base tokens per correct solution follow. The final column is 70% of the lower peer cost, calculated before rounding. Each study has its own protocol and denominator.

| Study | Correct per language | Ordinary RillASM | Rust | Go | 30% target vs both |
|---|---:|---:|---:|---:|---:|
| [Ten tasks](../bench/ten/metrics.json) | 30/30 | 219.57 | 212.37 | 199.43 | 139.60 |
| [Two successive edits](../bench/repair/metrics.json) | 3/3 pairs | 751.00 | 705.00 | 653.33 | 457.33 |

The ten-task RillASM total was 4,878 packet tokens, 1,589 source and 120 feedback. The packet alone exceeded both 30% budgets of 4,459 whole tokens against Rust and 4,188 against Go. For each edit pair, instructions, packet, second brief and commands alone cost 486 tokens. Shortening code alone cannot meet both targets with those inputs fixed. Count all attempts and requested references on fresh tasks. These proxies omit private work, orchestration and cache telemetry.

The [1.0.0 timing control](../bench/stable/ten.json) on Linux x86-64, Ryzen 9 7940HS, gave geometric mean build times of 93.36 / 107.15 / 121.27 ms and run times of 3.874 / 3.881 / 6.875 ms for ordinary RillASM / Rust / Go. Rust won five runtime tasks. No new timings or 1.1 performance claims.

## 2026-12-17 — #42 Compact responses and skill candidate (ADR-0036)

[Fixed replay](../bench/efficiency/README.md) with three 1.0.1-compatible archived callers and 384 checks per condition. For o200k_base the entry shrank from 292 to 99 tokens. The open response including that entry fell from 473 to 280. The diagnostic, project signature and test responses fell from 73 / 65 / 17 to 28 / 21 / 4. Instructions and commands grew from 157 to 161. All three sources were unchanged.

| Tokens per correct repair | [1.0.1](../bench/efficiency/baseline.json) | [Candidate](../bench/efficiency/compact.json) | Reduction |
|---|---:|---:|---:|
| o200k_base | 856.67 | 565.67 | 34.0% |
| cl100k_base | 856.00 | 574.00 | 32.9% |

The shorter entry removes examples and directs agents to on-demand lookup. None of the archived sessions requested extra references. Savings exclude the cost of any new lookups and retries that fresh authors might need. This is a fixed transcript comparison against RillASM. No peer ratio or new timing measurement. All 66 assembly comparisons matched 1.0.1.

## 2026-12-17 — #43 Guarded function edits (ADR-0037)

[Replay](../bench/efficiency/edits.json) of ordinary RillASM submissions. Three archived authors supplied eight fixed-header functions each from [ten tasks](../bench/ten/answers.json), excluding standalone programs 3 and 4. Three [repair chains](../bench/repair/answers.json) supplied two existing JSON edits each. Inspect once per function or chain and apply once per submission. All 30 reconstructed programs matched the expected files. All 60 assembly comparisons matched 1.0.1. Native x86-64 and emulated AArch64 each passed 504 development checks and 168 repair checks.

| o200k_base totals | Whole functions | Payload | Inspect | Apply | Payload + commands and replies |
|---|---:|---:|---:|---:|---:|
| 24 bodies | 1,254 | 1,026 | 660 | 648 | 2,334 |
| 6 repairs | 493 | 333 | 228 | 162 | 723 |

Payload alone shrank 18.2% and 32.5% against complete functions. Even before inspection, payload plus apply traffic cost 420 and 2 tokens more than the respective whole functions alone. On cl100k_base the corresponding totals including inspection were 2,336 and 712 against 1,256 and 493 source tokens. Whole-function figures omit editor traffic. This replay measures the cost of the guard, excludes briefs and testing feedback, and supplies no matched end-to-end comparison, fresh agent results, peer ratios, build times or runtime timings.

## 2026-12-17 — #44 Blind CLI development and transfer (ADR-0038)

[Protocol 715afa6](../bench/transfer/README.md) assigned three fresh authors per arm and model. Each wrote a high-byte run counter, extended it to delimited records, counted increases in little-endian words and wrote a resettable maximum filter. All 24 chains reached the end. Of 98 drafts, two 1.0.1 drafts failed to compile. Astra mixed u8 and u64 on task 3. Sol used the reserved name zeros on task 1. Both repaired by exact replacements. All 96 final programs passed 27 inputs each on native x86-64. All 48 RillASM programs also passed on emulated AArch64. That gives 3,888 checked executions, including the 8 MiB boundary. All four reference programs retained identical assembly across RillASM versions on both targets.

| Model and workflow | First / final of 12 | Drafts | Submitted tokens | Final source | Reference replies | Total visible | Per correct o200k / cl100k |
|---|---:|---:|---:|---:|---:|---:|---:|
| [GPT-6.3 Astra](../bench/transfer/astra/metrics.json) · 1.0.1 | 11 / 12 | 13 | 920 | 899 | 7,146 | 9,737 | 811.42 / 810.67 |
| Astra · short skill | 12 / 12 | 12 | 851 | 851 | 128 | 2,169 | 180.75 / 181.67 |
| Astra · Rust | 12 / 12 | 12 | 1,351 | 1,323 | 0 | 2,095 | 174.58 / 174.00 |
| Astra · Go | 12 / 12 | 12 | 999 | 1,012 | 0 | 1,734 | 144.50 / 140.67 |
| [GPT-6.2 Sol](../bench/transfer/sol/metrics.json) · 1.0.1 | 11 / 12 | 13 | 2,198 | 2,157 | 7,146 | 11,007 | 917.25 / 916.75 |
| Sol · short skill | 12 / 12 | 12 | 921 | 921 | 136 | 2,248 | 187.33 / 188.25 |
| Sol · Rust | 12 / 12 | 12 | 1,476 | 1,476 | 0 | 2,220 | 185.00 / 184.67 |
| Sol · Go | 12 / 12 | 12 | 1,280 | 1,280 | 0 | 2,015 | 167.92 / 165.67 |

Totals use o200k_base. Submitted tokens include failed drafts and patches. Final source counts the reconstructed programs separately. All six baseline authors requested the reference index via `apps` and then the full `apps.md`. One short-skill Astra author requested `loops,bytes`, and two Sol authors requested `bytes`. No peer requested guidance. This comparison combines the [148-token skill](../bench/transfer/card.md), focused lookup, compiler and author choices. Neither candidate group needed a compiler diagnostic.

| Visible savings with short skill, 2.5–97.5% whole-author resampling range | vs 1.0.1 | vs Rust | vs Go |
|---|---:|---:|---:|
| Astra | 77.7% [74.6, 79.5] | −3.5% [−16.6, 6.8] | −25.1% [−42.1, −14.9] |
| Sol | 79.6% [77.9, 81.1] | −1.3% [−8.2, 5.5] | −11.6% [−16.9, −4.1] |

All 729 ratios per comparison were defined. Negative values mean higher cost. The 30% goal against both peers was missed. Holding non-submission traffic fixed leaves 1,318 Astra tokens and 1,327 Sol tokens before any code, versus whole-token budgets of 1,213 and 1,410 against Go. Only three contexts per arm inform the ranges, with four related tasks each. Shared filesystem access was restricted by instruction. The proxy excludes delivery paths, shell wrappers, private work, orchestration, caching and billing telemetry. Reproduce from [Astra submissions](../bench/transfer/astra/answers.json) and [Sol submissions](../bench/transfer/sol/answers.json) via the frozen replay and metrics commands. Token results exclude build and runtime measurements.

### Timings of the submitted programs

Linux x86-64 on a Ryzen 9 7940HS, CPU 6, GCC 16.2.1, Rust 1.100.1 -O, Go 1.27.5. Each cell gives clean build and process milliseconds from the first series. Medians over three author medians, five builds and eleven runs per author after warm-up. Runtime includes 2,097,151 bytes from a regular file. Three RSS readings and individual samples are in the [Astra](../bench/transfer/astra/timing.json) and [Sol](../bench/transfer/sol/timing.json) reports.

| Model and task | 1.0.1 | Short skill | Rust | Go |
|---|---:|---:|---:|---:|
| Astra run | 173.32 / 10.51 | 195.26 / 12.15 | 211.45 / 12.56 | 253.68 / 16.89 |
| Astra records | 176.70 / 17.54 | 179.11 / 18.66 | 300.94 / 12.94 | 256.52 / 16.12 |
| Astra words | 187.15 / 5.31 | 190.09 / 5.45 | 192.06 / 7.22 | 255.34 / 9.27 |
| Astra filter | 171.48 / 5.79 | 186.14 / 7.51 | 190.54 / 9.42 | 222.74 / 11.34 |
| Sol run | 230.07 / 4.52 | 198.97 / 11.10 | 209.90 / 12.07 | 260.50 / 15.79 |
| Sol records | 229.79 / 18.87 | 198.61 / 18.80 | 325.76 / 12.79 | 278.40 / 16.81 |
| Sol words | 191.41 / 5.24 | 191.11 / 5.44 | 220.91 / 7.50 | 256.31 / 9.49 |
| Sol filter | 179.85 / 5.09 | 179.41 / 7.95 | 192.50 / 8.03 | 232.12 / 10.71 |

Both repeats ([Astra](../bench/transfer/astra/repeat.json), [Sol](../bench/transfer/sol/repeat.json)) retain the record loss to Rust and Go. Rust also wins the repeated Sol filter. The short card encouraged whole-input and scalar loops. Some baseline authors used streaming or mask paths. Compare algorithms separately from the eight byte-identical fixed reference assemblies. Apparent fixed-program build losses above 5% on Astra tasks 3 and 4 reversed on the first Sol series with the same controls. Machine load and timing spread limit small claims.

### Investigations after the blind trial

The [known-task rewrites](../bench/transfer/tuned.json) took 232 vs 278 o200k tokens and 234 vs 281 cl100k on Astra 1b. On random input, median milliseconds fell from 11.63 to 5.76 for runs and from 18.30 to 6.37 for records. Holding the rest of the tuned record program fixed, direct prints took 13.69 and branch-based counting took 12.75. Uniform records instead took 6.83 original and 7.02 tuned. The words and filter rewrites also lost on random inputs, 5.81 to 5.88 and 6.95 to 7.11. Fifteen shuffled samples after warm-up on CPU 4. These examples exploit existing language features and successful batch I/O. No blind results were replaced.

The separate [startup retest](../bench/transfer/startup.json) used four fixed control sources and checked complete ELF hashes and outputs. Python 3.14.10 on CPU 6, one discarded and eight measured rounds per program. The paired median 1.0.1 build took 0.26% longer than the ordinary candidate. A private copy with checked-hash Python bytecode cost 57.28 ms to prepare, excluding file copying. Its checks and builds took 33.1% and 12.0% less by paired medians. Absolute medians were 22.25 vs 33.05 ms and 78.40 vs 89.03 ms. Host conditions changed across series. Compare within each interleaving.

## 2026-12-17 — #44 Checked compact source and alternative spellings (ADR-0039)

The [mechanical comparison](../bench/transfer/forms.json) includes all eleven demos and the 24 short-profile CLI programs without renaming. Counts give o200k_base / cl100k_base.

| Workload | Authored | Compact | Compact -q | Dense ASCII | Han |
|---|---:|---:|---:|---:|---:|
| Demos | 14,153 / 14,147 | 13,330 / 13,317 | 12,611 / 12,587 | 11,646 / 11,574 | 11,810 / 11,775 |
| Astra | 851 / 862 | 910 / 921 | 847 / 858 | 711 / 710 | 729 / 723 |
| Sol | 921 / 932 | 937 / 948 | 878 / 889 | 747 / 752 | 766 / 765 |

All forms preserved headers and matched assembly on two targets per program. Repeated inputs share compilation results. The new view saved 5.4% relative to compact on the demos. Ordinary compact expanded the already terse trial programs. The tighter view saved just four o200k tokens on Astra versus authored code. Dense ASCII remained shortest here. There are no new blind author costs, speed ratios, peer results or build measurements in this source-only comparison.

## 2026-12-17 — #44 Blind record and method repairs (ADR-0041)

The [frozen study](../bench/blueprints/README.md) at cfdbe8d gave each author a broken weighted accumulator. Repair the missing argument in x, z, y order, then zero-pad the last triple and cap each contribution at 255. Three fresh contexts per arm and model submitted 66 drafts. All 30 two-stage chains finished correctly. The 60 final programs passed 28 inputs each on native x86-64. All 36 RillASM finalists also passed on emulated AArch64, giving 2,688 passing final executions. Ordinary and method reference solutions produced identical assembly at both stages on both targets.

| Model and workflow | First / final of 6 | Drafts | Submitted | Final source | Reference replies | Total visible | Per stage o200k / cl100k | Per chain o200k |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [GPT-6.3 Astra](../bench/blueprints/astra/metrics.json) · 1.0.1 | 6 / 6 | 6 | 655 | 799 | 0 | 2,446 | 407.67 / 413.17 | 815.33 |
| Astra · short repair | 6 / 6 | 6 | 551 | 790 | 380 | 1,946 | 324.33 / 329.33 | 648.67 |
| Astra · Rust | 6 / 6 | 6 | 291 | 767 | 0 | 1,284 | 214.00 / 214.00 | 428.00 |
| Astra · Go | 6 / 6 | 6 | 301 | 666 | 0 | 1,206 | 201.00 / 198.67 | 402.00 |
| Astra · methods | 6 / 6 | 6 | 550 | 742 | 418 | 1,986 | 331.00 / 337.67 | 662.00 |
| [GPT-6.2 Sol](../bench/blueprints/sol/metrics.json) · 1.0.1 | 6 / 6 | 6 | 592 | 793 | 0 | 2,383 | 397.17 / 401.83 | 794.33 |
| Sol · short repair | 3 / 6 | 11 | 1,113 | 841 | 794 | 3,040 | 506.67 / 516.67 | 1,013.33 |
| Sol · Rust | 6 / 6 | 6 | 412 | 800 | 0 | 1,405 | 234.17 / 234.33 | 468.33 |
| Sol · Go | 6 / 6 | 6 | 666 | 847 | 0 | 1,569 | 261.50 / 259.00 | 523.00 |
| Sol · methods | 5 / 6 | 7 | 717 | 764 | 173 | 1,912 | 318.67 / 326.50 | 637.33 |

Totals use o200k_base. Submitted tokens include patches and failed attempts. Final source counts the reconstructed files separately. The visible cost includes the supplied diagnostic, instructions, task, starter, commands, replies, payloads and closing word. Astra Go 1d received [one extra instruction](../bench/blueprints/interruption.json) after a pause. Its two tokens and elapsed time remain in the data. Avoid latency claims on that session. Delivery paths, shell wrappers, private work, orchestration, caching and billing telemetry are excluded.

All six failed drafts were first-stage Sol attempts. Three short repair authors and one method author changed `Stats(1)` to `Stats(0)`. That creates an empty array, so reading element zero trapped. Two later attempts failed the span check. Three Astra authors requested `min` with valid reference topics, then repeated lookups after an unknown-topic response. See [Astra submissions](../bench/blueprints/astra/answers.json) and [Sol submissions](../bench/blueprints/sol/answers.json).

| Savings in visible tokens per correct stage, whole-author resampling range | Short vs 1.0.1 | Short vs Rust | Short vs Go | Methods vs short |
|---|---:|---:|---:|---:|
| Astra | 20.4% [9.0, 33.7] | −51.6% [−72.4, −23.0] | −61.4% [−84.1, −30.6] | −2.1% [−27.8, 20.8] |
| Sol | −27.6% [−56.2, 6.4] | −116.4% [−165.2, −60.5] | −93.8% [−155.0, −45.1] | 37.1% [13.7, 53.2] |

Each range uses the 2.5th and 97.5th percentiles over 729 ordered resample pairs. For the last column divide method cost by short repair cost before subtracting from one. Negative savings mean higher costs. Both RillASM candidates missed the 30% target against each peer. Methods changed guidance and diagnostics alongside spelling. One task with two dependent stages and three contexts per arm gives limited evidence about transfer. Access was restricted by instruction on a shared filesystem.

### Matched timing protocol

Each cell gives clean build and process milliseconds. Linux x86-64, Ryzen 9 7940HS CPU 6, GCC 16.2.1, Rust 1.100.1 -O and Go 1.27.5. Medians over three author medians, five shuffled builds and eleven runs per author after warm-up. Method builds include expansion. Runs include file I/O for 2,097,151 bytes. See [Astra](../bench/blueprints/astra/timing.json) and [Sol](../bench/blueprints/sol/timing.json) for samples, three peak RSS readings and fixed controls.

| Model and stage | 1.0.1 | Short repair | Rust | Go | Methods |
|---|---:|---:|---:|---:|---:|
| Astra repair | 137.42 / 4.93 | 128.72 / 5.02 | 117.31 / 4.32 | 170.78 / 8.21 | 130.08 / 4.95 |
| Astra change | 150.43 / 4.41 | 150.70 / 4.41 | 172.22 / 4.34 | 189.77 / 9.99 | 155.02 / 4.47 |
| Sol repair | 93.49 / 3.96 | 95.18 / 3.87 | 102.67 / 3.23 | 140.00 / 5.50 | 95.88 / 3.86 |
| Sol change | 96.61 / 3.62 | 98.07 / 3.67 | 104.35 / 3.22 | 138.82 / 5.46 | 99.71 / 3.18 |

Short repair ran slower than Rust and faster than Go in all four comparisons. Fixed first-stage build medians rose from 114.09 to 147.26 ms in Astra and from 93.94 to 94.48 ms in Sol. The same control's runtime fell from 4.97 to 4.80 ms in Astra and rose from 3.68 to 3.97 ms in Sol. Avoid attributing differences among independently written programs to compiler changes.

The separate [fixed-source repeat](../bench/blueprints/controls.json) compared 15 builds and 31 processes per stage and toolchain after warm-up. All 64 binaries including warm-ups matched exactly within each stage. Build and runtime medians for stage one were 97.77 / 4.24 ms on 1.0.1 and 99.54 / 4.18 ms on the candidate. Stage two measured 108.78 / 5.12 and 109.39 / 5.14 ms. No difference above 5% repeated.

### Blueprint repair follow-up

The [frozen follow-up](../bench/blueprints/followup/freeze.json) met the [acceptance rule](../bench/blueprints/README.md#preregistered-repair-guidance-follow-up) for optional repair guidance. Ordinary repair first attempts held at 6/6 for Astra and rose from 3/6 to 6/6 for Sol. Final correctness held at 6/6 on each. Pooled cost fell from 4,986 to 3,416 o200k tokens for 12 correct stages, or 415.5 to 284.7 per stage, down 31.5%. The cl100k count fell from 5,076 to 3,454. Keep the 1.0 skill default and methods experimental.

Twelve fresh authors each repaired a missing positional argument, then added zero padding and a cap to the same accumulator. The reminder specifies the allocation count, zero initialization, index zero and narrow edits. Focused lookup now covers min and max. All 12 chains passed both stages without retries, including the method arm where Sol previously had 5/6 first attempts. Each of the 24 submissions passed 28 cases on native Linux x86-64 and emulated AArch64. The reference assembly matches across the two forms on both targets.

| Model and form | Previous → current o200k | Payload | Reference replies | Final source | Per correct stage o200k / cl100k | Per chain o200k | Median chain s | Repair build / run ms | Change build / run ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [Astra](../bench/blueprints/followup/astra) ordinary | 1,946 → 1,757 | 554 | 128 | 782 | 292.8 / 296.0 | 585.7 | 8.31 | 88.51 / 3.48 | 94.53 / 3.04 |
| Astra method | 1,986 → 1,926 | 561 | 286 | 735 | 321.0 / 325.3 | 642.0 | 13.62 | 91.40 / 3.67 | 94.14 / 3.51 |
| [Sol](../bench/blueprints/followup/sol) ordinary | 3,040 → 1,659 | 518 | 68 | 794 | 276.5 / 279.7 | 553.0 | 8.47 | 90.65 / 3.48 | 93.65 / 2.85 |
| Sol method | 1,912 → 1,690 | 625 | 0 | 753 | 281.7 / 288.7 | 563.3 | 9.16 | 91.81 / 3.47 | 94.62 / 3.01 |

Visible totals include instructions, commands, packets, briefs, feedback, references, submitted edits and closing. Final source is shown separately. Ordinary reference replies fell from 1,174 to 196 pooled tokens and payloads from 1,664 to 1,072. Sol accounted for five avoided retries. Method source was shorter on both models, but ordinary total savings against methods were 8.8% on Astra and 1.8% on Sol. Whole-author 2.5–97.5 percentile ranges across 729 ordered resampling pairs were −9.0% to 23.3% and −9.4% to 11.1%. Neither direction is settled.

Timings use CPU 6 on a Ryzen 9 7940HS and GCC 16.2.1. Each stage reports the median of three author medians from five shuffled builds and eleven fresh processes over 2,097,151 bytes. Method builds include expansion. Chain time spans opening to last submission. These timings do not establish a compiler speedup.

Only the original [Astra](../bench/blueprints/astra) and [Sol](../bench/blueprints/sol) cohorts measured 1.0.1, Rust and Go. Their pooled o200k costs were 4,829, 2,689 and 2,775 for the same 12 correct stages each. Revised ordinary repair still costs more than both historical peers. No concurrent peer comparison or 30% lead follows. Three authors per cell on one known task, instruction-only isolation and bundled guidance changes limit attribution and transfer. Visible counts exclude private work, orchestration, paths and shell wrappers and cannot establish billing or caching costs.

### Installed 1.1.0

The [reproduction guide](../bench/releases/README.md#110) covers the 78-file [archive](../bench/releases/1.1.0.json), 147 passing [tests](../bench/releases/1.1/suite.txt), and [installed replay](../bench/releases/1.1/replay.json). Assembly matched 1.0.1 in all 66 comparisons. The 100 source and route combinations, bitmap probe, historical apps, game inputs, C ABI, lifetime rejections, archived CLI and repair results reproduced. Replayed drafts are additional checks of the distribution. No new authors enter the earlier studies.

Medians in milliseconds on a Ryzen 9 7940HS, CPU 6, Linux x86-64, Python 3.14.10 and GCC 16.2.1. Each pair is 1.0.1 → 1.1.0. The CLI comparison uses the ordinary 1.0.1 command and short 1.1 reply on four fixed programs with eight shuffled observations per program after warm-up. Warm uses a private 1.1 copy with checked Python bytecode. Setup cost 75.65 and 87.80 ms. Each fixed repair has 15 builds and 31 fresh processes per version after warm-up. Every program matched its expected output and had identical executables between versions.

| Measurement | First | Repeat |
|---|---:|---:|
| [CLI check](../bench/releases/1.1/startup-1.json) | 33.35 → 33.28 | 45.83 → 46.09 |
| [CLI build](../bench/releases/1.1/startup-2.json) | 90.12 → 90.11 | 124.79 → 123.95 |
| Warm check / build, 1.1 only | 22.69 / 79.03 | 30.81 / 108.94 |
| [Fixed repair build](../bench/releases/1.1/controls-1.json) | 130.38 → 130.05 | 130.68 → 131.56 |
| Fixed repair run | 4.447 → 4.428 | 4.381 → 4.363 |
| [Fixed change build](../bench/releases/1.1/controls-2.json) | 135.13 → 136.00 | 135.68 → 136.49 |
| Fixed change run | 5.506 → 5.510 | 5.480 → 5.484 |

Both versions slowed between CLI series. Within each series ordinary and short reply medians differed by less than 1%. Warm checks used 32.1% and 33.3% less time than short checks by median paired change. Warm builds used 11.4% and 11.8% less time. The second repair stage built roughly 0.6% slower twice. No repeatable regression above 5% on these controls. Performance of different authored programs varies much more. Keep the 30% peer cost goal open. Even at perfect success, the four-task study requires another 956 visible tokens saved on Astra and 838 on Sol across each group of 12 solutions to reach that target.

### Adjacent 16-bit words

The [six-way probe](../bench/strategy/words.py) varies generated C for one [known program](../bench/transfer/tuned/3.rill) that counts strict increases in little-endian u16 words. RillASM source stays fixed at 52 o200k / 53 cl100k tokens. No production compiler changes, new agent trials, build timings or peer comparisons. Each series checked 76 inputs per variant per target including repeated cases, empty input, odd tails, unsigned extremes and an 8 MiB limit case. Native Linux x86-64 and AArch64 under QEMU matched the oracle.

Median process ms from [first](../bench/strategy/words-1.json) / [repeat](../bench/strategy/words-2.json), 21 shuffled observations after warm-up per cell. Linux x86-64, Ryzen 9 7940HS CPU 6, GCC 16.2.1, warm regular files including startup and I/O. Both large inputs have 2,097,151 bytes. Raw reports include median absolute deviations.

| Generated loop and bounds | Random | Uniform | 4,097 bytes | Linked .text bytes |
|---|---:|---:|---:|---:|
| Original | 2.989 / 3.016 | 2.910 / 2.884 | 1.525 / 1.614 | 933 |
| Original, word check | 2.818 / 2.772 | 2.759 / 2.837 | 1.521 / 1.601 | 933 |
| Adjacent, byte check | 3.103 / 3.316 | 3.071 / 3.079 | 1.548 / 1.681 | 996 |
| Adjacent, word check | 2.648 / 2.744 | 2.608 / 2.689 | 1.528 / 1.648 | 1,276 |

GCC vectorized adjacent reads with word checks on both targets. Each word-checked variant matched its unchecked control in assembly. The two unchecked rows remain in the raw reports. Timing differences between identical outputs illustrate noise. The checked adjacent loop cut median time by 9.0–11.4% on random input and 6.8–10.4% on uniform input, grew linked code by 36.8% and took 0.2–2.1% longer on small input. Adjacent reads alone slowed uniform input by 5.5–6.8%. Keep the scalar word check as a smaller alternative. It saved 5.7–8.1% on random input without vectorizing.

This fixed loop starts with the maximum u16, so its first comparison cannot contribute. For 1 ≤ i < floor(bytes / 2), both words exist and doubling the index cannot wrap. No input mutation occurs. Require these facts or an equivalent proof before generalizing. Timing covers one host and these fixtures only.

The [token budget analysis](../bench/strategy/budget.json) uses the frozen 1.1 development data. Giving the short profile Go's entire non-submission cost would still leave another 373 Astra and 246 Sol payload tokens to save over 12 solutions per group. The [roadmap](ROADMAP-1.2.md) separates observed, hypothetical and proposed measurements.

### Alternative syntax before 1.2

The [six-kernel screen](../bench/notation/README.md) compares eleven spellings. Ordinary source cost 93/94 o200k/cl100k tokens, grouped declarations with explicit inputs and compact map/sum conventions 61/60, grouped ternary 58/57, grouped formula 59/58 and grouped postfix 57/57. Isolated postfix expressions cost more than ternary on both encodings. Complete-module token boundaries reverse that ordering on o200k. The [raw counts](../bench/notation/result.json) include every spelling and expression.

All normalized syntax trees and C headers matched. Each of five routes had identical assembly across spellings and matched the previously recorded kernel hash. The shared binary per route passed 18,576 C oracle calls. Static test only. No timing, agent, training-data or peer advantage measured. The [next trial](https://github.com/micksoudant/rillasm/issues/52) requires unseen programs and fresh authors.

### Blind syntax pilots

[ADR-0046](adr/0046-syntax-trials.md) froze [the protocol](../bench/syntax/README.md) at [f52d98f](https://github.com/micksoudant/rillasm/commit/f52d98fa377a7bb8b975d5ffbe3fedaa159d8894). Each model and form had three fresh authors per wave. [Wave A](../bench/syntax/A.json) gave each author six new kernels and a repair. [Wave B](../bench/syntax/B.json) mixed three edits with four held-out kernels. Seventeen B starters came from the other model. Slot 53 used the frozen reference because slot 01 gave an answer outside the submission tool. That missed submission counts as seven failures and carries its fixed 336 o200k tokens. The frozen measure excludes the off-protocol answer.

All 59 submitted packets passed on the first attempt. Each of the 413 submitted kernels passed 1,012 caller checks per route on baseline x86-64, direct AVX2 and QEMU AArch64. Matched reference spellings gave identical headers and assembly per route. Distinct algorithms can produce different assembly.

Pairs below are **GPT-6.3 Astra / GPT-6.2 Sol**. Each cell covers 21 requested kernels per model. The [A](../bench/syntax/A-metrics.json) and [B](../bench/syntax/B-metrics.json) counts charge instructions, card sections, examples, starters, normalized commands, submissions, feedback and closing. The source column sums submitted o200k tokens. The last two columns divide total protocol cost by correct kernels.

| Wave and form | Correct first and final | Submitted source | o200k per correct | cl100k per correct |
|---|---:|---:|---:|---:|
| A ordinary 1.1 | 21 / 21 | 436 / 441 | 72.05 / 72.29 | 72.62 / 72.86 |
| A grouped | 21 / 14 | 310 / 208 | 63.33 / 87.43 | 63.05 / 87.07 |
| A braces | 21 / 21 | 396 / 396 | 69.00 / 69.00 | 69.57 / 69.57 |
| A prefix | 21 / 21 | 336 / 336 | 66.43 / 66.43 | 66.57 / 66.57 |
| A formula | 21 / 21 | 287 / 288 | 61.52 / 61.57 | 61.24 / 61.29 |
| A ternary | 21 / 21 | 284 / 285 | 61.24 / 61.29 | 60.95 / 61.00 |
| A postfix | 21 / 21 | 255 / 255 | 61.14 / 61.14 | 61.43 / 61.43 |
| B ordinary 1.1 | 21 / 21 | 444 / 434 | 95.14 / 94.43 | 95.86 / 95.10 |
| B grouped | 21 / 21 | 315 / 313 | 81.14 / 80.95 | 80.71 / 80.38 |
| B postfix | 21 / 21 | 252 / 250 | 76.57 / 76.48 | 77.00 / 76.90 |

Postfix saved 15.1% / 15.4% versus ordinary on A and 19.5% / 19.0% on B. Across 729 ordered whole-author resampling pairs the central 95% ranges were 14.6–15.4% / 15.4–15.4% and 19.5–19.5% / 17.8–19.7%. Zero width means the sampled authors had identical totals. Dropping any one task from credit while keeping all costs leaves these ratios unchanged. Three authors per cell and repeated tasks give little information on variation across new programs.

In B, grouping alone saved 294 / 283 of the 390 / 377 o200k tokens saved by grouped postfix versus ordinary. In A, postfix edged ternary by just 2 / 3 total o200k tokens and **lost** by 10 / 9 cl100k tokens. Only postfix advanced alongside the two controls. The data support compact declarations for these single-letter u32 kernels. The best expression order remains uncertain.

All 12 [two-file streaming submissions](../bench/syntax/modules/answers.json) passed on the first attempt, including the [dependency substitution probe](../bench/syntax/modules/scores.json) on both architectures. With dense ASCII the [visible o200k cost](../bench/syntax/modules/metrics.json) per correct program fell from 400.7 to 377.7 on Astra and 398.3 to 381.0 on Sol. Savings of 5.7% / 4.4% fell short of 10% despite submitted source savings of 13.0% / 8.2%. This separate trial combined creation and repair on one task.

In the [mechanical app study](../bench/syntax/apps/README.md), ten spellings across eleven apps preserved each header and both target assemblies. Inline 1.1 used 12,611 / 12,587 o200k / cl100k tokens. Dense ASCII with aliases used 11,646 / 11,574. Changing control words to symbols with full call names saved only 47 / 69 across all eleven and cost 6 / 8 extra on unlz4. The [replay](../bench/syntax/apps/apps.json) includes eleven CLI cases, Skylark's 672 scripted frames plus 325 input and exit frames per target, and 34 heatmap cases per form and target. These are source and correctness results.

Isolation relied on instructions. The proxy excludes private work, shell wrappers and service metadata. Billing and time to first correct are unknown. No simultaneous Rust, Go or original-app speed comparison was made. Keep the broader [replication gates](ROADMAP-1.2.md#how-to-decide) open for new families, longer edits and matched peers.

The [offline slot 01 check](../bench/syntax/analysis.json) passes after splitting the message into seven lines. Including off-protocol communication adds 190 o200k to the failed delivery. Its arm then costs 101 per correct result. No reclassification.

The [native audit](../bench/syntax/timing/README.md) normalized function order and found five authored tree combinations across 59 submissions. Equivalent trees gave identical code within each route. In two series on a Ryzen 9 7940HS, reference generation from expanded source to assembly took 52.48 / 51.88 ms on A and 54.61 / 54.13 ms on B for baseline x86-64, versus 1.39 / 1.21 and 1.15 / 1.23 ms for direct AVX2. Respective baseline times in ns per lane per kernel were 0.1361 / 0.1327 and 0.1258 / 0.1260, direct 0.0519 / 0.0521 and 0.0600 / 0.0596. See [samples and dispersion](../bench/syntax/timing/result.json). In direct AVX2 the operand swap cost 4.11% / 4.05% on A skew. Slot 56's multiplication choice cost 8.55% / 8.41% on B skew against the matched select. These are authored arithmetic differences. No speed gain follows from syntax alone.

### Known-signature edits

[ADR-0047](adr/0047-edit-syntax.md) froze [seven partial edits](../bench/syntax/edits/README.md) per author at [17ded66](https://github.com/micksoudant/rillasm/commit/17ded66). The [24 assignments](../bench/syntax/edits/freeze.json) produced [23 submissions and nine retries](../bench/syntax/edits/answers.json). Slot 124 declined the tool and counts as seven failures. The [frozen costs](../bench/syntax/edits/metrics.json) include v7, the supplied signatures, feedback and all submitted drafts. They exclude side messages from slots 123 and 124. No build time, speed or peer comparison was measured in this pilot.

Pairs are **Astra / Sol**. Each model had three authors and 21 requested edits per form. Arrows run from first to final. Source sums o200k payloads. The last columns divide total protocol tokens by correct final edits.

| Edit form | Correct edits | Perfect packets | Source | o200k per correct | cl100k per correct |
|---|---:|---:|---:|---:|---:|
| Full grouped definitions | 18→21 / 18→19 | 0→3 / 0→1 | 776 / 742 | 92.52 / 100.58 | 90.95 / 98.89 |
| Grouped infix bodies | 19→20 / 13→13 | 1→2 / 1→1 | 465 / 178 | 80.80 / 101.08 | 79.10 / 99.62 |
| Ternary bodies | 21→21 / 21→21 | 3→3 / 3→3 | 258 / 255 | 67.00 / 66.86 | 65.86 / 65.71 |
| Postfix bodies | 21→21 / 20→20 | 3→3 / 2→2 | 264 / 353 | 67.86 / 76.00 | 68.14 / 76.30 |

All 13 syntax rejections across attempts concerned `level`. The [lane checker](../skills/rillasm/scripts/lanes.py) requires a single unsigned comparison for each select condition. The cards omitted that rule and the feedback hid the compiler hint. Both truthiness and combined bit masks failed. Slot 119 made a separate semantic mistake on the same edit. It returned 9 whenever y was zero and missed the x < k guard. Public checks passed, then all three routes failed the hidden oracle. With x = y = k = 0 the expected result is 2. This was an authored error.

Ternary led this sample with 42/42 first-pass edits. Its o200k saving against grouped infix bodies on Astra had a central 95% whole-author resampling range of 0.42–29.72%. Postfix ranged from −0.85% to 28.82%. On Sol the grouped control had zero successes in 27 of 729 resampling pairs, so the frozen runner withheld both contrasts' intervals. Neither form cleared the two-model rule. Omitting signatures also lost final successes. Repeat on new work with the select constraint explicit before attributing the difference to expression order.

### Guided edit replication

[ADR-0047](adr/0047-edit-syntax.md) locked the [new family](../bench/syntax/guided/README.md) at [21d6a7c](https://github.com/micksoudant/rillasm/commit/21d6a7c). The [24 fresh authors](../bench/syntax/guided/freeze.json) saw the single-comparison rule and explicit permission to use the submission tool. [All 168 edits](../bench/syntax/guided/answers.json) passed on the first attempt on baseline x86-64, direct AVX2 and emulated AArch64. No retry exercised the updated diagnostic. Both the tasks and guidance changed, so the improvement in success cannot be attributed to either change alone.

Pairs are **Astra / Sol**. Each model had three authors and 21 edits per form. Source sums submitted o200k tokens including the revision. The other columns divide [visible protocol costs](../bench/syntax/guided/metrics.json) by correct edits.

| Edit form | Source | o200k per correct | cl100k per correct |
|---|---:|---:|---:|
| Full grouped definitions | 405 / 406 | 75.29 / 75.33 | 74.19 / 74.29 |
| Grouped infix bodies | 322 / 321 | 70.76 / 70.71 | 69.62 / 69.57 |
| Ternary bodies | 288 / 288 | 69.57 / 69.57 | 68.57 / 68.57 |
| Postfix bodies | 315 / 319 | 72.86 / 73.05 | 73.14 / 73.33 |

Returning only grouped infix bodies saved 6.01% / 6.13% against full definitions. Central 95% whole-author resampling ranges were 5.77–6.36% / 5.89–6.25%. Against grouped infix bodies, ternary saved 1.68% / 1.62% with ranges of 1.62–1.81% / 1.62–1.62%. Postfix cost 2.96% / 3.30% more. Its answers saved 7 / 2 tokens, but its guide and starter cost 51 extra tokens per model across three authors.

Ternary led both edit studies, yet no guided comparison reached the 10% promotion threshold. Keep the 1.1 default. These samples cover small u32 kernels, with no new build, throughput, billing, Rust or Go measurements.

### Experimental compact kernels

[ADR-0049](adr/0049-compact-kernels.md) adds an opt-in [kernel frontend](../agent/kernel.py) alongside 1.1. The [motion demo](../bench/compact/README.md) computes absolute frame differences, highlights changes and counts them. The [three compact kernels](../bench/compact/motion.rk) use 32 / 31 o200k / cl100k tokens against 52 / 52 for [ordinary 1.1](../bench/compact/motion.rill), saving 38.5% / 40.4%. Counts include final newlines and exclude the shared caller and agent interaction.

Both forms produced identical headers and assembly within each route. Baseline x86-64, direct AVX2 and QEMU AArch64 each passed 793 [oracle cases](../bench/compact/motion.c) including 4,320 changed pixels in a synthetic 640×360 scene. The full overlay matched a separate geometry oracle. [Replaying the archived ternary submissions](../bench/compact/archive.json) reproduced 18 headers and 54 assembly hashes for 126 definitions, including edits with the supplied signatures restored.

[Initial](../bench/compact/before.json) compact CLI overhead was 23.0% / 23.4% on x86-64 and 44.7% / 41.5% on direct AVX2. Skipping argparse and deferring JSON imports reduced the [measured overhead](../bench/compact/result.json) to 5.1% / 1.7% and 3.0% / 4.8% respectively. Each pair shows two shuffled series of 11 samples on Ryzen 9 7940HS CPU 6. Values below are medians ± median absolute deviation. Builds include CLI startup through assembly output and exclude linking.

| Route | Ordinary build ms | Compact build ms | Shared runtime µs per frame pair |
|---|---:|---:|---:|
| x86-64 | 71.15 ± 1.60 / 69.97 ± 0.60 | 74.75 ± 3.05 / 71.13 ± 0.27 | 124.57 ± 0.99 / 123.27 ± 0.42 |
| Direct AVX2 | 39.46 ± 0.58 / 36.96 ± 0.21 | 40.63 ± 0.43 / 38.73 ± 0.30 | 63.44 ± 0.38 / 63.10 ± 0.11 |

Both spellings share one binary per route. Runtime measures three kernels on warm in-memory frames. Keep the remaining build cost visible. This comparison provides no new blind author, native ARM speed, Rust or Go measurement.

### Kernel teaching cost

[ADR-0050](adr/0050-kernel-teaching.md) froze the [teaching pilot](../bench/teaching/README.md) at [9caabe2](https://github.com/micksoudant/rillasm/commit/9caabe2). The [ordinary control](../bench/teaching/ordinary.md) and [archived compact skill](../bench/teaching/compact.md) teach the same small u32 task. The [frozen counts](../bench/teaching/freeze.json) show 150 → 136 whole-file o200k tokens and 152 → 137 cl100k tokens. Excluding frontmatter the bodies took 127 → 112 and 129 → 113. The two examples alone went from 29 to 15 on both tokenizers. The prose saved just one o200k token and two cl100k tokens.

The [24 authors](../bench/teaching/answers.json) worked in three fresh contexts per model and condition with seven requested kernels each. Pairs below are **GPT-6.3 Astra / GPT-6.2 Sol**. Arrows run from first to final. Source sums all submitted o200k tokens. The last columns divide [visible protocol tokens](../bench/teaching/metrics.json) by correct final kernels, charging the full card, task, normalized commands, replies and retries.

| Card | Correct kernels | Perfect packets | Source | o200k per correct | cl100k per correct |
|---|---:|---:|---:|---:|---:|
| Ordinary | 21→21 / 21→21 | 3→3 / 3→3 | 444 / 444 | 75.29 / 75.29 | 75.86 / 75.86 |
| Compact | 21→21 / 20→21 | 3→3 / 2→3 | 296 / 389 | 66.24 / 70.90 | 65.81 / 70.29 |
| Ordinary lite | 21→21 / 21→21 | 3→3 / 3→3 | 477 / 460 | 68.43 / 67.62 | 68.86 / 68.05 |
| Compact lite | 21→21 / 21→21 | 3→3 / 3→3 | 311 / 293 | 58.81 / 57.95 | 58.38 / 57.52 |

Full compact saved 12.02% / 5.82% versus full ordinary on o200k. Slot 03 used a bare k as a condition and fixed it on retry. Central 95% whole-author resampling ranges were 11.76–12.14% / −7.02–12.33%. Ordinary lite saved 9.11% / 10.18% versus ordinary, below the 10% threshold on Astra.

**Only compact lite versus full compact met all pilot criteria.** The abbreviated 79 o200k / 80 cl100k card retained both examples and the single-comparison rule. It saved 11.21% / 18.27% per correct kernel on o200k with resampling ranges of 10.50–11.70% / 12.18–28.01%. The seven briefs were shared across authors. A single retry affects the estimate substantially. The trial tested prompts after loading, without discovery or billing telemetry. It does not establish a minimum teachable length or fresh agent proficiency with the named and typed grammar.

### Unsigned 32-bit operator coverage

[ADR-0051](adr/0051-kernel-grammar.md) includes a [finite composition check](../bench/basics/README.md). Each of the 14 binary operators was nested inside each other operator, including itself, on both sides. Those 392 cases and 92 select cases yielded 484 expressions tested as both maps and sums. All 36 ungrouped comparison chains were rejected. The [968-kernel replay](../bench/basics/result.json) matched ordinary expression trees, headers and assembly within each route. An independent arithmetic oracle checked 19 scalar inputs and 18 lengths per kernel, including output guards and vector tails. All 331,056 calls per route passed on x86-64 GCC, direct AVX2 and QEMU AArch64 GCC, totaling 993,168. This matrix covers bounded compositions. Neither study measured build time, runtime or a new Rust or Go comparison.

### Named kernel arguments and six widths

[ADR-0051](adr/0051-kernel-grammar.md) adds explicit lane widths and parameter roles alongside grouped u32 declarations. The [13 compact kernels](../bench/basics/typed/lanes.rk) use 247 / 241 o200k / cl100k tokens against 449 / 460 for [explicit 1.1 declarations](../bench/basics/typed/lanes.rill), saving 45.0% / 47.6%. Counts cover each complete hand-written file, including its final newline. The [combined checkout skill](../skills/rill-k/SKILL.md) takes 128 / 127 tokens in full or 104 / 103 for the body alone. It teaches both signature forms and points to a longer manual. The [paired u32 trial](../bench/teaching/README.md) measured earlier cards. Its reliability and total-cost results cannot be transferred to this combined skill.

The [typed fixtures](../bench/basics/typed/README.md) cover u8, u16, u32, u64, f32 and f64, including multiple scalars, unused inputs, outputs beyond first position and a scalar broadcast. Both forms matched on expression trees, headers, backend selection and assembly per route. Each of four routes passed 13 kernels × 8 scalar settings × 21 lengths, or **8,736 calls total** in the [independent replay](../bench/basics/typed/result.json). The routes were x86-64 GCC, portable GCC on x86-64, AVX2 auto and QEMU AArch64 GCC. AVX2 auto emitted three u32 kernels directly and used GCC for the other ten. The selected finite floating-point values test cancellation and separate rounding. Special-value and rounding-mode coverage remains incomplete.

### Compact CLI startup with named signatures

The [motion driver](../bench/compact/demo.py) retested the original three u32 kernels before and after deferring imports of the ordinary CLI helpers. Each archive has its own paired ordinary 1.1 control. Values show fresh CLI build time through assembly output in ms, excluding linking, on Ryzen 9 7940HS CPU 6. Each cell reports median ± median absolute deviation across 11 shuffled samples in each of two series.

| Revision and route | Ordinary build | Compact build | Extra time |
|---|---:|---:|---:|
| [Before](../bench/basics/startup-before.json) · x86-64 | 66.161 ± 0.460 / 66.174 ± 0.126 | 68.744 ± 0.538 / 68.662 ± 0.325 | 3.90% / 3.76% |
| Before · direct AVX2 | 35.172 ± 0.307 / 35.344 ± 0.378 | 38.051 ± 0.251 / 38.510 ± 0.829 | 8.19% / 8.96% |
| [After](../bench/basics/startup.json) · x86-64 | 65.940 ± 0.463 / 65.730 ± 0.202 | 66.669 ± 0.442 / 66.970 ± 0.857 | 1.11% / 1.89% |
| After · direct AVX2 | 34.807 ± 0.158 / 35.073 ± 0.137 | 35.709 ± 0.105 / 35.875 ± 0.344 | 2.59% / 2.29% |

All source, header, assembly and overlay hashes matched the [original motion run](../bench/compact/result.json), with 793 oracle cases passing per route. After the change the shared binary took 121.118 ± 1.125 / 120.802 ± 1.093 µs per frame pair on baseline x86-64 and 61.547 ± 0.527 / 61.511 ± 0.262 µs on direct AVX2. These timings describe the motion workload with warm caches. The typed fixtures establish correctness only. No native ARM, Rust or Go timings were taken.

### Combined kernel skill smoke test

Under [ADR-0051](adr/0051-kernel-grammar.md), three fresh GPT-6.3 Astra and three GPT-6.2 Sol authors received the same [frozen brief and combined skill](../bench/basics/skill/freeze.json). [All six first submissions](../bench/basics/skill/results.json) preserved the four required signatures, including a grouped u32 sum and named u8, f64 and u64 kernels. Each matched the reference assembly per route and passed all 520 [caller checks](../bench/basics/skill/caller.c) on each of x86-64, AVX2 auto and QEMU AArch64. No retries were allowed.

The skill used 128 o200k / 127 cl100k tokens. Every submission used 65 source tokens and 363 visible protocol tokens including the skill, brief, prompt, normalized commands, reply and closing on either tokenizer. This [one-brief test](../bench/basics/skill/README.md) had no comparison arm. It measures neither discovery nor billing, and cannot establish general reliability or savings against another guide.
