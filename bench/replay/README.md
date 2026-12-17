# Standalone release audit

## Frozen agent task

Use release 821bf8d from [the verified archive](../releases/0.9.0.json). Extract it into an empty directory. Export PKG as the absolute directory containing its rill launcher and D as a fresh absolute scratch directory. The [runner](trial.py) uses the installed launcher and skill, with trusted submissions only. Install GCC, the AArch64 cross compiler and QEMU as in [the matrix](../../docs/PLATFORMS.md).

```sh
python3 -B bench/replay/trial.py freeze "$PKG" > "$D/freeze.json"
cmp "$D/freeze.json" bench/replay/freeze.json
python3 -B bench/replay/trial.py prepare "$PKG" "$D/live"
```

Send only [the instruction](instructions.txt) plus one absolute assigned path each to three new contexts in the same model family. Authors share a filesystem and follow access limits by instruction. The shim returns the actual installed skill, starter, brief, optional references and CLI responses, normalizing the temporary directory out of file paths. It saves each source sent to test and logs input, output, status and elapsed time on every operation. Use at most eight compiler invocations including the starter error, dependency lookup and each edit. Stop on first public pass. Do not reveal hidden outcomes. Retain all drafts.

The caller must query the real exported signature, invoke the helper in the correct order once per unequal adjacent pair, preserve state across 17-byte chunks, use constant memory and emit one decimal result. Inspect the sources for compliance. Score the first and last submitted draft on six public and 26 hidden inputs. Require exact status, empty stderr and byte equality against a Python oracle on x86-64, host portable, dispatch and emulated AArch64. Count a missing answer or exhausted session as failure. The [frozen controls](freeze.json) reject swapped arguments, resetting at each chunk, including equal pairs and incorrectly processing the first byte. Resetting at a chunk boundary passes all public cases.

```sh
python3 -B bench/replay/trial.py collect "$PKG" "$D/live" > "$D/answers.json"
python3 -B bench/replay/trial.py replay "$PKG" "$D/answers.json" > "$D/scores.json"
```

Count instructions once per context, all visible commands, full submitted source, all CLI responses and any references read, separately with o200k_base and cl100k_base. Divide their sum by the count of correct final solutions. Paths, shell syntax, tool metadata, private reasoning, unsubmitted work and billing or cache telemetry are omitted. Use this evidence only for installed interface usability. The earlier [balanced development](../ten/README.md) and [maintenance](../repair/README.md) trials measure separate comparisons.

## Reproduce the evidence

Set PKG as above and D to a fresh absolute scratch directory. Use Linux x86-64 with AVX2, the [conformance prerequisites](../../docs/PLATFORMS.md), SDL3, Node, js-tiktoken 1.0.21 and the Git history. Set NODE_PATH for js-tiktoken if needed. The test scripts compile and run trusted code. Use the same compiler versions and CPU features for exact assembly hashes.

```sh
set -eu
mkdir -p "$D/game"
python3 -B bench/replay/trial.py replay "$PKG" bench/replay/answers.json > "$D/scores.json"
python3 -B bench/replay/cost.py > "$D/cost.json"
python3 -B bench/replay/drafts.py "$PKG" > "$D/drafts.json"
python3 -B bench/replay/probes.py "$PKG" > "$D/probes.json"
python3 -B bench/replay/history.py "$PKG" > "$D/history.json"
for f in scores cost drafts probes history
do
    cmp "$D/$f.json" "bench/replay/$f.json"
done
git archive 821bf8d bench/rebuild apps/skylark.rill bench/sky/states.py | tar xf - -C "$D/game"
ln -s "$PKG" "$D/game/package"
python3 -B bench/guide/testmode.py "$D/game" > "$D/live-input.json"
cmp "$D/live-input.json" bench/guide/testmode.json
python3 -B tools/check_evidence.py
```

[History](history.json) compares the package and two earlier revisions, c52d113 and 232c2d0. Neither earlier revision was tagged. Build each executable with the packaged compiler on six routes. Check byte outputs against Python, system tools or explicit expected values. Project dependencies execute through their importing callers. Check the [C caller](caller.c) separately, with six automatic modes, forced GCC AVX2 and forced direct AVX2 for the integer kernels at four widths. The floating kernel uses automatic selection on the direct runs. Compare every length 0 through 1025, including overlapping read-only inputs, sentinels, narrowing arithmetic and unaligned vector starts. Check Fibonacci inputs 0 through 24. The 0.9 example adds a separate ABI client. The SDL dummy driver, 360-frame video and snapshot are native. The 672-frame interactive check substitutes a deterministic display boundary on both Linux CPUs. The separate live-input check must reproduce the known defective draft and manual repair alongside passing controls.

[Probes](probes.json) cover eleven rejection cases, deterministic vectors and cross-module record updates with overlapping spans and observable evaluation order. The independent [pipeline harness](pipe.c) tests a forwarded map and reduction with aliased read-only inputs at varied offsets and guards, plus local buffer forwarding. The [unit log](suite.txt) used a fresh export at b30e1de. Overlay the complete package, mapping its README.md to INSTALL.md and excluding MANIFEST.json, after comparing file contents with the exported tree. Run `python3 -B -m unittest discover -s tests -v` there. Elapsed time varies.
