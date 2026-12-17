# Which syntax should an agent write?

**Keep ordered inputs and make common operations cheap to declare.** For small unsigned kernels, use a compact declaration with an ordinary infix expression and a short ternary as the leading research design. Keep postfix as a challenger for new batches. Keep RillASM 1.1 for general programs and all production work.

These are two real answers for the same map in the experiment. Only the [research adapters](kernels.py) accept them.

```text
split xyk:=(y>=k)?(y-x):(x<<y)
split xyk:=y k >= y x - x y << ?
```

`xyk` preserves the caller's input order. Here x and y are input arrays, k is a scalar, `:=` maps to a separate output buffer and `=` reduces by summing. The order and unused inputs survive an edit. The expression cannot safely define the entire caller contract. The 1.1 equivalent runs today.

```python
def split(o,x,y,k:u32):store(o,(y-x) if y>=k else x<<y)
```

## What the agents actually did

120 fresh contexts across GPT-6.3 Astra and GPT-6.2 Sol. Each author was instructed to read only the assigned card. 108 kernel authors each got seven tasks, and 12 authors got a two-file program. The table counts visible o200k tokens per correct result including prompts, examples, starters, submitted attempts and replies with normalized commands. Each pair is Astra / Sol. Lower is better. Compare within each row only.

| Task | Control | Best observed in that test | Change |
|---|---:|---:|---:|
| [Six new kernels and a repair](../../docs/LEDGER.md#blind-syntax-pilots) | 1.1 · 72.05 / 72.29 | Grouped postfix · 61.14 / 61.14 | −15.1% / −15.4% |
| [Cross-model handoff and new kernels](B-metrics.json) | 1.1 · 95.14 / 94.43 | Grouped postfix · 76.57 / 76.48 | −19.5% / −19.0% |
| [Partial edits, first study](../../docs/LEDGER.md#known-signature-edits) | Infix bodies · 80.80 / 101.08 | Ternary bodies · 67.00 / 66.86 | −17.1% / −33.9%¹ |
| [Partial edits, guided replication](../../docs/LEDGER.md#guided-edit-replication) | Infix bodies · 70.76 / 70.71 | Ternary bodies · 69.57 / 69.57 | −1.7% / −1.6% |
| [Two-file streaming program](modules/metrics.json) | 1.1 · 400.67 / 398.33 | Dense ASCII · 377.67 / 381.00 | −5.7% / −4.4% |

¹ The first edit study omitted a condition rule and one Sol control author declined submission. The Sol uncertainty range is undefined. Removing the absent slot would shrink that Sol contrast to 7.34%. Keep the failure. No edit form passed the full two-model promotion test.

**The strongest evidence concerns declarations.** Holding the ordinary expression order fixed, grouping inputs and marking map or sum saved 294 / 283 tokens in the handoff study. That accounts for about three quarters of the total 390 / 377 saved by grouped postfix. This includes a shorter starter. Grouping by itself saved 14.7% / 14.3% on that workload. The joint postfix design cleared the narrow 10% threshold on both original waves with positive whole-author ranges. The [breakdown](analysis.json) separates teaching, starters, new source and edited lines.

**Expression order depends on the work.** In the first wave postfix beat ternary by 2 / 3 tokens across 21 kernels per model. The ranking reversed with cl100k. Postfix won the single challenger slot in the handoff. Ternary passed all 84 first-attempt edits across both separate edit studies. In the guided replication postfix cost 3.0% / 3.3% more than grouped infix bodies. Returning just the body saved 6.0% / 6.1% over resending grouped declarations. Prioritize a compact ternary for the next mixed-workload test. There is no head-to-head ternary result on the handoff and no evidence that one expression order dominates everywhere.

**Larger programs need their own evidence.** Every streaming entry point used bounded state and a real imported function. All 12 passed including dependency substitution. Across the [11 shipped apps](apps/README.md), replacing control words with punctuation saved only 47 o200k tokens in total, and added six on unlz4. The 110 app conversions were mechanical, separate from the blind authors. All matched assembly per target, including the Skylark replay build.

## Correctness and speed

Across the four kernel studies 732/756 requested kernels or edits were correct at first submission and 737/756 at last. These are descriptive totals over different tasks, with repeated authorship within each packet. Two missing packets account for 14 final failures. Four final expressions were rejected for invalid conditions and one compiled answer had a missing guard. The independent oracle caught it. [Slot 119](edits/answers.json) returned 9 instead of 2 at x = y = k = 0. No wrong compiler lowering was observed. Raw answers, replies and missed submissions remain archived. See the [original](README.md#closed-pilot) and [edit](edits/README.md#closed-outcome) communication sensitivities.

The reference spellings gave identical headers and assembly within each target route. Each graded function used a C caller with 1,012 cases per route on baseline x86-64, direct AVX2 and emulated AArch64. Individual credit excludes invalid lines even when the harness fills their positions to test valid siblings.

**Syntax alone delivered no runtime speedup.** The [timing audit](timing/README.md) found that five agents reversed multiplication operands and one chose boolean multiplication over a select. The direct AVX2 emitter generated different instructions. On the focused kernel the first choice cost about 4% and the second about 8.5% in two series on a Ryzen 9 7940HS. The second choice cost 0.79% / 2.27% across its whole seven-kernel batch. Test those transformations in the compiler separately. Equivalent checked operations should not require agents to predict the emitter's preferred operand order.

## Strength of evidence

The [initial protocol](README.md), [partial edits](edits/README.md) and [guided replication](guided/README.md) were frozen on main before their respective authors started. Three authors per model per form per study give a useful pilot and limited population evidence. The 729 resampling contrasts per complete comparison resample whole authors, not individual lines. Common teaching and rotating tasks limit generalization. B included 17 actual handoffs and one reference fallback. Guidance and tasks changed together for the final replication. We cannot assign its improvement to one cause.

The tools record a visible proxy. They exclude private reasoning, billing, hidden service messages and shell routing. No training corpus access, Rust or Go superiority, native ARM timing, general ABI inference or universal optimum follows. See the [decision record](../../docs/adr/0048-syntax-decision.md) and [roadmap](../../docs/ROADMAP-1.2.md) for what remains open.

## Replay

Run `python3 -B tools/check_evidence.py` at repository root for offline checks against [all archived JSON digests](archive.json), assignments, native grades, trial totals, application costs and timing samples. To rebuild programs and recalculate token counts, follow [A and B](README.md#reproduction), [modules](modules/README.md#reproduction), [edits](edits/README.md#reproduction), [guided](guided/README.md), [applications](apps/README.md#replay) and [timing](timing/README.md#measurements). Run each harness separately. The comparison needs the recorded toolchains and a host with AVX2.
