# Does adding a function change the cost of its neighbor?

An independent reviewer noticed that [stream dispatch](../../compiler/emit.py) at `ac549d5` requires a one-function file. We tested the same reduction alone and alongside an unrelated exported dot product. The common caller invokes only `rill_main`.

```text
u64=x*x
dot xy=x*y
```

Run `taskset -c 4 python3 -B bench/review/probe.py` on Linux x86-64 with AVX2, Git history, tar, GCC, GNU as, Node with js-tiktoken 1.0.21, Python and executable temporary storage. Select an available CPU. The [probe](probe.py) archives the measured compiler and [caller](../energy/caller.c) from Git. It sets each target explicitly, records the generated assembly digest, renames the exported symbols to link four objects together and runs the same caller twice. Each run checks two input patterns against a scalar sum, warms once, rotates the order through 12 measured batches at each of 16 sizes and checks each batch. No compiler or driver change is tested.

## Observation

[Recorded data](result.json) on one Ryzen 9 7940HS, Linux CPU 4, GCC 16.2.1. Median ± median absolute deviation in ns per call for 65,536 bytes.

| Target | Alone | With unrelated export | Time ratio |
|---|---:|---:|---:|
| x86-64 | 2,164 ± 213 | 8,652 ± 131 | 4.00× |
| x86-64 repeat | 1,449 ± 55 | 6,763 ± 101 | 4.67× |
| AVX2 | 1,206 ± 24 | 6,181 ± 160 | 5.13× |
| AVX2 repeat | 770 ± 14 | 5,343 ± 43 | 6.93× |

On both targets, direct emission succeeded for the single function and failed for the pair. Auto emission for the pair lost the packed multiply-add instruction and routed the stream sum through GCC. The CLI's implicit target also depends on the number of declarations. By fixing the target and caller we isolated the loss in kernel performance from that default change and from different program drivers. The exact ratio varies with size, placement and host conditions. Compare within each run. Some tiny cases favored the pair. There is no measured fix or whole-program speedup here.

Next compare separately compiled objects and mixed files against independent callers that exercise every export. Check both declaration orders, implicit and explicit targets, direct-only and fallback functions together, tail bounds, register use, executable linkage and unavailable toolchains. Require the same output, symbols and eligible per-function code before timing. Measure build cost too.

## A separate syntax question

How should an agent compose a wrapping byte rescale with a widened sum of squares? The probe counts these strings with final newlines on source and no trailing newline on commands.

| Approach | Source o200k / cl100k | Build command | Total |
|---|---:|---|---:|
| Current flat `u64=(x*3+1&255)*(x*3+1&255)` | 19 / 19 | `./rill build a.rk -o p` | 29 / 29 |
| Proposed binding `y:u8=x*3+1` then `u64=y*y` | 14 / 15 | `./rill build a.rk -o p` | 24 / 25 |
| Two existing programs `:=x*3+1` and `u64=x*x` | 12 / 12 | Proposed `./rill build a.rk b.rk -o p` | 25 / 25 |

The last two approaches are speculative. Existing separate programs can run as a shell pipeline, which also involves two processes. The table excludes creating or discovering files, prompts, retries, testing and execution. A one-token difference on one tokenizer cannot choose a grammar. Try multiple consumers of an intermediate, including uses that still need the original input. See [ADR-0065](../../docs/adr/0065-adversarial-review.md).

## Alpha 1 follow-up

The compiler now chooses the backend per export. [Follow-up samples](after.json) compare the pinned old mixed file, the revised mixed file and the revised standalone function under one C caller per target. The measured `rill_main` object bytes match between the new pair and the new standalone version. Both mixed files retain `rill_dot`. The [ledger](../../docs/LEDGER.md) reports timing spread, build cost and short-input regressions.

Run `taskset -c 4 python3 -B bench/review/after.py` with the same prerequisites and GNU nm and objcopy. It rotates three arms for nine measured batches following warmup, reversing order in the repeat. It also checks nine timed builds per arm separately. The [independent tests](../../tests/test_mixed.py) call every export, cover maps and sums and check both successful and rejected backend combinations.
