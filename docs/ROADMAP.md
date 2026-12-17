# RillASM 2.0 research roadmap

[Milestone](https://github.com/micksoudant/rillasm/milestone/10) · [Decision](adr/0052-clean-slate.md) · [Ledger](LEDGER.md)

The first baseline compiles compact expressions directly to typed operations. It can build two complete byte filters. Prioritize a wider range of correct programs per token. The language can change freely. Preserve experiments and failure cases so that each change can be evaluated.

## Next experiment

**Count bytes over a threshold in a stream longer than 255 bytes.** A wrapping u8 sum loses high bits and the current entry point emits one byte per byte read. Test explicit widening and a reduction over successive blocks. Specify the result type, byte order or text format, empty input, accumulator overflow and partial final block. Compare against an independent implementation. Reject an inferred width that silently changes a result under edits. Use additional unseen tasks before adopting a general rule.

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

[ADR-0053](adr/0053-basic-efficiency.md) records the first optimizations. Keep explicit widening as the next semantic question. For the performance track, separate cold start from batched feedback and memory throughput from file I/O. Test a lower-startup implementation before predicting tenfold single-build improvements. Use fresh briefs for broader agent testing. The [first two packets](../bench/author/README.md) are retired.
