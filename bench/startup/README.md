# Single-process build and check latency

Use the [ten-task prerequisites](../ten/README.md) and the original submitted sources. Set an absolute scratch directory outside this tree. Use the same Linux x86-64 tools, CPU affinity and warm Go cache for a close replay. Choose available CPUs on other hosts. Use the compiler at ADR-0020 for historical replay. These commands start from the repository root.

```sh
export OLD="$scratch/old" GOCACHE="$scratch/gocache" GOAMD64=v1 GOTOOLCHAIN=local GOTELEMETRY=off GOPROXY=off
mkdir -p "$OLD" "$scratch/before"
git archive c52d113 rill skills | tar xf - -C "$OLD"
git archive 16b0eba rill skills | tar xf - -C "$scratch/before"
python3 -B bench/startup/compat.py "$scratch/before" > "$scratch/compat.json"
cmp "$scratch/compat.json" bench/startup/compat.json
taskset -c 6 python3 -B bench/startup/run.py "$scratch/before" > "$scratch/build.json"
taskset -c 2 python3 -B bench/startup/check.py "$scratch/before" "$OLD" > "$scratch/check.json"
python3 -B tools/check_evidence.py
```

[Builds](build.json) include source staging and linking in fresh directories. For each task, shuffle three submissions for each of four variants over five rounds. Exclude the first round. Run the large oracle on every executable outside timing. Abort if any executable differs within a RillASM pair or across repetitions. Store one common SHA-256 per pair. Report the median of three author medians per task and the geometric mean across tasks. The Go cache can reuse packages. No RillASM assembly cache was enabled.

[Checks](check.json) run in new processes for each sample. Compare output and exit status, including a rejected program with JSON diagnostics. For the build, also compare complete executables. Include 0.2.1 only on compatible inputs. The [assembly comparisons](compat.json) cover 22 current entry files on x86-64, dispatch and AArch64, except SDL Skylark on ARM. Add explicit AVX2 for kernels. Hashes depend on toolchain versions. For the wider gates see [ADR-0020](../../docs/adr/0020-startup.md). The evidence audit checks the retained data. Rerun the harnesses to verify executable and assembly identity.
