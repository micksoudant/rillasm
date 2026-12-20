# Restoring a fixed interface after a width change

The [frozen plan](plan.md) compares the original 2.1.0 error against an appended prefix from the supplied baseline. The starting files are syntactically valid but disagree with a frozen contract. Each participant sees the same short skill, failed check and optional signature command. They cannot see the previous expression. The first example requires widening before multiplying. The second requires a byte map with a scalar and the original parameter order.

## Observations

Eight fresh sessions, one author per model, case and variant. Both groups produced four correct first repairs in four submissions. Every baseline author looked up the signature. Every candidate author used the diagnostic directly. No retries, exclusions or missing sessions. The agent instructions limited access by protocol. The trial does not measure discovery in an unrestricted environment.

| Task | Model | Control ID → candidate ID | Recovery o200k / cl100k | Including feedback o200k / cl100k |
|---|---|---|---|---|
| Sum | GPT-6.3 Astra | 1 → 3 | 330 / 327 → 318 / 315 | 375 / 372 → 373 / 370 |
| Sum | GPT-6.2 Sol | 4 → 2 | 330 / 327 → 318 / 315 | 394 / 390 → 382 / 379 |
| Map | GPT-6.3 Astra | 7 → 5 | 341 / 339 → 330 / 328 | 395 / 392 → 371 / 369 |
| Map | GPT-6.2 Sol | 6 → 8 | 341 / 339 → 330 / 328 | 415 / 412 → 411 / 408 |

The recovery saving of 46 tokens in each encoding comes from avoiding a command. Each corrected line cost the same in both variants. A shorter invocation or previously known contract could eliminate the advantage. [Feedback](feedback.json) included requests for the expected interface, clearer widening and wrapping explanations and a clearer label for the prefix. These are hypotheses. No guide change follows from this sample.

[Events](events.json) record normalized public requests and exact broker output in ID order. [Counts](costs.json) use js-tiktoken 1.0.21, counting each request and response separately, the [prompt](prompt) with ID substituted and its final newline removed, and the final author report. Exclude shell quoting variations, progress messages, system context, hidden reasoning, provider replay and transport. No billing estimates or author elapsed times are available. The [broker](desk.py) logs after each response, so a process interruption could lose a submission. Retire both briefs.

## Replay

From this directory at the original experiment commit with full Git history, Python 3, Node, js-tiktoken, GCC and tar on Linux x86-64, run the following.

```sh
sha256sum -c SHA256SUMS
node tokens.cjs | cmp - costs.json
python3 -B replay.py
```

[Replay](replay.py) uses a private temporary directory and the full pinned 2.1.0 commit. It replays every recorded request, checks replies and identical final files within each case, compares emitted headers, C and native objects across versions, and links a [C caller](oracle.c) to the emitted C at O0 and O3 and to each native object. It checks lengths 0–257 and rejects calculations with a narrowed product or a cap applied before wrapping. Two objects were 1,912 and 2,184 bytes. Identical machine code gives no evidence of improved runtime.

[Native samples](native.json) include ten alternating order measurements after one warmup per command and variant. Each pair is wall time in ms and child peak RSS in KiB from wait4. The Python parent can set an RSS floor. The process is unpinned. Variance and import costs limit interpretation. These timings concern the sum task only.

| Command | 2.1.0 median ms (range) | Initial candidate median ms (range) |
|---|---|---|
| Rejected check | 33.06 (27.81–43.97) | 32.81 (27.74–36.61) |
| Separate signature | 29.93 (28.23–41.96) | 31.38 (27.54–53.11) |
| Accepted check | 31.78 (29.45–40.16) | 30.51 (28.30–43.52) |
| Native object | 76.82 (72.73–89.28) | 77.44 (71.92–93.80) |
| Rejected with 1 MiB whitespace | 36.14 (34.81–46.82) | 44.55 (42.98–49.83) |
| Accepted with 1 MiB whitespace | 39.87 (35.34–52.60) | 37.56 (36.15–47.52) |

The whitespace stress case exposed extra cost in splitting the baseline. Retain the first measurements for the follow-up. There is no claim of faster builds.

## Follow-up · 2026-12-21

The initial checkpoint is `67c7a6b`. Its hash manifest applies at that commit. The revised compiler drops the baseline after comparing signatures and splits validated source without capturing separators when looking up a declaration. Patch application still preserves the exact line endings. All eight original transcripts replayed unchanged. See [final samples](optimized.json) for the repeated measurements. The two runs had different host load. Compare variants within a run.

| Command | 2.1.0 median ms (range) | Revised candidate median ms (range) |
|---|---|---|
| Rejected check | 40.27 (33.49–54.31) | 40.75 (36.04–54.83) |
| Separate signature | 36.80 (29.66–87.54) | 35.51 (29.34–53.41) |
| Accepted check | 40.64 (32.72–56.80) | 39.42 (33.57–63.62) |
| Native object | 109.28 (92.79–129.86) | 108.06 (86.13–126.07) |
| Rejected with 1 MiB whitespace | 48.32 (39.81–73.68) | 43.82 (38.73–53.48) |
| Accepted with 1 MiB whitespace | 37.62 (34.59–42.95) | 38.87 (34.59–47.48) |

A [new frozen task](confirm/plan.md) asked four fresh authors to preserve a scalar product while restoring a widening sum. Its baseline has mixed CR, LF and CRLF endings and 1 MiB of padding. The broker saved drafts before compilation. All four passed on their first submission, with the same 15-token line. The two controls requested sig and both candidate authors skipped it. No exclusions or timeouts. [Feedback](confirm/feedback.json) included requests for a worked example and a suggested replacement line. Neither was adopted. Retire this task too.

| Model | Control ID → candidate ID | Recovery o200k / cl100k | Including feedback o200k / cl100k |
|---|---|---|---|
| GPT-6.3 Astra | 1 → 3 | 325 / 323 → 315 / 313 | 364 / 362 → 360 / 357 |
| GPT-6.2 Sol | 4 → 2 | 325 / 323 → 315 / 313 | 391 / 388 → 379 / 376 |

[Verification](confirm/verify.py) checks all [requests](confirm/events.json), draft identity, generated files, the [oracle](confirm/oracle.c) across lengths 0–257 and 18 rates, and a deliberately narrowed product. The object was identical at 2,552 bytes. The [isolated extraction](confirm/result.json) of a single signature from this already parsed input took 5.19 ms (4.53–6.49) versus 0.81 ms (0.54–1.51) at the median of 20 alternating pairs after one warmup. This measures a specific helper on a synthetic stress case. It excludes file reads, parsing, startup and code generation. Ordinary rejection and padded success medians rose slightly in the end-to-end rerun. Ranges overlap for every command. There is still an extra scan to produce the hint on mismatch.

Reproduce from this directory at the follow-up commit. Use the same dependencies as above with js-tiktoken available to Node. Check timings for variation and compare artifact hashes on the same toolchain.

```sh
python3 -B replay.py
cd confirm
sha256sum -c SHA256SUMS
node < ../tokens.cjs | cmp - costs.json
python3 -B verify.py
```
