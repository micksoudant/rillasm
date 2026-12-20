# Does the guide transfer to a separate kernel library?

The [reserved task](../frozen/holdout) required two exports, a squared-distance sum and a mask. Its digest was committed before the [first study](../README.md). The [second manifest](SHA256SUMS) was frozen before recruiting six fresh authors. A reviewer replayed one positive and five negative controls. The [plan](plan), [instructions](prompt), [broker](broker.py) and [feedback](feedback.json) preserve the design. Both tasks are retired.

| Submission | Guide | Source | Visible | Object bytes | Build ms | Batch ms |
|---|---|---:|---:|---:|---:|---:|
| [Sol 1](1.json) | Original | 77 / 76 | 491 / 488 | Failed ABI | — | — |
| [Astra 2](2.json) | Focused | 67 / 65 | 439 / 434 | 1,584 | 53.87 ± 0.60 | 3.201 ± 0.005 |
| [Sol 3](3.json) | Rust | 234 / 233 | 526 / 525 | 2,184 | 45.79 ± 3.62 | 1.781 ± 0.006 |
| [Astra 4](4.json) | Original | 59 / 59 | 468 / 466 | 1,576 | 52.83 ± 0.85 | 3.848 ± 0.012 |
| [Sol 5](5.json) | Focused | 67 / 65 | 441 / 436 | 1,584 | 54.54 ± 1.28 | 3.202 ± 0.013 |
| [Astra 6](6.json) | Rust | 215 / 214 | 507 / 506 | 2,184 | 41.41 ± 0.65 | 1.787 ± 0.009 |

Counts give o200k_base / cl100k_base using the first study’s exclusions and the actual `python3 work/probe.py ` prefix. All RillASM authors requested their assigned guide. Neither Rust author did. All six compiled on first submission. Sol 1 exported `rill_rill_drift` and `rill_rill_flag`, costing the original group one success. The other five passed manual interface review, symbol checks and the [oracle](oracle.c) at 14 lengths and nine thresholds. The original guide cost 959 / 954 tokens per correct answer, focused 440 / 435 and Rust 516.5 / 515.5. Both original-group export mistakes across studies occurred with Sol. The sample cannot separate model effects, guide length and individual examples.

The [results](results.json) include time from first broker call through final compiler feedback, compiler peak RSS, disassembly, object hashes and native samples. Same machine and flags as the first project. Median ± MAD over six rounds after warmup. Each batch executes 1,024 pairs of calls with 4,096 elements. The focused authors produced identical source. They built slightly slower and ran faster than the one correct original. Rust built and ran fastest with larger objects. The guide is optional for unsigned kernels with given C signatures. Reading both guides together and selecting guides from a repository were untested.

## Why did the first project run slower?

The [crossover](../crossover.py) links each stage-four bill object from recipients 7 and 8 against both credits objects after verifying the original hashes. All combinations passed the original oracle and checksum. The [16 rotated and reversed rounds](../crossover.json) after warmup give the following batch times in ms.

| Bill expression | Credits 7 | Credits 8 |
|---|---:|---:|
| 7 · comparison multiplied by quantity | 1.046 ± 0.009 | 0.992 ± 0.014 |
| 8 · conditional around product | 1.595 ± 0.011 | 1.541 ± 0.009 |

The slowdown follows bill in both pairings. In [disassembly](../native.json) the first loop masks quantity before multiplication. The second expands masks across wider lanes with additional unpack operations. This is a candidate for an isolated lowering experiment. No backend change follows from these two expressions.

## Replay

Follow the [parent setup](../README.md#replay) and stay in bench/matched21. With CPU 10 available, run the following.

```sh
taskset -c 10 python3 -B crossover.py > "$d/crossover.json"
cd signal
sha256sum -c SHA256SUMS
sh check.sh
taskset -c 10 python3 -B run.py > "$d/signal.json"
```
