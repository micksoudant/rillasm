# RillASM 0.1 measurements

Four small u32 kernels ran on an AMD Ryzen 9 7940HS with GCC 16.2.1. Most timings were close to optimized C. The clearest gain came from a checksum that permits a multiplication to move outside a sum. The results are specific to this workload and CPU.

## How many tokens does an agent write?

| Function | Compact RillASM | Explicit RillASM | Python | C | Direct assembly |
|---|---:|---:|---:|---:|---:|
| Dot product | 12 | 28 | 25 | 67 | 904 |
| Scaled addition | 22 | 41 | 36 | 68 | 869 |
| Squared distance | 19 | 35 | 30 | 81 | 1,002 |
| Checksum | 21 | 33 | 29 | 71 | 858 |
| **Total** | **74** | **137** | **120** | **287** | **3,633** |

The table uses o200k_base. cl100k_base gives the same source counts and 3,805 assembly tokens. Compact RillASM used 38% fewer source tokens than these Python implementations and 74% fewer than C. The shorthand and explicitly typed sources produced identical direct assembly in all four cases.

The [script](bench/tokens.cjs) counts independent function definitions without shared headers, prompts or explanations. The Python examples use built-ins and lists with explicit wrapping and assume valid equal lengths. The C functions use restrict and fixed-width types. Assembly includes directives, labels, unrolling and tail code. Different formatting, libraries and tasks can change the ranking.

**Context matters.** Loading the entire SKILL.md once adds 356 o200k_base tokens or 355 cl100k_base tokens. For these four examples the 46-token saving over Python alone would not repay that overhead in a fresh session. The source counts exclude reference lookups, diagnostics and retries. No claim about total agent cost or a universally shortest syntax follows from this sample. [Raw counts](bench/tokens.jsonl)

## How fast is the generated code?

Median nanoseconds per element, lower is better. C is a separate hand-written implementation compiled with GCC -O3. GCC means RillASM lowered through C. Direct columns vary the number of eight-element vectors in one unrolled iteration. Direct ×4 is the fixed default when the direct path is enabled.

| Kernel | Elements | C | GCC | Direct ×1 | ×2 | ×4 | ×8 |
|---|---:|---:|---:|---:|---:|---:|---:|
| dot | 31 | 0.09595 | 0.10014 | 0.08458 | 0.08212 | 0.08901 | 0.10403 |
| dot | 4,096 | 0.04475 | 0.04490 | 0.04466 | 0.04401 | 0.04469 | 0.04433 |
| dot | 262,144 | 0.07376 | 0.07340 | 0.07259 | 0.07247 | 0.07250 | 0.07462 |
| mix | 31 | 0.09810 | 0.09751 | 0.09629 | 0.08377 | 0.08941 | 0.08942 |
| mix | 4,096 | 0.08485 | 0.08417 | 0.08388 | 0.08360 | 0.08348 | 0.08395 |
| mix | 262,144 | 0.10377 | 0.10689 | 0.10595 | 0.10733 | 0.10664 | 0.10796 |
| distance | 31 | 0.10277 | 0.10285 | 0.10235 | 0.09250 | 0.09893 | 0.10277 |
| distance | 4,096 | 0.04525 | 0.04479 | 0.04470 | 0.04450 | 0.04670 | 0.04421 |
| distance | 262,144 | 0.07315 | 0.07309 | 0.07275 | 0.07241 | 0.07267 | 0.07310 |
| checksum | 31 | 0.10946 | 0.10947 | 0.08896 | 0.08210 | 0.09578 | 0.09579 |
| checksum | 4,096 | 0.03573 | 0.03594 | 0.02796 | 0.02271 | 0.02213 | 0.02328 |
| checksum | 262,144 | 0.03978 | 0.03949 | 0.03671 | 0.03607 | 0.03625 | 0.03666 |

At 4,096 elements, direct ×4 delivered **1.61× the checksum throughput** of [the straightforward C loop](bench/baseline.c). Modular arithmetic allows factoring out the fixed multiplier. A [second C implementation](bench/factored.c) with that change took 0.02800 ns per element, narrowing the advantage to **1.27×**. At 262,144 elements that control took 0.03629 ns per element, essentially tied with direct ×4. For scaled addition at 262,144 elements the direct ×4 version took about 3% longer than C. Tiny differences are sensitive to noise.

### Measurement conditions

- [Raw samples](bench/results.json) include the compiler flags, CPU, all nine samples, medians and the lowest observed RillASM variant. All native routes target x86-64 with AVX2. No fast math or link-time optimization.
- The [harness](skills/rillasm/scripts/tune.py) uses a native C loop and monotonic clock. It pins the timing thread to logical CPU 0, warms each variant once and shuffles candidate order per round. Each sample calls a separate function at least four times, targeting two million elements. The repeated arrays favor warm caches. The timings include call overhead and exclude compilation, setup and validation.
- All variants, including both C controls where applicable, first passed a separate Python lane evaluator on 78 lengths, including zero and vector boundaries. The test suite also checks random expressions, output sentinels, invalid programs, process I/O, ABI linkage and arithmetic traps. A separate agent used the skill to build a squared-distance kernel and checked five variants against an independent C calculation for every length from 0 to 4,096.
- The best of five measured variants can look artificially favorable. The comparisons above use the fixed ×4 setting. Repeat measurements on fresh data before relying on small gains. No population-level inference or universal performance guarantee is intended.
