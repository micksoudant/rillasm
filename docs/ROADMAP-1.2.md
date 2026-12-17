# RillASM 1.2 research roadmap

[Milestone 10](https://github.com/micksoudant/rillasm/milestone/10) · [Decision](adr/0044-research-plan.md) · [Reproduce the probes](../bench/strategy/README.md) · [1.1 release](https://github.com/micksoudant/rillasm/releases/tag/v1.1.0)

**Keep the 1.x language stable. Test whether agents can describe more work in each expression and whether the compiler can optimize familiar loops automatically.** Prioritize correct native programs, then total tokens per correct result. Human readability breaks ties. The comparisons below guide research. No new grammar or compiler feature has shipped.

## Why change direction?

In the [1.1 CLI trials](../bench/transfer/README.md), RillASM required less submitted code than either peer. Learning and lookup consumed the advantage. Three independent reviews challenged the representation, teaching method and backend. Their recommendations converge on reducing both the amount of code an agent has to *invent* and the amount it has to *read*.

The table uses o200k totals for three agents per model, four tasks each, all 12 results correct. The target is at most 70% of each optimized peer's total. Go set the tighter historical limit.

| Cost across 12 results | Astra | Sol |
|---|---:|---:|
| Rust / Go observed | 2,095 / 1,734 | 2,220 / 2,015 |
| RillASM 1.1 short workflow observed | 2,169 | 2,248 |
| Of which submitted code | 851 | 921 |
| Of which all other traffic | 1,318 | 1,327 |
| Target ceiling | 1,213 | 1,410 |
| If all other traffic fell to Go's 735 | 1,586 | 1,656 |
| Further code tokens to save in that scenario | **373 (44%)** | **246 (27%)** |

The [static scenarios](../bench/strategy/budget.json) also tested a 50-token starter and dense ASCII together. Optimistically holding behavior fixed, they project 1,735 and 1,780 tokens. Both miss the target even before paying to teach dense syntax. Keep ASCII and Han as controls. A shorter alphabet alone has low priority.

## First question · Which syntax transfers best?

The [120-context decision](../bench/syntax/RESULTS.md) follows the [eleven-form screen](../bench/notation/README.md). Compact ordered inputs and a map or reduction marker account for about three quarters of the handoff savings. Test grouped ternary first on mixed workloads. Keep postfix for batch comparisons. Neither spelling replaces 1.1. Guided edits saved only 1.6–1.7% from ternary versus ordinary infix, and the two-file program saved under 6% from dense blocks. Preserve the select constraint and compiler hint. The [native audit](../bench/syntax/timing/README.md) identifies operand order and predicate multiplication as separate AVX2 risks.

The [opt-in compact kernel implementation](../agent/KERNEL.md) supports the grouped form and [explicit typed signatures](../bench/basics/typed/README.md). The [teaching pilot](../bench/teaching/README.md) found that almost all of the matched skill savings came from examples. Preserve the 79-token card for grouped kernels and validate mixed use separately. The [motion experiment](../bench/compact/README.md) verifies matching assembly and smaller source. Keep the remaining CLI startup cost and independent mixed-workload evaluation open before promotion.

## What to do first

| Order | Work and owner role | Decision to make |
|---|---|---|
| 1 · P0 | [#46 · Evaluation](https://github.com/micksoudant/rillasm/issues/46) | Syntax pilots frozen and complete. Freeze wider comparisons, new families, peer guidance, repeated edits and stopping rules before further recruitment. |
| 2 · Done | [#52 · Syntax](https://github.com/micksoudant/rillasm/issues/52) | [Shortlist recorded](adr/0048-syntax-decision.md). Retain the 1.1 default. |
| 3A · P1 | [#47 · Compiler](https://github.com/micksoudant/rillasm/issues/47) | Isolate the two observed AVX2 losses. Test checked word indexing on existing loops, then measure whether vectorizing adjacent reads earns the extra code size. |
| 3B · P1 | [#48 · Agent tools](https://github.com/micksoudant/rillasm/issues/48) | Preserve actionable select diagnostics. Find the smallest example and type information that preserve first-draft success. |
| 4 · P1 | [#49 · Language and library](https://github.com/micksoudant/rillasm/issues/49) | Test reusable operations independently of how the agent spells them. Reuse 3A for lowering and 3B for guidance. |
| Conditional · P2 | [#50 · Editor](https://github.com/micksoudant/rillasm/issues/50) | Proceed only if large edits spend enough tokens repeating unchanged text to pay for a new interface. |
| 5 · P0 | [#51 · Independent verification](https://github.com/micksoudant/rillasm/issues/51) | Replicate on untouched tasks, retain losses and decide what qualifies for 1.2. A documented rejection can close an experiment. |

The two P1 studies in step 3 can run independently. Keep their results separate before measuring the combination. Record decisions and results in ADRs, refresh the ledger with an independent reviewer and integrate verified changes on main.

## Make ordinary code faster by default

The [adjacent-word probe](../bench/strategy/README.md#checked-word-loads) counts increases between consecutive unsigned 16-bit words. Its source is 52 tokens. No new keywords are needed. With an index in whole words, the compiler can check `i < len(b)//2` before calculating the byte offset. On this fixed loop GCC emitted **identical assembly** for checked and unchecked word access on both Linux targets.

| Fixed program on x86-64 | Large random input, two runs | Linked code |
|---|---:|---:|
| Current lowering | 2.989 / 3.016 ms | 933 bytes |
| Check in whole words | 2.818 / 2.772 ms | 933 bytes |
| Read adjacent words, keep byte checks | 3.103 / 3.316 ms | 996 bytes |
| Read adjacent words, check in whole words | 2.648 / 2.744 ms | 1,276 bytes |

Start with the scalar change. The vector version gained 9–11% against current on this input but added 37% to linked code. Its second run saved only 0.028 ms over the simpler scalar alternative. Test whether the extra path pays for itself on new shapes and sizes. These timings include startup and I/O. There is no native ARM timing result.

1. Match bound operations after type checking. Require a nonwrapping doubled offset, correct endianness and safe unaligned access. Simplify a unit-step range only when its index is immutable and the end is evaluated once. Preserve saturation for general steps.
2. Consider adjacent reads only when previous values are safe to reread. Preserve the first comparison, final live state, aliases, evaluation count and traps. Fall back on uncertainty. Test mutated aliases, offset slices, odd tails, wraparound and unrelated loops that must remain unchanged.
3. Map [GCC optimization reports](https://gcc.gnu.org/onlinedocs/gcc/Developer-Options.html) back to source in a developer tool. Return one location and a reason on request. Measure the bottleneck before selecting a rewrite. In this checkout nine of eleven apps emitted identical x86-64 and dispatch assembly. Only Base64 and wc differed. This comparison cannot tell whether ordinary GCC loops already vectorized.
4. For record output, separate branches from buffering. The [1.1 rewrite](../bench/transfer/README.md) improved a known random workload from 18.30 to 6.37 ms but lost on uniform data. Keep flushing and errors observable. Offer batching only with explicit compatible semantics. Test immediate and buffered output under both predictable and unpredictable input.

## Make each agent decision do more work

Consider the same word task in two forms. The first is supported today.

```python
def main():
 b=slurp();n=0;p:u16=65535
 for i in range(len(b)//2):
  x=load16(b,i*2);n+=x>p;p=x
 print(n);return 0
```

This **14-token sketch** is a research question. It does not compile in 1.1.

```text
print(sum(b>a for a,b in adjacent(words16le(stdin))))
```

Try a library using ordinary functions first. Then express the same typed operations in the shortlisted notations from #52. The sketch illustrates one possible spelling. If results are inconclusive, retain the current control. Compare against hand-written loops and equally capable Rust and Go libraries. Keep the 1.x source as an inspectable expansion. Require a useful operation on two independent task families before adding syntax. Reject a helper that merely encodes a benchmark answer.

- **Adjacent values and wide reductions.** Decode complete little-endian pairs, ignore one trailing byte and carry partial words across chunks. Specify the width of each lane separately from the accumulator. Test 255, 256 and 257 hits, unsigned wrap and signed comparisons. Avoid allocating an intermediate array for each operation. [Futhark's fusion rules](https://futhark-book.readthedocs.io/en/latest/fusion.html) motivate this separation.
- **Reusable state across chunks.** A block of true/false values can report its length, longest prefix, longest suffix and longest internal run. Combine neighbors by considering the left suffix plus right prefix. Test every split of short sequences before optimizing. Try segmented maximum with resets separately. Include empty records, consecutive delimiters and a state machine that cannot be combined this way.
- **Blueprints.** Keep records, spans and explicit exported signatures. [Static methods](../bench/blueprints/README.md) reduced source in the follow-up yet increased total traffic on both models. Revisit only when several call sites can repay the declaration and lookup cost. Test two equal layouts with different behavior and an imported method edited by a fresh agent.

A [deliberately optimistic sketch](../bench/strategy/budget.json) of all four known tasks totals 1,083 tokens including its proposed guide and common traffic. It assumes perfect submissions with no lookup or repair and was designed after seeing the answers. Its margin against the Astra target is only 130 tokens. No speed or usability claim follows. Freeze the vocabulary before anyone designs the new comparison tasks.

## Teach just enough to make the next decision

| Agent problem | Experiment | How it could lose |
|---|---|---|
| Learning a new language | Compare the 148-token guide with a 50-token checked example in the restricted harness. Separately test a real cold installation with the full skill. | One extra 98-token lookup per author consumes the projected gain. A whole-input example can teach the wrong algorithm for streaming. |
| Guessing at a broken call | Return expected and actual types, positional names and at most two relevant in-scope bindings on request. For example, `need Span[Stats] got Stats`. | Same-typed arguments can still be swapped. Include public examples that distinguish them. Never reorder effects or infer intent from types alone. |
| Debugging a valid but wrong program | Show the smallest failing **public** fixture, first mismatched byte, or first divergent live-input frame. For proven empty allocations, explain `Stats(1)` versus `Stats(0)`. | Never derive a cause from a signal alone, expose hidden cases or silently rerun effectful programs. Preserve ordinary production assembly. |
| Editing a large module | Let a short, single-use diagnostic handle designate a replacement expression. The tool retains exact source, dependencies and revision. Give peers equivalent edits. | [Existing edit guards](adr/0037-edit.md) cost more than they saved on tiny changes. Reject stale or ambiguous targets. Keep whole-file fallback. Compare CLI and MCP including schema costs. |

[Hazel and TypeScript research](https://arxiv.org/abs/2409.00921) motivates local type context. [Synchromesh](https://arxiv.org/abs/2201.11227) separates retrieving examples from constraining generation. [FeedbackEval](https://arxiv.org/abs/2504.06939) motivates directly testing what feedback improves repair. These studies used other settings. Test transfer by giving a fresh agent another author's project and changing the requirements.

## How to decide

**First freeze the comparison.** Use new binary processing, bounded streaming, multi-module repair and graphical tasks. Keep the existing eleven apps and Skylark live-input replay as regressions. Use separate families for exploration and replication. Commit oracle hashes, workloads, allowed tools, attempt limits, order randomization and acceptance rules before authoring. Verify that plausible wrong programs fail. Keep hidden inputs outside author access. Retire a task from blind use after disclosure.

**Compare like with like.** Start each pilot with at least three independent contexts per arm and model, using Astra and Sol where available. Pilot results screen candidates. Estimate replication size from between-author and between-task variation before opening the new set. Compare cold creation, four and sixteen edits in one context, and a fresh handoff. Give peers the same task information, equivalent editing and library access, and their best measured guidance. Separate the effect of the transport, the library, the syntax and the compiler. Compare the best combined workflow with the best peer workflows. Publish negative and inconclusive results.

**Measure all traffic.** Sum instructions, task context, tool definitions and calls, replies, retries, submitted code, helper calls and abandoned attempts. Divide by correct final results. Zero successes cannot win. Preserve the historical visible proxy separately when telemetry differs. Report both tokenizers, actual usage and cache costs where observable, first and final correctness, time to first correct solution, clean and incremental build time, startup, throughput, memory and linked size. Report uncertainty by resampling whole authors and workload families. Never count multiple edits as independent authors.

**Proposed promotion rules for #46 to freeze**

- Block wrong code, changed ABI, lost traps, invalid lifetimes or wrong-target edits. Require independent oracles, equivalent assembly for representation changes, and justified assembly differences for optimizations. Verify x86-64, portable and emulated AArch64. Native performance claims require the corresponding hardware.
- Advance an agent default only with no lower first or final success on either model and at least 10% lower total cost against the best applicable 1.1 control on each model, repeated on unseen families. Require a positive saving across the preregistered uncertainty interval. Keep **30% below both optimized Rust and Go** as the separate stretch target, evaluated per model against newly measured peer totals.
- For automatic compiler changes, seek at least 5% lower median time on a named bottleneck in two shuffled series and a held-out win over the best simpler alternative. Investigate every repeatable regression above 5% in runtime or ordinary build time. Keep changes experimental while regressions remain unexplained. Publish size and memory costs alongside speed.

## Beyond the first milestone

Explore offline schedule selection for tiled transpose and JPEG using the existing tuner and [Halide's separation of algorithm and schedule](https://halide-lang.org/). Search during development and ship a deterministic selection rule with a fallback. Consider dispatching only hot regions so the program keeps one copy of I/O. Wait for native ARM measurements before tuning ARM thresholds.

Try [type-constrained decoding](https://arxiv.org/abs/2504.09246) only where the inference system exposes that control and invalid syntax or types dominate failures. Four of six failed repair drafts in 1.1 compiled and read an empty array. A grammar mask would allow them. Longer term, publish a versioned corpus of reviewed examples, single-rule mutations, diagnostics, corrections and outputs with provenance. Separate evaluation by semantic family and edit lineage before publication. Keep a full compiler rewrite, broad MCP service, new alphabet and custom tokenizer out of the critical path for these experiments.
