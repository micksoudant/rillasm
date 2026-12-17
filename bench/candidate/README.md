# RillASM 0.9.0 candidate

[ADR-0030](../../docs/adr/0030-candidate.md) and the [proposed compatibility promise](../../docs/COMPATIBILITY.md) describe scope and migration. Use the reviewed candidate revision for reproduction, with the [platform tools](../../docs/PLATFORMS.md), Node and js-tiktoken 1.0.21. Export NODE_PATH as needed. Set scratch to a fresh absolute directory. Start in the repository root.

```sh
mkdir -p "$scratch/before" "$scratch/old"
git archive 5777861 rill skills | tar xf - -C "$scratch/before"
git archive c52d113 rill skills | tar xf - -C "$scratch/old"
python3 -B bench/candidate/migrate.py > "$scratch/migration.json"
cmp "$scratch/migration.json" bench/candidate/migration.json
python3 -B bench/candidate/tokens.py "$scratch/before" > "$scratch/tokens.json"
cmp "$scratch/tokens.json" bench/candidate/tokens.json
python3 -B tools/library.py > "$scratch/signatures.txt"
cmp "$scratch/signatures.txt" skills/rillasm/references/signatures.txt
python3 -B tools/conformance.py x86-64 portable aarch64 macos-arm64 > "$scratch/matrix.json"
cmp "$scratch/matrix.json" bench/candidate/conformance.json
python3 -B bench/startup/compat.py "$scratch/before" > "$scratch/compat.json"
cmp "$scratch/compat.json" bench/surface/compat.json
python3 -B -m unittest discover -s tests -q
taskset -c 2 python3 -B bench/startup/check.py "$scratch/before" "$scratch/old"
```

[Migration](migration.json) compares old sources in their original directories with both their original compiler and the candidate. It checks all top-level demos and examples, project entry files and shared top-level project modules. Each reported digest covers the complete C header. Compare original and new check results by function name and kernel flag. Historical version 0.2.1 lacks explicit visibility. The [matrix](conformance.json) records execution for the current corpus. Historical execution belongs to the standalone replay. The [token counts](tokens.json) include complete responses for the same three-function source on stdin. The [timings](check.json) follow the [startup protocol](../startup/README.md). Run those separately on an idle machine.
