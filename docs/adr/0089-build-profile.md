# ADR-0089 — Measure process reuse before migrating build stages

Date 2026-12-20

Status Accepted

## Context

The [2.1 baseline](../../bench/matched21/README.md) lost both clean and changed-file builds to optimized Rust. [ADR-0088](0088-release-gates.md) calls for measured steps toward a readable Rust compiler. [Issue 50](https://github.com/micksoudant/rillasm/issues/50) concerns iteration across files. The cost of the generated program is a separate question.

## Decision

Profile the pinned 2.0.0 implementation on the two small RillASM edit traces with distinct final objects. Test existing checked bytecode and batch operation independently. Compare opening one process per object, one batch per stage and one batch across a whole sequence. Include malformed source and a repair. Keep the toolchain fixed and require valid object hashes and independent behavior before treating lower latency as useful. Record raw and instrumented measurements separately.

## Alternatives

Porting the parser alone leaves interpreter startup and GCC intact. A new daemon or persistent object cache adds invalidation and ownership problems. Existing batch requests can share Python setup while rereading every source. A source comparison with externally selected files measures a different cost from recompiling unchanged inputs.

## Evidence

Two [experiments](../../bench/build21/README.md) reuse verified author sources. The first separated preparation, compiler stages and fresh commands. Batch won 31 of 32 clean comparisons but only seven of 32 preselected edits when launched anew. The second kept one batch alive, including startup, job replies and shutdown. Medians were 177–179 ms across six requests versus about 310 ms in separate RillASM processes. Two optimized Rust sequences took 226 ms each to the nearest millisecond. Compiler process lifetimes differ. Inspect the [ledger](../LEDGER.md) for losses, exclusions and host details.

## Consequences

Test a small caller that keeps a batch alive during edits, including independent authors and a new workload, before adopting a workflow. Preserve independent command behavior, staging and nonzero batch status after recovery. Keep the Rust migration staged. An opt-in Rust component should avoid measured setup costs or address a separate demonstrated need. These small traces do not establish which frontend stage dominates on large applications. No release, command, guide or compiler defaults change in this decision.

Independent review verified all 96 profile rows, 64 sequence totals, clean hashes and negative controls. The recorder recomputed the distributions. All 170 tests passed with cross tools enabled. These experiments reuse the already retired Astra and Sol programs. No new blind trial or change to the author workflow was part of this profiling step.
