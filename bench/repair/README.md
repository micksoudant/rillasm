# Two successive repairs under a fixed caller

For [issue 33](https://github.com/micksoudant/rillasm/issues/33), assign three fresh contexts to each of ordinary RillASM, dense ASCII, Han, Rust and Go. Use the same model family. Send only [the instruction](instructions.txt) plus one absolute assigned path. Authors have no prior conversation and no permission to inspect files, earlier code, other assignments, or scoring. This is isolation by instruction on a shared filesystem. Use trusted submissions only. The compiler and harness provide no sandbox.

## Protocol frozen before collection

Each context opens one packet containing its language card, two layouts, a broken function and an actual compiler diagnostic. Fix the type error without breaking the first behavior. After the first public pass, the tool immediately runs that same binary against the second specification and reveals the change and a genuine failing example. Revise the saved function for fixed-point gain with carry, reset and saturation. End at the first public pass of stage two or eight total edits. No hidden feedback. A full replacement or atomic list of exact string replacements costs one edit. Invalid patches consume budget and retain source. Compile failures keep the new source. Reconstruct every step from the raw payloads. Stage two cannot be attempted independently.

[Source and fixtures](task.py) fix a caller and require the exact solve header. A byte sample and two independent flag bytes are supplied per element. Both flags must survive. Check the RillASM argument order, nominal layouts, fields, offsets and strides on every compiled submission. This is an internal typed interface. Span functions have no public C ABI. Peer function types are checked by the fixed caller. Read drafts for compliance with the remaining rules. Dense diagnostics refer to expanded source. Use the first short compiler diagnostic, capped at 320 characters. Check status and every output byte for three public, 24 hidden and one 3 MiB test per stage on native x86-64, also on emulated Linux AArch64 for RillASM. Only successful builds are executable. Stop a group at its first mismatch. A public pass can still fail private checks. A successful chain needs both last stage drafts to pass all applicable checks. Count missing stages as failures. Count a first-try chain only if the first edit at each stage passes. Separate the supplied failure from authors' failures.

[The control run](freeze.json) requires each initial build to fail, every reference to pass, each stage-one reference to fail the new behavior, and corresponding RillASM controls to have identical assembly per stage and target. Seven deliberate errors must fail hidden and large checks. The [runner](study.py) also checks an invalid patch, changed header and missing name.

[Token accounting](metrics.py) sums fields using both ledger tokenizers. Count instructions once, each command name, starter packet, supplied diagnostic, second brief when delivered, all submitted edits and all responses. Divide each group's total by the number of fully successful chains. Also report the count excluding diagnostics and responses but retaining both briefs, and count final function source separately. Zero successes cannot win. This proxy excludes shell syntax, path assignment, private work, unsubmitted edits, caching, elapsed-time metadata and billing telemetry. Times to correct submissions are cumulative since packet opening. Three contexts per group on one task cannot establish general superiority. Compare against the roadmap's 25% cost ambition at comparable success. Apply [ADR-0011](../../docs/adr/0011-agent-first.md) before any promotion.

[Timing](timing.py) compares optimized final solutions conditional on complete success. Shuffle chains for a warm-up and five measured rounds pinned to one CPU. Measure the failing starter, stage-one repair, stage-two edit, unchanged stage-two rebuild and a clean stage-two build in another directory. Time source assembly, dense expansion where applicable, staging, compiler, linker and diagnostic handling. Remove the executable before every invocation. Use rustc -O, go build, or the baseline x86-64 RillASM build without optional cache. Keep warm dependencies. A unique trailing comment per chain and clean build avoids reuse of an earlier Go main package. The unchanged rebuild can reuse Go's cached object. Check public outputs after each successful build. For the last clean binaries measure eleven shuffled processes after warm-up, including whole-file I/O and record staging. Check the independent large output. Record linked text and three peak RSS measurements. Use medians over author medians. Inspect any loss over 5% and repeat the timing comparison. The optional assembly cache and incremental Rust compilation are outside this comparison.

## Reproduce

Use the [prior prerequisites](../ten/README.md) with the frozen source tree, GCC, ARM tools, Rust, Go and js-tiktoken 1.0.21. Export PATH, LD_LIBRARY_PATH if needed, NODE_PATH, GOCACHE, GOAMD64=v1, GOTOOLCHAIN=local, GOPROXY=off and GOTELEMETRY=off. Set scratch to an unused absolute directory. Start in the repository root.

```sh
mkdir -p "$scratch"
python3 -B bench/repair/study.py freeze > "$scratch/manifest.json"
cmp "$scratch/manifest.json" bench/repair/freeze.json
python3 -B bench/repair/study.py prepare "$scratch/live"
```

For new collection send one assignment each, then run `python3 -B bench/repair/study.py collect "$scratch/live" > "$scratch/answers.json"`. To replay saved results use the following commands. Rerunning the timings will give different values.

```sh
python3 -B bench/repair/study.py replay bench/repair/answers.json > "$scratch/scores.json"
cmp "$scratch/scores.json" bench/repair/scores.json
python3 -B bench/repair/metrics.py bench/repair/answers.json "$scratch/scores.json" > "$scratch/metrics.json"
cmp "$scratch/metrics.json" bench/repair/metrics.json
taskset -c 6 python3 -B bench/repair/timing.py bench/repair/answers.json "$scratch/scores.json"
```

## Saved trial

Use the protocol and compiler tree from afbfe71 with the [submissions](answers.json) and [scores](scores.json) beside this document. The [proxy](metrics.json), [timing](timing.json) and [repeat](repeat.json) are summarized in the [ledger](../../docs/LEDGER.md). All 30 edits passed. The [decision](../../docs/adr/0027-repair.md) distinguishes supplied errors from author errors and reference assembly checks from the submitted algorithms. Run the offline audit from the results revision with `python3 -B tools/check_evidence.py`.
