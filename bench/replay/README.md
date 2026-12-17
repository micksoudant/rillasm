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
