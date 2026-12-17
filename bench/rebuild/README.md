# Blind Skylark reconstruction

Use a fresh context per author. Send [the instruction](instructions.txt) plus the assigned directory, with no inherited conversation or access to the original source by instruction. Both receive the same [pixel and gameplay specification](brief.txt), entry skill, optional full references and eight submissions each. The shell interface is restricted by instruction on a shared filesystem. It provides no isolation against misuse. Use trusted submissions in disposable directories. Public feedback ends at a successful x86-64 build, exact snapshot and SDL dummy run. Hidden tests run afterward on every compiled submission, even when public feedback failed. Stop at first public success or the budget. An edit with an invalid match consumes a turn and leaves the prior source unchanged. The final draft must pass all checks. Missing solutions fail.

The [independent raster](raster.py) paints the full scene in Python in a different order from the optimized terrain. The [state model](oracle.py) adapts the independent model from the [prior game study](../sky/states.py). It reproduces the pinned gameplay, video, benchmark and snapshot hashes. Cases include high scores, all modes, negative scrolling, a rare ridge maximum and four flights ending at distances −24, −23, +23 and +24 from a ring. The [private scorer](verify.py) checks status, unknown option, timing format, raw video bytes, the public C interface, background immutability, 64 additional scenes and all benchmark frames. Only a separate instrumented build captures benchmark pixels. The [screen substitute](screen.py) replaces SDL in generated C for repeatable interactive tests on native x86-64 and emulated AArch64. Count one key poll per frame plus a final quit. Review source for pacing, test-mode behavior, real gameplay and timing boundaries separately. No physical input or display latency claim follows.

[Recorded cost](metrics.py) charges the common instructions, logged commands, brief, skill, every reference or source read, initial draft, replacement payloads and feedback. Count fields separately with o200k_base and cl100k_base. Divide the sum across both authors by all final correct solutions. Zero successes cannot win. Count the final source separately. This proxy omits wrapper text, directory assignment, orchestration, caching, private work, unsubmitted edits and actual billing telemetry. Times run from opening the packet through final feedback. There is no speed contest between authors.

For correct final submissions compare against the original using the same packaged compiler on one pinned CPU. Shuffle order within each round. Warm up once, then use seven clean builds and fifteen whole processes per implementation for 1,200 frames each. Report process wall time and internal per-frame mean, median, p95 and p99 separately. Check linked text size, snapshot digest and peak RSS. Keep results conditional on correctness. Do not rank model families or compare the cost of a new trial against the unrecorded original authoring session.

## Reproduce

Use the [frozen manifest](freeze.json), Linux x86-64 with SDL3, [the ARM tools](../../docs/PLATFORMS.md), GNU timeout, Node and js-tiktoken 1.0.21. Run from the repository root. Supply an absolute empty scratch directory and set NODE_PATH for js-tiktoken. The archive excludes the repository, original app, tests and transcripts from the installed package.

```sh
pkg="$scratch/package"
mkdir -p "$pkg"
git archive eb2777f rill skills/rillasm | tar xf - -C "$pkg"
python3 -B bench/rebuild/oracle.py > "$scratch/expected.json"
cmp "$scratch/expected.json" bench/rebuild/oracle.json
python3 -B bench/rebuild/controls.py "$pkg" > "$scratch/control.json"
cmp "$scratch/control.json" bench/rebuild/controls.json
python3 -B bench/rebuild/study.py "$pkg" freeze > "$scratch/frozen.json"
cmp "$scratch/frozen.json" bench/rebuild/freeze.json
python3 -B bench/rebuild/study.py "$pkg" prepare "$scratch/trial"
```

Give one author each of the generated directories one and two. After authoring use the following commands. For replay use the saved answers as input to replay and metrics instead of collecting new drafts.

```sh
python3 -B bench/rebuild/study.py "$pkg" collect "$scratch/trial" > "$scratch/answers.json"
python3 -B bench/rebuild/study.py "$pkg" replay "$scratch/answers.json" > "$scratch/results.json"
python3 -B bench/rebuild/metrics.py "$scratch/answers.json" "$scratch/results.json"
```

## Results

The pre-authoring commit was 807748c. Both fresh contexts loaded all three references and submitted one complete program. The [transcripts](answers.json), [replay](results.json), [token proxy](metrics.json) and [timing](timing.json) preserve the full comparison. Shell commands used relative to the assigned directory were logged by the wrapper. An independent source review checked keyboard handling, presentation, deadline arithmetic and benchmark scope. Both implementations treat an explicit empty first argument as an unknown flag. The original starts interactive mode for this case. The brief specified omitted arguments and recognized flags and left the explicit empty string unspecified.

```sh
python3 -B bench/rebuild/study.py "$pkg" replay bench/rebuild/answers.json > "$scratch/actual.json"
cmp "$scratch/actual.json" bench/rebuild/results.json
python3 -B bench/rebuild/metrics.py bench/rebuild/answers.json "$scratch/actual.json" > "$scratch/cost.json"
cmp "$scratch/cost.json" bench/rebuild/metrics.json
taskset -c 6 python3 -B bench/rebuild/timing.py "$pkg" bench/rebuild/answers.json "$scratch/actual.json"
python3 -B tools/check_evidence.py
```

Each build uses a different output path and the same staged source. All eight ELF hashes per implementation must match. Every build and timed snapshot checks the expected digest. Three extra processes measure peak RSS using the small C launcher. Frame percentiles use nearest ranks within each process, then take the median across 15 timed processes. See the [ledger](../../docs/LEDGER.md) for the differences between the implementations.
