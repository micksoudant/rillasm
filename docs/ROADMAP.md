# RillASM 2.0 research roadmap

[Milestone](https://github.com/micksoudant/rillasm/milestone/10) · [Decision](adr/0052-clean-slate.md) · [Ledger](LEDGER.md)

The first baseline compiles compact expressions directly to typed operations. It can build two complete byte filters and a streaming counter. Prioritize a wider range of correct programs per token. The language can change freely. Preserve experiments and failure cases so that each change can be evaluated.

## Agent token budget

[ADR-0060](adr/0060-example-guide.md) selects the 103/102-token example guide after testing [competing syntax and teaching options](../bench/author/width/examples/README.md). Keep the current basic grammar open to revision. Reuse none of the retired authoring tasks. Compare the next alternatives with a fresh control and an independent reviewer.

For #46 and #48, prioritize multi-turn edits with fixed public interfaces. Compare full declarations with expression-only updates, including a handoff without retained context, a change to an unused parameter and a repair after a failed check. Charge the guide, retrieved context, commands, actual diagnostics and retries. Test a grouped-only workload where omitting that shorthand from the starter guide could increase source cost. Report per-model accuracy before aggregate tokens. A scripted repair in [one pilot](../bench/author/width/ready/README.md) cost 50 tokens, more than the 21 saved in the draft.

## Next experiment

**Exercise widening on new programs before freezing syntax.** [ADR-0055](adr/0055-widening-sums.md) delivers the [stream counter](../demos/count.rk) and explicit widening before arithmetic. Next, test a second reduction and a multi-stage pipeline with unseen briefs. Compare source, instructions and retries against the existing guide. Require correct interface edits, independent expected results, partial blocks and empty input. Measure when a fused implementation beats both separate and tiled loops.

| Priority | Investigation | Evidence to collect |
|---|---|---|
| P0 [#46](https://github.com/micksoudant/rillasm/issues/46) | Freeze new evaluation tasks, controls and stop conditions | Separate first drafts, repairs, cross-agent handoffs, repeated edits, compiler timing and code quality. Record all visible context, commands, replies and failures. |
| P1 [#49](https://github.com/micksoudant/rillasm/issues/49) | Widening, stream state and reusable functions | Test reductions across blocks, then compose pure operations. Check fusion against a scalar oracle and inspect memory traffic. |
| P1 [#47](https://github.com/micksoudant/rillasm/issues/47) | Native lowering | Measure mask operations and operand order, then adjacent reads as the language gains bounds and indexing. Compare speed, code size and compiler cost independently. |
| P1 [#48](https://github.com/micksoudant/rillasm/issues/48) | How little must an agent read? | Compare the checkout skill against shorter examples and on-demand diagnostics on fresh tasks with GPT-6.3 Astra and GPT-6.2 Sol. |
| P2 [#50](https://github.com/micksoudant/rillasm/issues/50) | Large edits | Consider an editor or MCP only if repeated copying or repair consumes enough tokens to justify it. |
| P0 [#51](https://github.com/micksoudant/rillasm/issues/51) | Independent replication | Verify untouched workloads, build reproducibility and installations. Publish failures as well as improvements before deciding release scope. |

The longer-term scope includes explicit memory lifetimes, general control flow, reusable data definitions and a graphical application. Choose new demos for their operations. There is no requirement to port the prototype portfolio.

## What qualifies

Verify behavior, including error cases, before timing. A wrong-code finding blocks adoption. Require reproducible input and output checks, targets and sample spread. Minimize total tokens per correct agent solution while guarding first-pass success. Evaluate speed against matched implementations, including optimized Rust and Go where practical. Source size, assembly shape, build time and runtime are separate measurements. No prior result transfers automatically to 2.0.

## Basic optimization results

[ADR-0053](adr/0053-basic-efficiency.md) records the first optimizations. The first widening experiment follows in ADR-0055. For the performance track, separate cold start from batched feedback and memory throughput from file I/O. Test a lower-startup implementation before predicting tenfold single-build improvements. Use fresh briefs for broader agent testing. The [first two packets](../bench/author/README.md) are retired.

## After the independent review

[ADR-0054](adr/0054-compiler-experiments-and-peer-baseline.md) records the first [peer comparison](../bench/peers/README.md) and [fourth session review](FOUNDATIONS.md). The language still has substantial gaps. The first widening step is complete. Pursue the remaining work in parallel.

1. For #49, retain the 255 × 255 and long stream tests while expanding coverage. Compare separate, fused and tiled operations. Allow the compiler to decline fusion on register pressure or measured regressions.
2. For #47, preserve direct vector output while reducing compiler startup. The sub-millisecond prototype supports a single stream. Compare generated code size and short and long inputs before selecting unrolling or overlapping tails. Include the baseline x86-64 clamp where Rust led.
3. For #46 and #48, freeze unseen briefs before running fresh agents. Test mixed stream and library files, the `k` scalar convention, interface preservation and expression-only handoffs. Charge the guide, commands, replies, failed edits and any state recovery. The scripted replay saved only 42 o200k_base tokens beyond terser prompts.
4. For #51, replicate the peer results independently on another machine and add a stateful workload. Keep startup, I/O, arithmetic and agent accuracy separate.
