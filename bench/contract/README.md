# Inference, diagnostics and compatibility

Use Linux x86-64 with Python 3.10+, GCC, [ARM tools](../../docs/PLATFORMS.md), Node and js-tiktoken 1.0.21 available via NODE_PATH. From the repository root, set scratch to an unused absolute directory. Use the revision introducing ADR-0026 to reproduce the inference study.

```sh
mkdir -p "$scratch/before" "$scratch/old"
git archive 71198c5 rill skills | tar xf - -C "$scratch/before"
git archive c52d113 rill skills | tar xf - -C "$scratch/old"
python3 -B bench/contract/tone.py "$scratch/before" > "$scratch/tone.json"
cmp "$scratch/tone.json" bench/contract/tone.json
python3 -B bench/contract/differential.py "$scratch/before" > "$scratch/grid.json"
cmp "$scratch/grid.json" bench/contract/differential.json
python3 -B bench/startup/compat.py "$scratch/before"
taskset -c 2 python3 -B bench/startup/check.py "$scratch/before" "$scratch/old"
python3 -B tools/check_evidence.py
```

The [tone comparison](tone.py) checks exactly which four annotations compact can remove. It checks the baseline rejection and compares headers and assembly on each target before executing a C caller. The Python oracle rounds each arithmetic operation to binary32. It covers ten fixed inputs and 65,536 seeded values between −0.5 and 2.5. No exceptional-value or speed claim follows. Both tokenizers count complete files including the final newline.

The [differential check](differential.py) reproduces the reviewer's 22,758 statements, including invalid examples. The grid mixes operands in declarations, conditions and print calls. It compares acceptance and generated C bodies in separate compiler processes. It executes the 230 changed bodies in one program on both targets and compares all printed results. The [report](differential.json) lists all 18 newly rejected forms. The [targeted tests](../../tests/test_inference.py) separately check wrapping, rounding, selection and short circuit against expected outputs. An old compiler is a compatibility control and can share defects with a new one.

[Inference latency](inference-check.json) follows the [startup protocol](../startup/README.md). For the [earlier CLI comparison](check.json) instead use 71198c5 as current and 1675ee8 as before, with a separate empty staging directory. CPU affinity and host tool versions affect measurements. See the [schema checks](../../docs/schema/1/README.md) for a separate validator and usage error examples.
