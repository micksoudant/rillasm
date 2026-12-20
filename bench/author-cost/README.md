# Does shorter source save tokens on the first task?

On this single native function the two RillASM programs used **131 source tokens** together. Rust used **217**. Counting each visible prompt and reply instead, the two RillASM sessions used **830** tokens and Rust used **597** on o200k_base. The RillASM prompt included a native guide and the Rust prompt assumed the model already knew Rust. All four first attempts passed. This is a feasibility study of those workflows on 2.0.0, with no 2.1 candidate.

## Authoring

Each author received the language line, [the same new brief](task.txt) and, for RillASM, the [native guide](../../skills/rillasm/NATIVE.md). Four fresh sessions, one per cell. No tools, repairs, prior project context or compiler feedback. The library function computes the sum of squared excesses above an inclusive threshold. A single term can reach 2³². Source snippets include the final newline.

| Author and submission | Source | Prompt | Reply | Prompt + reply |
|---|---:|---:|---:|---:|
| GPT-6.3 Astra · [RillASM](astra.ra) | 63 | 318 | 90 | 408 |
| GPT-6.3 Astra · [Rust](astra.rs) | 100 | 155 | 136 | 291 |
| GPT-6.2 Sol · [RillASM](sol.ra) | 68 | 318 | 104 | 422 |
| GPT-6.2 Sol · [Rust](sol.rs) | 117 | 155 | 151 | 306 |

Counts above use o200k_base. With cl100k_base the two Sol replies each cost one extra token. Everything else matches. The reply includes the code, separator and requested [feedback](feedback.json). The source column is already included. The visible prompt plus just the code costs 767 vs 527 across both authors, so feedback alone does not explain the difference. Counts exclude system instructions, model reasoning and transport metadata. Selection, discovery, debugging and reuse require a larger study.

Both RillASM authors relied on the integer promotion rules. They asked for block-local declarations and C interoperability examples. Adding examples has a cost. Test retrieval on demand against sending a longer card. The Rust authors mentioned target features and the maximum square. The harness explicitly checks that square.

## Native results

| Draft | Object bytes | Build ms | Batch ms |
|---|---:|---:|---:|
| Astra · RillASM | 1,072 | 56.61 ± 0.32 | 3.621 ± 0.018 |
| Astra · Rust | 1,176 | 36.85 ± 0.16 | 3.673 ± 0.017 |
| Sol · RillASM | 1,040 | 59.50 ± 0.54 | 4.509 ± 0.018 |
| Sol · Rust | 1,232 | 41.13 ± 0.17 | 2.621 ± 0.020 |

Median ± median absolute deviation. Six fresh builds after warmup per draft, alternating order within model. The same optimized C caller links separately. Twelve timed batches per draft after correctness runs, each with 2,048 calls over 4,096 samples, eight thresholds, one warm buffer and fixed alignment. The Astra timings are close. Sol's Rust version ran faster. Repeated timings do not increase the number of independent authors.

[The plan](plan.txt), task, guide and [reference caller](check.c) were fixed before submissions. The [raw report](results.json) includes their hashes. Each executable passed 384 value and input-preservation cases. Both deliberately faulty implementations built and returned the expected failure code, one omitting equality and one truncating the square. The backing buffer cannot detect every invalid read. This exercise has no memory safety, whole-application or general agent productivity conclusion.

## Replay

From the checkout containing this study, run `taskset -c 10 python3 -B bench/author-cost/replay.py`. Use a valid single logical CPU and trusted source. The [script](replay.py) rebuilds the submissions, checks both controls and emits new JSON. It does not call any models. Keep assertions enabled for the C caller. Use the original release compiler and native guide at [9c8048e](https://github.com/micksoudant/rillasm/tree/9c8048e15d1af2e76d3ac4cb506dab647fba0b2c) when replaying on newer versions.

Measured on one Linux x86-64 Ryzen 9 7940HS with Python 3.14.10, GCC 16.2.1, rustc 1.100.1, Node and js-tiktoken. Both target baseline x86-64. Rust uses the 2021 edition, optimization and abort on panic. RillASM uses the default optimized application path through GCC. The results are a baseline for planning and the exposed task is now retired from blind comparisons.
