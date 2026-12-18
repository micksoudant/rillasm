# Alpha 5 evidence

See the [ledger](../../docs/LEDGER.md) for timings, agent trials and the limits of each comparison. The following commands exercise the public compiler independently of private game assets.

```sh
python3 -B -m unittest discover -s tests -v
./rill app symbols bench/application/trials/ship.ra
./rill app context damage bench/application/trials/ship.ra --json
mkdir -p bin
./rill app bench/application/trials/ship.ra --emit obj -o bin/ship.o --save-asm bin/ship.s --reuse bin/ship.receipt
./rill app bench/application/trials/ship.ra --emit obj -o bin/ship.o --save-asm bin/ship.s --reuse bin/ship.receipt
cc bin/ship.o -o bin/ship
bin/ship
taskset -c 6 python3 -B bench/alpha5/extrema.py
```

The clamp benchmark needs Linux x86-64, GCC, GNU size, rustc and Go. Select an available core. [First](clip.json) and [repeat](clip-repeat.json) samples are ns per call, seven measurements per process in order. Take the median within each process, then the median across five processes. The C caller times the RillASM and Rust C ABI functions. Go uses a separate slice caller. This is a narrow comparison of the baseline ISA with one broadcast scalar and disjoint arrays. The [tests](../../tests/test_extrema_x86.py) put array ends against inaccessible pages and exercise every ABI argument order and unroll factor.

## Private workloads

Archipolia source and images stay outside this repository. Only an owner with matching inputs can replay the game measurements. The private source archive hashes for 0.8.7 and 0.9.2 are `2d9be71c7ca2236b51f5c63643ac87ea758e24d364f6a538043b4d874cfe4d6e` and `f4661b6ca4a786423e041cf7fe0732c2d1ffe50ec562214599bf9cfa2cfb114f`. Use disposable copies, the archived build file order and the matching artwork.

[Build samples](build.json) use elapsed seconds. Generate fonts and meshes, compile the native object and listing, link the Linux host, compile and link WebAssembly, bundle the HTML and link the native replay tool. Exclude gameplay tests and archive publication. Compare the same outputs against alpha 4 at `8b26d7c`. Rotate single, pair, dev and double one position per round. Prepare both receipts and time an unchanged rebuild last. This series includes development snapshots during review. Default outputs were byte-checked. [Repeat](repeat.json) uses CPU 6 and final build validation, recording elapsed and child CPU seconds in that order. Run pair, single, single, pair, single, pair, pair, single. The first reuse measurement prepares receipts. The next four are hits. Other host workloads varied.

Agent source counts use js-tiktoken 1.0.21. Count the concatenated 0.8.7 handwritten files without separators, and complete plain CLI output in build order. Compare a separate 0.9.2 task using `context staffed capacity berths space` against the owning file. The assignment provided the four names to both agents. Each had one attempt with the same earlier guide. Inputs were signed 32-bit minimum, −1, 0, 1, 3, 7 and maximum. Cross hull limit, bed count and occupants, with gun pairs set to hull limit. Compare nonnegative capacity, available berths, and staffed guns with an independent oracle. The pilot measures supplied source, guide and answer. It excludes agent reasoning and tool transport.
