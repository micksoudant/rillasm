# Does an optional kernel card help across edits?

The focused guide cost 2,152 visible tokens for eight correct stages on o200k_base. The v2.0.0 guide cost 2,314 for six. Two failed stages came from the same author repeating an export prefix. Optimized Rust cost 3,460 for eight. Rust used the fewest tokens for first use and built both clean and changed projects faster. Keep the existing guide until a separate test establishes transfer.

## Experiment

The [freeze commit](https://github.com/micksoudant/rillasm/commit/d648eb6) records the [manifest](SHA256SUMS). Read the [plan](frozen/plan), [instructions](frozen/prompt), [retired tasks](frozen/tasks.json), [original](frozen/original), [focused](frozen/short) and [Rust](frozen/rust) guides. The focused card changes content and length together, including the implicit export prefix. Only the optional guide payload differs between RillASM arms. The operator replaced ID with the session number in the instructions for the [broker](frozen/desk.py). Every author could fetch the guide and either file on demand, submit full files and retry a failed compile once. A successful build advanced immediately. The hidden caller gave no feedback.

One row is one fresh session with two consecutive tasks. Numbers are o200k_base / cl100k_base including the prompt, requests, replies and feedback. Totals for failed work remain in the numerator. The [ledger](../../docs/LEDGER.md) gives cumulative results and [costs](costs.json) separate categories and elapsed seconds from first broker call to last reply. Timings overlap across sessions. [Feedback](feedback.json) was collected after the final submission.

| Log | Model | Guide | First use | Repair | Handoff | Follow-up |
|---|---|---|---:|---:|---:|---:|
| [1](1/log.json) | Astra | Original | 377 / 375 | 217 / 216 | | |
| [2](2/log.json) | Sol | Focused | 346 / 343 | 224 / 223 | | |
| [3](3/log.json) | Astra | Rust | 330 / 331 | 561 / 567 | | |
| [4](4/log.json) | Sol | Original | 379 / 377 failed | 204 / 204 failed | | |
| [5](5/log.json) | Astra | Focused | 340 / 337 | 210 / 209 | | |
| [6](6/log.json) | Sol | Rust | 343 / 342 | 595 / 597 | | |
| [7](7/log.json) | Sol | Original | | | 280 / 278 | 279 / 276 |
| [8](8/log.json) | Astra | Focused | | | 314 / 313 | 199 / 196 |
| [9](9/log.json) | Sol | Rust | | | 619 / 622 | 212 / 214 |
| [10](10/log.json) | Astra | Original, fallback | | | 312 / 310 | 266 / 265 |
| [11](11/log.json) | Sol | Focused | | | 349 / 347 | 170 / 168 |
| [12](12/log.json) | Astra | Rust | | | 593 / 593 | 207 / 209 |

Recipients 7–12 inherited sources from 1–6 respectively, except [10](10/inherit.json) used the [reference](frozen/reference.rk). One chain per direction per arm limits interpretation. The requirement to resubmit full files increases the cost of longer programs. No one retried. Both original guide implementers asked about comparison masks. Both focused implementers asked about conditionals. All four RillASM recipients asked about saturation.

Each request stores the canonical shell arguments and, for submissions, the complete here-document. Prefix with `python3 work/desk.py ` to count. The launcher supplied STUDY, RILL and tool paths. Split the new brief from the previous compilation result. Count each event once, including final feedback with the second task. Source tokens are a separate subtotal on changed files. Exclude shell quoting differences, transport, tool wrappers, reasoning, system instructions, provider context replay and operator work. These are visible token estimates. The broker reused a mutable dictionary, so the first submission’s cached `files` in every log includes the second submission. Preserve raw logs. Replay reconstructs from requests and starting sources. Review verified all retrievals and signatures independently. Never reuse this broker unchanged for retries.

## Native results

Six rotated and reversed rounds after warmup. Medians ± median absolute deviation in milliseconds. One Linux x86-64 Ryzen 9 7940HS, CPU 10. The [samples and disassembly](native.json) include both object sizes and child peak RSS in KiB. See [measure.py](measure.py) for exact scope.

| Recipient | Clean | One file changed | Final batch |
|---|---:|---:|---:|
| 7 | 108.14 ± 4.25 | 57.05 ± 0.75 | 1.031 ± 0.007 |
| 8 | 114.17 ± 2.74 | 59.38 ± 1.77 | 1.640 ± 0.132 |
| 9 | 81.83 ± 2.29 | 45.12 ± 0.39 | 1.608 ± 0.027 |
| 10 | 107.31 ± 1.44 | 58.95 ± 1.51 | 1.442 ± 0.007 |
| 11 | 112.96 ± 0.67 | 59.94 ± 2.98 | 1.516 ± 0.006 |
| 12 | 80.54 ± 1.05 | 44.51 ± 1.04 | 1.641 ± 0.081 |

Clean builds compile both stage-three files in separate processes with fresh outputs and warm filesystem caches. An external Python driver compares source bytes against a supplied snapshot under fixed flags and tools. Unchanged checks took 53–68 µs at the median with no compiler launched. Edited builds include detection and rebuilding credits only. Source writes, driver startup and linking excluded. Every edited object pair matched a clean stage-four rebuild. RSS is the maximum reported by wait4 for either compiler job. The batch runs 1,024 bill and rebate pairs on 4,096 elements after the C checks. All final checksums matched. All six final projects have XMM instructions. Recipients 8 and 11 produced identical files, so timing differences illustrate noise. Only immediate guards and input preservation were checked. No general safety or speed inference follows.

## Replay

From the repository root with trusted sources, Linux x86-64, GCC, GNU binutils, Python 3.10+, rustc, Node and js-tiktoken 1.0.21 available, select an allowed logical CPU. Keep Python assertions enabled. The holdout has only a digest here until retired.

```sh
set -eu
d=$(mktemp -d)
git archive 9c8048e15d1af2e76d3ac4cb506dab647fba0b2c rill compiler | tar -xC "$d"
export RILL="$d/rill"
cd bench/matched21
sha256sum SHA256SUMS
grep -v '  frozen/holdout$' SHA256SUMS | sha256sum -c -
sh frozen/check.sh
python3 -B replay.py
python3 -B tokens.py > "$d/costs.json"
cmp costs.json "$d/costs.json"
taskset -c 10 python3 -B measure.py > "$d/native.json"
```

Expect only session 4 to fail twice with `rill_rill_bill`. Inspect the declared argument types too. Symbol checks alone cannot prove the ABI. Compare distributions, as elapsed times vary.
