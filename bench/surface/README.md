# RillASM 0.5 source and machine code comparison

[ADR-0028](../../docs/adr/0028-baseline.md) selects the compatibility baseline. See the [ledger](../../docs/LEDGER.md) for counts and compiler latency. The [comparison](check.py) reads all top-level demos and examples as UTF-8. Reuse the [original counting script](../density/count.cjs) for both tokenizers. Count each entire file separately, then sum by directory. No model or billing telemetry is involved.

Compare the authored file, compact and expanded source, ASCII and Han with and without local name shortening. Unpack dense source first. Require identical C header, backend choice per function and byte-identical assembly for each route. Save one common digest per [result](results.json) only after equality. Use automatic selection at unroll 4 for x86-64, portable, dispatch, AVX2, native and AArch64. Omit AArch64 for Skylark because this setup lacks cross SDL. Add forced GCC AVX2 and forced direct AVX2 at unroll 1, 2, 4 and 8 for kernels. Native assembly depends on host features. This checks 100 program and route combinations. Execution is a separate check on the ordinary programs and specific optimized paths.

Project imports and exports are outside mechanical single-file conversion. The [revision comparison](compat.json) adds ordinary project files and compares 66 assembly outputs to 7d5dfd8. The [matrix](conformance.json) covers Linux execution and Darwin cross-linking. The [CLI timing](check.json) compares identical outputs at 7d5dfd8 and 0.5.0, adding c52d113 on compatible cases. Use an otherwise idle machine for timing. See [startup](../startup/README.md) for methodology and [the platform requirements](../../docs/PLATFORMS.md) for cross tools. Also install the SDL3 development libraries, Node and js-tiktoken 1.0.21. Export NODE_PATH if needed.

Run from the root with scratch set to an unused absolute directory. Use a host that allows Python worker processes. Compare timings by medians and dispersion. Exact hashes require the same toolchains and processor.

```sh
mkdir -p "$scratch/before" "$scratch/old"
git archive 7d5dfd8 rill skills | tar xf - -C "$scratch/before"
git archive c52d113 rill skills | tar xf - -C "$scratch/old"
python3 -B bench/surface/check.py > "$scratch/results.json"
cmp "$scratch/results.json" bench/surface/results.json
python3 -B bench/startup/compat.py "$scratch/before" > "$scratch/compat.json"
cmp "$scratch/compat.json" bench/surface/compat.json
python3 -B tools/conformance.py x86-64 portable aarch64 macos-arm64 > "$scratch/matrix.json"
cmp "$scratch/matrix.json" bench/surface/conformance.json
python3 -B bench/sky/check.py > "$scratch/sky.json"
cmp "$scratch/sky.json" bench/sky/check.json
python3 -B bench/bitmap/probe.py > "$scratch/bitmap.json"
cmp "$scratch/bitmap.json" bench/bitmap/results.json
python3 -B -m unittest discover -s tests -q
taskset -c 2 python3 -B bench/startup/check.py "$scratch/before" "$scratch/old"
python3 -B tools/check_evidence.py
```
