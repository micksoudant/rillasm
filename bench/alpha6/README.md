# Alpha 6 measurements

See the [ledger](../../docs/LEDGER.md) for all sample ranges and [ADR-0080](../../docs/adr/0080-paired-targets.md) for the release decision. Linux x86-64, Ryzen 9 7940HS, GCC 16.2.1, Clang 22.1.8 and Python 3.14.10. Other work ran on this host. Keep freshly collected samples separate from the checked-in observations.

## Public reproductions

Run from the checkout. The previous revision must be present in Git. Choose an available CPU on Linux x86-64. The pilot also needs wasm32 Clang, wasm-ld and Node.

```sh
base=$(mktemp -d)
git archive 7f1ef417d40d5e5c9cd367af4c900311f29f12f6 | tar -x -C "$base"
taskset -c 6 python3 -B bench/alpha6/compare.py "$base/rill"
python3 -B bench/alpha6/pilot.py
python3 -B -m unittest discover -s tests -v
python3 -B bench/peers/verify.py
```

[compare.py](compare.py) generates three malformed applications, measures stderr in bytes with `--json` and builds the exact same `u64=x*x/1` program with each compiler. [Recorded results](public.json) use old then new for diagnostic sizes. The old `u64=x*x` spelling is a code equality control. For timing, write all 256 byte values repeated 65,536 times to a file, seek to zero before each subprocess and time through output collection. Alternate pair order for twelve pairs, starting with alpha 5. Check every answer against a Python sum. This includes process startup and I/O. It tests a missed optimization on this particular expression. The final part of a test run overlapped the measurement.

[pilot.py](pilot.py) replays a fresh agent's [solution](pilot/due.ra). Given the [application guide](../../skills/rillasm/APP.md), [storage](pilot/store.ra) and [setter](pilot/schedule.ra), the task was to total crew for positive deadlines up to and including `now` without mutation and produce both objects and a listing in one invocation. The agent got no session context or compiler internals. The harness links native and wasm32 independently and checks two calls per update against a separate state machine. Future blind trials need new tasks.

To reproduce the compact enum example, create `a.ra` containing `enum{A=10,B,C=A+1,D=2} f():i32=D;`. Run `rill app context C D a.ra` from its directory with each binary. Count stdout including the trailing newline with o200k_base. The compiler tests also cover long groups and omitted data.

## Private Archipolia workload

Only the owner can reproduce these builds. See [alpha 5](../alpha5/README.md) for archive identifiers. Use disposable copies of 0.9.2 with its matching artwork. The [first run](build.txt) and [repeat](repeat.txt) list mode, elapsed seconds and child user plus system CPU seconds in execution order. Exclude the two receipt preparation invocations above `measured`. Restrict the entire job to logical CPUs 4 and 6. Time with `perf_counter` and `getrusage(RUSAGE_CHILDREN)`.

1. Regenerate fonts and models. Pass the original 15 units in build order.
2. For `old`, use alpha 5 to emit a native object with `--save-asm` and then run a separate wasm32 object build. For `new`, use alpha 6 with `--also-wasm` alongside the native object and saved assembly.
3. Link the Linux executable, link wasm32, bundle the HTML and link the native replay tool on every run. End timing here.
4. Check SHA-256 for the listing, native object, Linux executable, WebAssembly module, browser bundle and replay executable against the original build. For `warm` suffixes use separate native and web receipts on alpha 5 and a paired receipt on alpha 6. Confirm both object mtimes and the listing mtime stay fixed on every measured hit.

Run five pairs per mode and reverse the starting order in the second series. Uncached means no RillASM receipts. OS caches remain intact. The first series overlapped targeted tests. Both series used development snapshots during diagnostic review. The final release candidate was rebuilt and checked independently. The six artifacts also matched there. Game checks, replay, hashing and publication are outside the timed interval. These runs compare sequential and concurrent build recipes.

In the [parallel control](parallel.txt) alpha 5 starts native compilation in the background, runs its WebAssembly invocation immediately, then waits for the native job before linking. Use the same two CPUs, inputs, checks and uncached alpha 6 recipe. The file contains all four pairs in order, without preparation rows. Alpha 6 lost all four elapsed comparisons. The host load varies between series. Compare the paired runs within each series. The evidence supports replacing sequential invocations for this workload. Existing parallel builds remain a strong alternative.
