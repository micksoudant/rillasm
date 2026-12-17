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
