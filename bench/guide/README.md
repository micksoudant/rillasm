# Short graphics reference

Follow the [original protocol](../rebuild/README.md) with two new contexts. Use the same specification, compiler, complete references, eight-submission budget, feedback and hidden tests. The only changes to the assigned material are a [routing sentence](entry.md), an [optional guide](graphics.md) and its command in the menu. The [staging program](stage.py) copies the original frozen files into a separate directory and checks which hashes changed. The guide contains no Skylark constants, assets or rendering algorithms. Treat this as a follow-up on an already observed task.

Retain the route if both authors pass first and final checks and the visible token proxy per correct game falls by at least 25% on both tokenizers. Check timings and investigate losses over 5% against the previous author pair. Compare the medians across the two author medians in each group. Treat a repeated material slowdown as a tradeoff to review before adoption. Keep the optimized demo as a separate comparator. Different authors can choose different algorithms. Only the documentation changes here. This cannot measure generalization to another task, model or tokenizer.

Run the commands below from the repository root with the [same prerequisites](../rebuild/README.md), Git history and an absolute unused path in $d.

```sh
python3 -B bench/guide/stage.py "$d" > "$scratch/guide.json"
cmp "$scratch/guide.json" bench/guide/freeze.json
t="$d/bench/rebuild"
pkg="$d/package"
python3 -B "$t/study.py" "$pkg" prepare "$d/trial"
```

Use the staged instructions.txt and one assigned directory each. For new collection, run the staged study.py with the package and collect command as before. Use the staged metrics.py to count the changed instructions. Keep the original result files immutable.

## Replay and decision

Use the staged paths above. Replay only reviewed submissions. Both timing runs use the same command. Their raw times vary by host.

```sh
python3 -B "$t/study.py" "$pkg" replay bench/guide/answers.json > "$scratch/actual.json"
cmp "$scratch/actual.json" bench/guide/results.json
python3 -B "$t/metrics.py" bench/guide/answers.json "$scratch/actual.json" > "$scratch/cost.json"
cmp "$scratch/cost.json" bench/guide/metrics.json
taskset -c 6 python3 -B bench/guide/compare.py "$d" > "$scratch/timing.json"
python3 -B bench/guide/testmode.py "$d" > "$scratch/testmode.json"
cmp "$scratch/testmode.json" bench/guide/testmode.json
python3 -B tools/check_evidence.py
```

The [two transcripts](answers.json) come from separate fresh contexts after commit 05308a6. Both passed the [automated scorer](results.json) on their first submission. The [cost proxy](metrics.json) improved by just over 3% on both tokenizers. The [timing](timing.json) and [repeat](repeat.json) include both submissions exactly as received. Inspect the [ledger](../../docs/LEDGER.md) for slower builds and longer frame times.

Independent review identified an error missed by the SDL dummy test. The first author replaced live input with zero on unforced frames of `--test`. The [supplemental replay](testmode.py) compares the original, both earlier authors and both new authors under idle input, pause on frame 12 with held and released keys, resume and thrust, and an early quit during forced thrust. It rejects waits, counts presentations and hashes every pixel against the independent model. It permits the original's final extra poll. A separate one-line repair leaves live keys unchanged on unforced frames. The [results](testmode.json) reproduce the same error on both targets and verify the repair against both suites. This diagnostic was added after collection. The repair earns no credit in the trial.

Keep the existing skill. Only one of the two new submissions passed the full review. The elapsed times and token counts use the [original definitions](../rebuild/README.md). The cost per fully correct game counts both authors' recorded work, including the failed draft.
