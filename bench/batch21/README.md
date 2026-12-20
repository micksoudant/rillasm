# One Python build loop, two interfaces

Eight fresh authors implemented two scripts. The first reports success for each edit. The reserved task reports diagnostic codes and must keep earlier outputs after rejection. Both tasks are retired. See the [plan](plan), [manifest](SHA256SUMS), [primary](primary), [reserved](reserved), [separate command](standard), [client](candidate) and [suffix](suffix). Each author received one task, one interface and the common suffix. The [ledger](../../docs/LEDGER.md) gives all original comparisons.

All eight first drafts passed their assigned checks. The [oracle](oracle.py) interleaves edits and validates each result before advancing. The [C caller](caller.c) checks lengths 0–35. Controls rejected stale, early-abort, misreporting and eager callers on each task. The study used supplied guides and no tools or retries. The [counts](counts.json) give prompt, reply and source tokens respectively. Source is already part of the reply. Count each visible message once. Reasoning, system instructions, wrappers, service replay and billed usage were unavailable.

| Reply and feedback | Interface | Task | Visible o200k / cl100k | Final script ms |
|---|---|---|---:|---:|
| [A · Astra](replies/A) | CLI | Success | 268 / 265 | 270.21 ± 9.40 |
| [D · Astra](replies/D) | Client | Success | 258 / 255 | 163.19 ± 5.82 |
| [C · Sol](replies/C) | CLI | Success | 272 / 269 | 272.77 ± 11.63 |
| [B · Sol](replies/B) | Client | Success | 258 / 255 | 161.13 ± 5.39 |
| [G · Astra](replies/G) | CLI | Codes | 343 / 343 | 270.85 ± 7.17 |
| [F · Astra](replies/F) | Client | Codes | 334 / 334 | 173.34 ± 5.83 |
| [E · Sol](replies/E) | CLI | Codes | 364 / 363 | 267.87 ± 5.96 |
| [H · Sol](replies/H) | Client | Codes | 348 / 348 | 169.14 ± 7.51 |

All reserved authors staged their own outputs. This bypasses some path protection. Replay only with trusted distinct files. The [production module](../../rillbuild.py) returns a failure reply for a rejected object input and the compiler retains any previous object.

## Build evidence

One Linux x86-64 Ryzen 9 7940HS CPU 10, eight rotated reverse-paired rounds after a warmup. Medians ± MAD. Each [script](timed.py) starts fresh, builds two files and processes three edits. The total includes interpreter startup, imports, process creation, source writes, snapshots and shutdown. Individual request intervals exclude caller setup and teardown. Each object matched the independent command's bytes, checked separately with the C caller. No native runtime was timed. Peak RSS from wait4 cannot measure simultaneous process-tree memory. A handwritten persistent caller remains untested.

The [original data](results.json) used a symlink to v2.0.0 and the frozen prototype. The symlink adds a readlink invocation to each launch. The prototype can misassign replies after interruption. Keep it as historical evidence only. Review led to [refusing reuse](guarded.json) and then [draining unread replies](final.json). Both reruns use real launcher copies and unchanged v2.0.0 compiler files. Use the final run for the table above. No new author sessions or inference from timing differences between runs.

## Replay

From a trusted Git checkout with Python, GCC, Node and js-tiktoken 1.0.21, use a valid CPU. Keep assertions enabled.

```sh
set -eu
d=$(mktemp -d)
git archive 9c8048e15d1af2e76d3ac4cb506dab647fba0b2c rill compiler | tar -xC "$d"
export RILL="$d/rill"
export CLIENT="$PWD/rillbuild.py"
cd bench/batch21
sha256sum -c SHA256SUMS
python3 -B controls.py "$RILL"
python3 -B counts.py > "$d/counts.json"
cmp counts.json "$d/counts.json"
taskset -c 10 python3 -B replay.py > "$d/final.json"
```

Omit CLIENT for the original prototype run. The intermediate guarded run is a recorded development measurement. The final client and original prototype are preserved.
