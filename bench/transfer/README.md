# Cold start and transfer across four CLI tasks

This [precommitment](../../docs/adr/0038-transfer.md) compares the released 1.0.1 package, a [short skill](card.md) with the 1.1 development compiler, Rust 2021 and Go. Use a fresh context per author and three authors per arm, keeping each model group separate. Each author receives exactly [these instructions](instructions.txt) plus an assigned directory, with no inherited conversation or access to other files. This is isolation by instruction. The public Git tree contains the harness and answers to the control problems. Use trusted submissions only. The runner compiles and executes local programs without sandboxing.

## Frozen protocol

Each ./open returns the arm name, any required skill, common rules and first brief. Rust and Go need no custom skill. ./ref returns optional reference help. RillASM uses packaged references and, in the short arm, focused CLI queries. Peers have short local I/O, byte, loop and type examples. Each ./put takes complete source or sequential JSON pairs with one match each, including overlapping matches. Save build failures as the current draft. An invalid patch costs a submission and leaves source intact. No imposed editor or revision traffic. Calls serialize in each assigned folder.

The [tasks](tasks.py) are a high-byte run counter, a record-oriented change to that counter, little-endian increase counting and a resettable prefix maximum filter. Advance on the first public pass or after three drafts, even following failure. A new task allows full replacement and keeps the last draft available for patches. Public feedback shows the first compiler error (up to 320 characters) or first failing example. No hidden or speed feedback. Check every valid draft again on native x86-64 and both RillASM arms on emulated Linux AArch64. Passing requires exit zero, empty stderr and exact stdout on all three public, 23 hidden and one 2,097,151-byte speed input per required target. Stop each group on its first failure. Include the 8 MiB limit. Review all source for compliance. Keep missing tasks as failures.

The [freeze](freeze.json) requires every reference to pass, identical RillASM reference assembly across versions on both targets and hidden rejection of four mutants on each. Check the exact instruction, skill packets, inputs, independent outputs and controls by digest. Follow the [1.0.1 extraction](../efficiency/README.md) and [tool prerequisites](../ten/README.md), setting absolute scratch and base paths, compiler tools, Go and Node environments. Run from the repository root at the protocol commit with a new scratch directory.

```sh
export PKG="$base" SHORT="$scratch/short"
mkdir -p "$SHORT"
cp -a rill skills "$SHORT/"
cp bench/transfer/card.md "$SHORT/skills/rillasm/SKILL.md"
python3 -B bench/transfer/study.py freeze > "$scratch/manifest.json"
cmp "$scratch/manifest.json" bench/transfer/freeze.json
python3 -B bench/transfer/study.py prepare "$scratch/live"
```

For a new trial assign the folders 1a through 3d, then run the collection command. For existing trials use their answers file directly.

```sh
python3 -B bench/transfer/study.py collect "$scratch/live" > "$scratch/answers.json"
python3 -B bench/transfer/study.py replay "$scratch/answers.json" > "$scratch/scores.json"
python3 -B bench/transfer/metrics.py "$scratch/answers.json" "$scratch/scores.json" > "$scratch/metrics.json"
```

## Analysis

Charge each instruction, command including lookup arguments, entry packet, brief, attempted payload, reference response, diagnostic, public response and requested closing word separately with o200k_base and cl100k_base. Divide each arm's total by successful final tasks. Zero successes cannot win. Separate final full source from submissions, first and last success, paired first-two-task completion, failure and invalid patch counts. Save cumulative elapsed times since open. Delivery paths, shell punctuation and heredoc delimiters, orchestration, tool wrappers, model internals, unsubmitted work, cache state and billing telemetry are unavailable. This is a visible protocol proxy.

Compare the short arm with each other arm as one minus the ratio of costs per success. Report the 2.5th and 97.5th percentiles (lower observed index) over the Cartesian product of ordered whole-author resamples with replacement per arm. Report how many ratios are defined out of 729. This describes variation across three authors on fixed tasks. There are four dependent observations per author. Report fresh model groups separately. The target is 30% savings against each peer with equal or better first and final correctness. Keep the existing default pending independent replication and the [agent gate](../../docs/adr/0011-agent-first.md).

For correct final programs measure clean optimized builds with warm dependencies, unique trailing comments, a warm-up and five shuffled rounds. Measure process time including file I/O with one warm-up and eleven shuffled rounds on one pinned CPU. Check each timed result and record three peak RSS samples. Compare medians of author medians by task. These are programs written independently. Also compare fixed RillASM sources across compilers before attributing changes to the compiler.

## Results and follow-up

Use [715afa6](https://github.com/micksoudant/rillasm/commit/715afa6327511d1710a5dfb881a5daecc12e3b22) for the frozen compiler and short package. The new timing scripts and [ledger](../../docs/LEDGER.md) are in the results revision. Keep both models distinct. These [Astra](astra/metrics.json) and [Sol](sol/metrics.json) transcripts contain all 98 drafts. The short workflow reduced visible cost relative to 1.0.1 by 77.7% and 79.6% respectively. All six 1.0.1 authors opened the long application reference. The shorter workflow still cost more than both peers. Token totals include the requested closing word. See the [decision](../../docs/adr/0038-transfer.md) for what changed.

From the results revision with the two packages above, run the following. Choose a permitted logical CPU. Timings and peak memory vary. Each group has a saved timing.json and repeat.json.

```sh
for model in astra sol; do
    d=bench/transfer/$model
    python3 -B bench/transfer/study.py replay "$d/answers.json" > "$scratch/score-$model.json"
    cmp "$scratch/score-$model.json" "$d/scores.json"
    python3 -B bench/transfer/metrics.py "$d/answers.json" "$d/scores.json" > "$scratch/cost-$model.json"
    cmp "$scratch/cost-$model.json" "$d/metrics.json"
    taskset -c 6 python3 -B bench/transfer/timing.py "$d/answers.json" "$d/scores.json"
done
taskset -c 4 python3 -B bench/transfer/tune.py
taskset -c 6 python3 -B bench/transfer/startup.py
```

The [tuned examples](tuned) are hand-written responses to known tasks after collection. Compare with Astra 1b on the same fixtures, then time a uniform input of the same size as a check on sensitivity to data. Both runs use 15 shuffled samples per program after warm-up. Isolate direct numeric output from buffered output and conditionals from multiplication on the first two tasks. Numerical print flushes and emit with batch defers output. This change is only appropriate for noninteractive processing with the tested successful I/O contract. Never assume identical behavior on interrupted output or an error. The [startup probe](startup.py) rotates fixed programs through clean private copies of both packages and a third with checked-hash Python bytecode. Measure setup, checks and builds separately, requiring identical binaries and output. No change to release archive membership.

## Source representation follow-up

Use the results revision for [the forms comparison](forms_cost.py). Run `python3 -B bench/transfer/forms_cost.py > "$scratch/forms.json"` and compare against [forms.json](forms.json). Include every demo and all 24 successful short-profile programs, retaining identical answers across authors. Preserve local names for every adapter. Compare C headers and exact assembly for each spelling with the authored source on x86-64 and AArch64, using x86-64 dispatch as the second target for the SDL game. Reuse parsing and assembly results for identical source and target pairs. ASCII and Han require the research unpacker. Direct generation or repair costs do not follow from these mechanical counts.
