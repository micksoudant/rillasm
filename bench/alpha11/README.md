# Alpha 11 · What should a native agent read first?

The [alpha 10 compiler](https://github.com/micksoudant/rillasm/tree/5b9c38d8c81d37236567e9f42a93ff197f758c3e) was held fixed for all guide trials. We tested the cost of writing correct, small Linux x86-64 units, including deliberate widening and wrapping. A separate experiment tested whether deferring imports could reduce CLI latency. [ADR-0085](../../docs/adr/0085-native-authoring.md) and the [ledger](../../docs/LEDGER.md) record the decision.

## Authors and tasks

Each task and guide combination had a fresh GPT-6.3 Astra (suffix 1) and GPT-6.2 Sol (2) author. Each received the [brief](brief.txt), one guide and one task. An opaque command compiled the submission and ran an independent [oracle](verify.py). The limit was three drafts. All 44 sessions succeeded on the first attempt. No sessions were dropped. The [trial archive](trials.json) contains every guide, draft and reply. These tasks are now regression inputs.

- [Product](product.txt) checks all byte pairs for carry and wrap, plus signed differences and products across eight unsigned 16-bit boundaries.
- [Energy](energy.txt) checks 105 buffers, including empty input, 65,535 squared, and 1,000 readings. Check adjacent differences at 299, 300 and 301, and verify inputs after each call.
- [Queue](queue.txt) tests an eight-key table over 24 rounds including replacement, clears, absent keys, signed tag extremes and full unsigned 32-bit products.
- [Span](span.txt) first appeared after D was frozen. It combines signed subtraction across both extremes with an unsigned square.
- [Flags](flags.txt) first appeared after E was frozen. It exercises comparison precedence, negative numbers against an unsigned bound, and shifting an input byte by 40 bits.

| Guide | Tasks | Sessions | Guide tokens | Final source | Counted cost |
|---|---|---:|---:|---:|---:|
| A · General application | All | 10 | 315 | 867 | 6,077 |
| B · Short native | First four | 8 | 185 | 757 | 3,883 |
| C · B with width examples | First three | 6 | 214 | 540 | 3,078 |
| D · Compact pointer example | All | 10 | 144 | 835 | 4,335 |
| E · Reviewed native card | All | 10 | 158 | 802 | 4,442 |

The table uses o200k_base. [Both tokenizers](tokens.txt) include the brief, task, guide, reconstructed shell command text including submitted source, and replies. They exclude directory prefixes, tool metadata, private reasoning and feedback. Authors received the guide directly. Selecting it from a catalog costs additional tokens. On these ten sessions the break-even routing overhead against A was 163.5 o200k tokens per session. Reading both in full would cost more than A alone.

On the first three tasks, B to C reduced final source from 584 to 540 but raised counted cost from 2,948 to 3,078. Authors asked about pointer access, void returns and when a cast widens a product. D used a scaled pointer sum and early return to demonstrate several rules together. Review caught a missing upper bound in D and a misleading implication about C precedence. E guards both ends, states bitwise precedence, and adds a private expression example requested by query authors. It costs 107 extra counted tokens over D across all ten sessions. On flags alone A to E cut counted tokens from 1,150 to 836 with identical aggregate source cost. Open questions include empty ranges, field updates and mixed-sign comparisons.

The [native checks](../../tests/test_app_width.py) codify why cast placement matters. Squaring 65,535 without widening first can give −131,071 before conversion. A wider result type alone cannot repair the product. The oracle rejected intentionally unwidened product, energy, queue and span controls. No author required new syntax or a diagnostic to pass these cases.

## Code generation and builds

The [initial run](replay.txt) compares A through D on the first three tasks and A, B and D on span, using alpha 10. The [final run](final.txt) compares A and E on all five tasks plus D on flags, using alpha 11. Both runs use six alternating rounds of fresh O3 object builds and [native workloads](native.c). Verify the oracle at O1 and O3 before measuring and require matching workload checksums. Rows report session, round, object bytes, SHA-256 prefix, build ms, native ms and checksum. Compare within each run. Host load changed between series.

On alpha 11, six of ten A/E pairs yielded identical objects. E won 25 of 60 builds and 31 of 60 native timing pairs. Sol's flags and queue objects each grew by 16 bytes. Its queue median rose from 3.16 to 3.49 ms. Astra's queue object shrank from 2,720 to 2,184 bytes. No consistent runtime or build advantage follows from the card.

The [baseline profile](build.txt) measures eight repeats on a small unit and 80 renamed copies of that unit. Fresh processes used either source only or a checked bytecode cache made with `prepare`. In-process translation, standalone GCC and process measurements overlap and cannot be summed. Translation alone took a median 0.31 ms for the small unit, 17.10 ms for the generated source. Native batch checks on the small unit amortized startup over eight jobs. This experiment measured no application linking and did not flush OS caches.

## CLI change in isolation

Eight more fresh authors used the same D guide and one of two incomplete units. The supplied `./context` command printed the result of `rill app context quote unit.ra` or `rill app context readDiff unit.ra`. [All answers](query/trials.json) passed the first time and produced identical object bytes across both compiler versions. Authors inferred expression-bodied functions from the caller and asked for a private example. [Counts](query/tokens.txt) include the command and context as well as the submission. Authors did not have to discover how to query a project.

The [timing experiment](query/measure.py) compares identical input and output on the rate unit in fresh processes. Commands alternate first position in each pair. The check and object build include the helper. The error case omits it. Compare each command against its own baseline. [Raw milliseconds](query/timing.txt) include ten pairs per case and mode. Alpha 11 won all pairs for text and JSON context, symbols, checks and missing-name diagnostics. Median text context took 35.1% less time without local bytecode and 40.3% less with prepared bytecode. Prepared object builds were 0.3% slower by median. These data cover one small project on one machine.

## Reproduce

Use two checkouts. Set `BASE` to alpha 10 and run from the alpha 11 root. Measurements used a Linux x86-64 Ryzen 9 7940HS on logical CPU 10, Python 3.14.10 and GCC 16.2.1. Use Node 26 and js-tiktoken for counts. Change CPU affinity as necessary. The replay executes the checked-in author programs. The summary reads recorded measurements and prints median, min and max.

```sh
node bench/alpha11/count.cjs
node bench/alpha11/query/count.cjs
taskset -c 10 python3 -B bench/alpha11/profile_build.py "$BASE/rill"
taskset -c 10 python3 -B bench/alpha11/replay.py "$BASE/rill"
taskset -c 10 python3 -B bench/alpha11/replay.py "$PWD/rill" final
taskset -c 10 python3 -B bench/alpha11/query/measure.py "$BASE/rill"
python3 -B bench/alpha11/summary.py
```
