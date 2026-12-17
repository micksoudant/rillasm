# Aliasing and storage regression tests

Use Linux x86-64 with AVX2, Python, GCC, the [AArch64 tools](../../docs/PLATFORMS.md) and an absolute temporary directory. For exact replay use the revision introducing ADR-0021. From the repository root run these commands.

```sh
mkdir -p "$scratch/before" "$scratch/old"
git archive 9aba5b1 rill skills | tar xf - -C "$scratch/before"
git archive c52d113 rill skills | tar xf - -C "$scratch/old"
python3 -B bench/storage/probe.py "$scratch/before" > "$scratch/old.json"
python3 -B bench/storage/probe.py > "$scratch/new.json"
cmp "$scratch/old.json" "$scratch/new.json"
python3 -B bench/storage/stress.py > "$scratch/stress.json"
cmp "$scratch/stress.json" bench/storage/stress.json
taskset -c 2 python3 -B bench/startup/check.py "$scratch/before" "$scratch/old"
python3 -B bench/startup/compat.py "$scratch/before" > "$scratch/compat.json"
cmp "$scratch/compat.json" bench/startup/compat.json
```

The [C caller](check.c) checks four prototypes with C11 generic selections and uses read-only input pages and inaccessible guard pages. For each of 258 lengths and six relative offsets, compare a wrapping reduction and a store against independent scalar results. The coincident case adds two calls via ordinary RillASM functions. The [report](results.json) includes the four GCC configurations and four direct unroll widths. ARM runs under QEMU. The [generated expressions](stress.py) use the original syntax tree for expected values and two identical input pointers. Width zero in [the counts](stress.json) is forced GCC. Other widths allow fallback and report the actual route. Inputs are naturally aligned but need no SIMD alignment.

The [single-shot comparison](check.json) follows the [startup protocol](../startup/README.md). These are small checks of invocation costs on one host. The scripts do not benchmark kernel execution. See [the decision record](../../docs/adr/0021-storage.md) for limits and follow-up.
