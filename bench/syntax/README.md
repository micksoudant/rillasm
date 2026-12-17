# Which spelling helps an agent finish correct native work?

This is the preregistered syntax portion of [#46](https://github.com/micksoudant/rillasm/issues/46) and [#52](https://github.com/micksoudant/rillasm/issues/52). No production parser change. The [fixture screen](../notation/README.md) measured source alone. This pilot adds teaching, actual drafts, feedback, independent edits and a [two-file CLI](modules/README.md). No task can be reused as blind after disclosure.

## Locked design

Use fresh GPT-6.3 Astra and GPT-6.2 Sol with default effort, one context per slot, no inherited conversation or delegation. Instruction isolation on a shared filesystem. The sole instruction is `Read only work/decision/run/NN/card. Follow it. No other access or delegation.` with the assigned two digits. Only read the card and use its local `./put`. Record deviations. No other examples, feedback or follow-ups from the experimenter. No replacements after viewing answers. Each attempt submits the full packet in one quoted heredoc. Permit one more submission only on public failure. Retain all attempts. Missing work fails. Do not recruit extra arms after seeing the results.

- **A, slots 01–42.** Three rotated task orders × two models × seven forms shuffled with seed 273. Six new kernels and one repair with an unused argument per author. Two equivalent examples. Compare ordinary 1.1 and grouped declarations holding conditional order fixed. Compare grouped, ternary, formula, postfix and prefix with declarations fixed. Compare braces with ternary for a second declaration contrast. The subset reserves k as a scalar and packs single-letter ordered inputs. No evidence about general names or type inference.
- **B, slots 43–60.** Same block sizes, seed 514, independent authors. Retest ordinary and grouped. Also retest the other form with the smallest worst-model ratio of o200k tokens per correct kernel to ordinary, among those matching or exceeding ordinary's first and final kernel and perfect-packet counts on each model. Ties follow ternary, formula, postfix, braces, prefix. If none qualifies use ternary as exploratory. Each starter is the last A draft from the other model in that block and arm, or the reference when the peer failed. Report fallback counts. Three changes plus four held-out kernels with new operand names, overflow, packing and other operations. This is a second pilot of related work, with inherited context charged.
- **Transfer, slots 71–82.** Separately test whole-program dense ASCII against 1.1 under the [module protocol](modules/README.md). This tests an existing alternative, independent of kernel selection.

## Checks and decision

Lock the [assignment and hashes](freeze.json), [tasks and notation adapters](kernels.py), [selection and scoring](trial.py) and [native callers](native.py) before collecting. Compare all canonical expression trees, headers and assembly per route. Test order swaps, equality, overflow and lost operands. Public feedback uses three scalar cases and terse errors. Grade every attempt on hidden cases against independently written Python expectations with a C caller on baseline x86-64, direct AVX2 and Linux AArch64 under QEMU. Each function gets 44 lengths × 23 thresholds, including zero, vector tails, asymmetric operands, wrap and map sentinels. An invalid definition fails. For separate partial credit its position in the test binary uses a reference stub. Never count that binary as an intact submission. Reject changed signatures. Investigate incorrect lowering before recommending any form.

Sum visible instruction, normalized `cat card`, card sections, normalized `./put` calls, submissions, feedback and nominal `done` encoded separately with js-tiktoken. Primary o200k_base, sensitivity cl100k_base. Divide by correct final kernels, charging all failures. Zero successes cannot win. Report final and first-pass counts and perfect packets separately by model. This proxy excludes private reasoning, tool schemas, shell paths, wrappers, internal edits and service metadata. Actual billed usage and time to first correct are unavailable.

Require no loss on those four correctness measures per model and at least 10% lower primary cost per correct than ordinary in both waves and both models for a narrow recommendation. Require savings above zero at the lower end of each central 95% resampling range. Enumerate 27 ordered resamples of three whole authors with replacement per cell independently (729 contrasts), use floor indices at .025 and .975 times N−1. Also check sensitivity to dropping each task from credit with full costs retained. Show secondary tokenizer outcomes and new versus edited payloads. Treat small samples, shared tasks, correlated handoffs and selection as limits. Do not infer a population interval or a universal winner. Retain the incumbent wherever the evidence is inconclusive. The [wider gates](../../docs/ROADMAP-1.2.md#how-to-decide) including independent families, repeated editing, peers, records and graphics remain separate before changing any default.

## Reproduction

Use the [fixture prerequisites](../notation/README.md), Python 3.11+, AVX2 and trusted drafts only. Run at repository root. Start a new recruitment only with new tasks. The archive replay needs no author directories.

```sh
p=bench/syntax
python3 -B "$p/trial.py" freeze | cmp - "$p/freeze.json"
for wave in A B; do
  python3 -B "$p/trial.py" replay "$wave" | cmp - "$p/$wave.json"
  python3 -B "$p/trial.py" metrics "$p/$wave.json" | cmp - "$p/$wave-metrics.json"
done
```

For the original collection `prepare A DIR` created cards. After recruitment `collect A DIR` wrote A.json. Then `prepare B DIR` used the selection and peer starters, followed by `collect B DIR`. The module study has separate replay instructions.
