# Blind accumulator repairs

The [decision](../../docs/adr/0041-blueprints.md) and [controls](freeze.json) freeze a new maintenance trial. The reusable operation accumulates a weighted sum of triples. The first stage has one missing argument and nonalphabetical positional order. The second stage adds zero padding and a cap per triple. The [adapter](../../agent/README.md#static-blueprint-experiment) is a research front end.

| Arm | Supplied guidance and starter |
|---|---|
| a | 1.0.1 skill, [ordinary record](score.rill), default compiler error |
| b | 1.1 ref repair, same record, -q compiler error |
| c | Rust 2021, [struct and method](score.rs), first short error |
| d | Go, [struct and method](score.go), first error |
| e | 1.1 ref repair and one sentence on receivers, [blueprint](score.bp), authored method arity error |

Start from the correct, compact programs above, remove the same middle operand and include the complete broken file and real diagnostic with each packet. Do not remove any task information from an arm. The ordinary and blueprint starters retain the same names. The expanded method and typed function references have identical assembly on both Linux targets at both stages. Reject swapped argument, truncated tail, missing cap and unchanged-program mutants with hidden cases. The full language reference is available via ./ref for both RillASM versions. The current short and method arms also have focused lookup. Peer arms have the same optional help as in [the CLI study](../transfer/README.md).

Use three new contexts per arm for GPT-6.3 Astra and three for GPT-6.2 Sol, reporting each group separately. Send only the [instructions](instructions.txt) and a directory. No inherited context or access to other files. This is isolation by instruction. The public tree contains the protocol and all controls. Run only trusted submissions in disposable workspaces.

Use the same [patch semantics](../transfer/README.md#frozen-protocol) and advance after public success or three tries per stage. The first patch applies to the broken starter. The second stage uses the last draft. Charge the starter and supplied failure separately from the authors' new mistakes. Each valid draft must compile and pass three public, 24 hidden and one 2,097,151-byte speed input with exact bytes, empty stderr and successful exit on native x86-64, also on emulated AArch64 in all RillASM arms. Stop each group at its first discrepancy. Check Stats, add signature and call-per-triple compliance manually. Preserve any noncompliant attempt as a failure. No hidden feedback.

Apply the same [metrics](../transfer/README.md#analysis) with 729 ordered whole-author resampling pairs per contrast, full final source separate from payloads and failures included. Report stage successes, first attempts and successful chains. Divide total cost by correct final stages and also by completed chains. A zero denominator cannot win. Compare b to a, c, d and e. Compare e to b with its receiver reminder and adapter diagnostic charged. The task measures editing a given definition. No evidence of human comprehension or cold creation follows. Do not promote an adapter on this study alone.

## Reproduce

Use the [transfer prerequisites](../transfer/README.md), the 1.0.1 extraction as PKG and the protocol revision as SHORT, both absolute paths. Use a private scratch directory with room for compiler output. Define TMPDIR there if needed. The ordinary CLI still uses its default skill unless the caller chooses the focused command. Execute from the repository root.

```sh
export PKG="$base" SHORT="$PWD"
python3 -B bench/blueprints/experiment.py freeze > "$scratch/manifest.json"
cmp "$scratch/manifest.json" bench/blueprints/freeze.json
python3 -B bench/blueprints/experiment.py prepare "$scratch/live"
```

For new assignments run collect once after all 15 authors in that model group finish. For saved trials use their answers instead. Use a permitted CPU. Timing uses the same five shuffled builds, eleven shuffled process times, three peak RSS samples, per-task medians and two fixed control builds as the CLI study. Method build time includes source expansion. File redirection and compiler startup are in the same scope as the ordinary programs.

```sh
python3 -B bench/blueprints/experiment.py collect "$scratch/live" > "$scratch/answers.json"
python3 -B bench/blueprints/experiment.py replay "$scratch/answers.json" > "$scratch/scores.json"
python3 -B bench/blueprints/experiment.py metrics "$scratch/answers.json" "$scratch/scores.json"
taskset -c 6 python3 -B bench/blueprints/experiment.py timing "$scratch/answers.json" "$scratch/scores.json"
```

## Results

Use compiler and skill from cfdbe8d for SHORT. Use the results revision for the scorer and [interruption receipt](interruption.json). It charges two extra tokens on both encodings only when the exact interrupted author's row matches. The elapsed time includes that pause. The follow-up contained no task information. A post-trial fix for keyword and variadic method diagnostics leaves the frozen manifest and every author's replay unchanged. The [ledger](../../docs/LEDGER.md) reports all costs and losses, timing limitations and the percentage ranges. The [control repeat](controls.json) requires identical executables at each stage.

```sh
for m in astra sol; do
    d=bench/blueprints/$m
    python3 -B bench/blueprints/experiment.py replay "$d/answers.json" > "$scratch/score-$m.json"
    cmp "$scratch/score-$m.json" "$d/scores.json"
    python3 -B bench/blueprints/experiment.py metrics "$d/answers.json" "$d/scores.json" > "$scratch/metrics-$m.json"
    cmp "$scratch/metrics-$m.json" "$d/metrics.json"
done
taskset -c 6 python3 -B bench/blueprints/controls.py
```

## Preregistered repair guidance follow-up

Retest the two RillASM candidates with a revised repair reminder and min/max idiom lookup. The [new freeze](followup/freeze.json) uses the same sources, faults, stage order, test cases, feedback, limits, measures and reference controls. Use the revised compiler as SHORT. Insert `--followup` before each subcommand of experiment.py. Assign only b and e for each of three blocks per model. The same instruction goes to 12 new contexts. Measure both stage and chain correctness, instruction and reference costs, retries, elapsed time and whole-author uncertainty as before. Preserve the costs of every attempt. Compare with the first study separately. A reduction in retries on known tasks cannot establish general transfer or replace the original comparison against Rust and Go.

Accept the revised reminder for this optional workflow only if first and final correctness for ordinary repair are at least as high on each model, and the pooled visible cost per correct ordinary repair falls. Keep the 1.0 skill default. Diagnose any remaining misses. Do not select a new grammar from this check.

## Follow-up results

Use SHORT from 5092e9b. Repeat the commands above with `d=bench/blueprints/followup/$m` and `experiment.py --followup` for replay, metrics and timing. [Astra](followup/astra) and [Sol](followup/sol) each passed all 12 stages at first submission across both forms. The ordinary arm met the acceptance rule with 3,416 pooled visible tokens against 4,986 previously. The [ledger](../../docs/LEDGER.md#blueprint-repair-follow-up) reports source, timing, uncertainty and losses against the original peers. No fresh Rust or Go arm was run here.
