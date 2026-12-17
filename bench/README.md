# Reproduce the 0.2.1 experiments

See the [evidence ledger](../docs/LEDGER.md) and [ADR-0009](../docs/adr/0009-campaign.md). Run commands at the repository root, from a checkout containing this campaign. The historical 0.2 benchmark source is commit `369c7dd`. The current measured compiler, demos and skill are from `c52d113`. Later changes need their own results and freeze. Leave earlier snapshots in place.

## Requirements

Linux x86-64, GCC 16.2.1, Python 3.10+, SDL3 development files, GNU binutils, coreutils 9.12, grep, Netpbm, LZ4 1.11.1 and libjpeg-turbo 3.2.1. The kernel comparison needs AVX2. Comparison tools here were rustc 1.100.1, Go 1.27.5, OpenJDK 21, Node.js and js-tiktoken 1.0.21. Have the tokenizer on the Node module path. Pick available logical CPUs on your host and keep background traffic low. The files include the measured CPU assignments. Machine load, code alignment and temperature can change these numbers.

## Core runs

```sh
python3 -B -m unittest discover -s tests -v
python3 -B tools/check_evidence.py
out=$(mktemp -d)
mkdir "$out/old"
git archive 369c7dd | tar -x -C "$out/old"
taskset -c 0 python3 -B bench/portfolio.py > "$out/current.json"
taskset -c 0 python3 -B bench/more.py > "$out/more.json"
taskset -c 2 python3 -B bench/race.py "$out/old" > "$out/race.json"
taskset -c 2 python3 -B bench/peers.py > "$out/peers.json"
taskset -c 2 python3 -B bench/peers.py --matched > "$out/matched.json"
node bench/ledger.cjs "$out/old" > "$out/ledger.json"
python3 -B bench/blind/audit.py "$out/old" > "$out/audit.json"
taskset -c 2 python3 -B bench/blind/evaluate.py "$out/old" > "$out/blind.json"
```

These commands run trusted local code. The optional tokenizer check recompiles authored, expanded and compact forms, requiring byte-identical assembly for each group. The evidence checker compares current source digests, blind submissions, medians, deviations and fixture pairs against saved snapshots. Its scope is this campaign. Preserve the frozen evaluator and baseline when creating a successor.

**Build method.** Each peer uses a new main file with a changed comment and a fresh output name, five measured invocations after one warm-up, no incremental Rust and a private warmed Go dependency cache. Go 1.27.5 targets GOAMD64 v1. Rust uses -O and the system linker through -C linker-features=-lld. RillASM uses the x86-64 baseline. The race harness also measures native line counting, dispatch Base64, Skylark frame times and kernel assembly generation separately. It requests Rust object output directly for linking to avoid assembler-specific directives. Assembly-only figures exclude linking. Linked .text includes different amounts of language runtime. Go and Rust runtimes differ from the dynamically linked portions of the RillASM executables.

**Runtime method.** The CLI experiments include fresh process startup and I/O using warm regular files. They use shuffled order, a warm-up and seven measured runs. Read-back hashing and setup are outside each timed interval. Compare variants within one run. The two search studies separately measure simple library implementations and peers using the same batching and final-byte filter. The Rust matched version uses glibc byte search via FFI. All three search programs assume one LF-free literal. The three peers implement the timed modes on valid inputs, with varying error handling. The kernel harness checks 78 lengths and measures nine samples on three lengths. Compare the fixed u4 column before considering tuned results. The fastest trial can overestimate performance on new inputs.

## Weather

Use a scratch directory with 16 GB free for the full input, on a volume with enough disk space. Use JDK 21 for both commands. The [pinned Java sources](https://github.com/gunnarmorling/1brc/tree/db064194be375edc02d6dbcd21268ad40f7e2869/src/main/java/dev/morling/onebrc) are CreateMeasurements.java, CalculateAverage_baseline.java and CalculateAverage_gonix.java. Their SHA-256 values appear in each result. Place only these three files in the scratch source directory. Use a fresh directory for each study.

```sh
javac --enable-preview --release 21 -d "$src" "$src"/*.java
taskset -c 6 python3 -B bench/weather.py "$src" 1000000 > "$out/million-current.json"
taskset -c 6 python3 -B bench/weather.py "$src" 1000000000 > "$out/billion-current.json"
```

The upstream generator uses fresh randomness each time. The implementations share one file per run and must return the same hash. JVM startup is included. At 1B there is just one measurement per executable. The [station study](stations/README.md) adds two RillASM controls after the current program and before gonix and Java baseline. Earlier runs used only one RillASM version. The earlier and later sessions used different fixtures. Do not equate resident mapped pages with heap allocations.

## Independent reconstructions

The 0.2 skill went to A and 0.2.1 to B and C. Each fresh context received [the same brief](blind/brief.md), a self-contained skill copy and an empty working area. Access restrictions were by instruction on a shared filesystem. Compiler internals, external solutions, the project tree and other agents were excluded. No held-out feedback was provided before submissions were locked. The self-reported logs describe local exploration and timing. Only checks rerun by the common evaluator count toward shared results.

The pinned [evaluator](blind/evaluate.py) tests first and final source independently. [The later audit](blind/audit.py) checks file hashes before replaying a separate dense-hit regression against all distinct drafts. The A and C final files duplicate their last revision. `added_lines` in ledger.json tokenizes the first draft and subsequent inserted or replaced lines, using a line diff against the previous draft. This is a revision proxy that excludes tools, conversation, removed text and instruction cost. The logs are agent observations. Sample sizes are too small for causal claims about model behavior.

Run `python3 -B bench/migrations.py` from the 0.3 migration revision with js-tiktoken 1.0.21 available to Node. It compares controls and projects built by the same compiler, counts source files returned by check, validates status and output at every repetition, and separately links allocator wrappers. The image helpers now have internal linkage, so compare CLI output and costs. The source change can change inlining and exported helper symbols.

Pin 5814824 for the original migration measurement. The newer weather example rejects missing separators. Reproduce the 0.3 system matrix with the [target guide](../docs/PLATFORMS.md). Cross execution establishes functional checks only.

Run `python3 -B bench/rebuild.py` with GCC, rustc and Go in PATH on Linux. See [the ledger](../docs/LEDGER.md) for both assembly cache designs. The second version is retained as an explicit opt-in. The first ran the normal compilation on every miss, repeating preprocessing. Use [the edit protocol](edit/README.md) to reproduce the repair packet counts.

The [kernel syntax study](lanes/README.md) compares machine operations and spelling costs. The [two-file image trial](heatmap/README.md) gives whole-application results, including the Rust and Go controls and the smaller-card follow-up.
