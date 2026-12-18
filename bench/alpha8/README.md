# Alpha 8 · Do ordered calls help agents?

The motivating bug was `pair(next(),next())`, with a counter initially zero, `next` returning its incremented value and `pair(a,b)` returning `10*a+b`. Alpha 7 produced 21 on native GCC and 12 on WebAssembly Clang. Both were allowed. Alpha 8 specifies 12. This removes a reason for agents to create temporary variables and lets existing code spell the intended order directly.

See [ADR-0082](../../docs/adr/0082-ordered-calls.md), [results](../../docs/LEDGER.md) and [the trial protocol](../../docs/AGENT-TRIALS.md).

## Design

Twenty-four fresh agents received a working directory, the [common brief](brief.txt), a guide and a task. They could write one source file and use an opaque submission command up to three times. Each submission copied the exact draft before invoking [verify.py](verify.py). It compiled a supplied unit and the answer together, linked separate Linux and WebAssembly hosts and compared results against Python for all 256 initial states. A failed submission returned the diagnostic or first mismatch. A successful one returned `PASS`. Both asked-for models ran once per task and condition. Suffix 1 means GPT-6.3 Astra and 2 means GPT-6.2 Sol.

| Arm | Compiler | Guide and feedback |
|---|---|---|
| A | Alpha 7 | All four development authors used manual sequencing and flagged argument or initializer order. |
| B | Alpha 7 | A shorter guide explained separate initializers and narrowing. All four asked whether comparisons give 0 or 1. |
| C | First ordered prototype | Same tasks with ordered calls. All four used nested calls and asked about comparison results. Review found grouped callee, generated kernel and type shadowing defects. |
| D | Fixed candidate | Added the comparison example. All four suggested clarifying how files share declarations. |
| E | Alpha 8 | Explained shared declarations and restored listing guidance. Remaining requests included a cross-file example, an early return, and a clearer boundary for direct calls. |

The [signals](order.txt) and [logbook](log.txt) tasks were used during iteration. The [vault](vault.txt) task was added after the fixes for a fresh A/E comparison. It tests short-circuiting, nested ordering and wrapping while omitting the earlier reminder about redeclarations. Astra needed one baseline repair. Both final agents passed immediately. Sol still used named temporaries on the vault task. The study is small, sequential and exploratory. These exposed tasks are retired for future blind testing.

## Reproduction

Use Linux x86-64, Python, GCC, wasm32 Clang, wasm-ld and Node. Token counts used js-tiktoken 1.0.21. Run from the repository root with that package available. The [saved attempts](trials.json) include all five guide texts, drafts and replies. The token script counts each component separately. The [counts](tokens.txt) include retries but exclude tool commands, environment setup, working directory instructions, internal reasoning and the final feedback. They cannot establish a change in billed token use.

```sh
base=$(mktemp -d)
git archive fb444119d3c163bfb0076dbdd1755451e1f04406 | tar -x -C "$base"
node bench/alpha8/count.cjs
python3 -B bench/alpha8/replay.py "$base/rill"
taskset -c 4,6 python3 -B bench/alpha8/build.py "$base/rill"
python3 -B -m unittest discover -s tests -v
```

[Replay](replay.py) checks passing A/B drafts with alpha 7 and C/D/E with the final compiler. This replays C answers after correcting the prototype and does not recreate the intermediate compiler. It verifies all final submissions at O1 and O3 and compares A/E default objects byte for byte. All [12 comparisons](objects.txt) matched, including both target formats for each model and task. Timing identical binaries cannot establish a runtime gain.

[Build timing](build.py) covers the two successful vault answers per model, using separate processes and fresh output files, no receipts and no linking. Each [row](build.txt) reports elapsed milliseconds. Alternate pair order across eight pairs per model. The pooled median [min–max] was 85.58 [80.64–105.48] ms for A and 86.07 [81.06–111.54] ms for E. The data offers no convincing build speedup.

## Larger application

The [geometry experiment](geometry.txt) uses the private Archipolia 0.9.2 build described in [alpha 6](../alpha6/README.md). Rows contain the compiler label and nanoseconds for each of four views. Both builds use the same game source. The revised compiler changed all six artifacts, but the native replay matched the old compiler across 1,003,800 state values and a 448-value reset check. The new native and web replays agreed too. The native object's GNU size text total changed from 563,678 to 562,607 bytes, the linked wasm module from 598,757 to 599,522 bytes. On the [larger snapshot](../alpha7/README.md), the native text total rose from 3,779,803 to 3,780,069 bytes. These are size tradeoffs. The larger snapshot was compiled only. Neither trial upgraded the live game kit.
