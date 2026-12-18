# ADR-0081 — Reduce literal parsing costs, check record members and simplify unsigned lanes

Date 2026-12-18

Status Accepted

## Context

The [previous release](0080-paired-targets.md) left a paired build regression and gaps in array diagnostics. A larger Archipolia source snapshot contains several megabytes of generated strings. An agent asking about the camera must still parse all those units. An audit also found alternate spellings for byte reductions that lost optimized code. This decision covers [milestone 10](https://github.com/micksoudant/rillasm/milestone/10) issues #46 through #51.

## Decision

Release 2.0.0-alpha.7 with the same grammar. Match ordinary string contents in runs to reduce regex stack use. Build a C-safe quoted filename once per unit, preserving UTF-8 and escaping controls, quotes, backslashes and question marks. Report C11 trigraphs at their original string location. Keep a second check on generated text. Preserve names and signatures in context output when large bodies or initializers are omitted.

Carry known record fields and dimensions through simple type aliases, member selection, indexing and direct dereferences. An unknown pointer length stays unknown. Permit valid one-past addresses. Share the checks between translation and indexing.

Simplify unsigned comparison selects, subtraction of zero, redundant masks and high-bit predicates after validation. A widened input or a product of two inputs has a known unsigned upper bound. Only remove a mask that retains every bit through that bound. The square bound 65,025 has holes in its bit pattern and cannot serve as its own identity mask. Keep floating-point operations unchanged.

Keep Python as the reference compiler. Separate direct kernel emission from C11 application lowering when deciding where a native implementation could help. Update the [roadmap](../ROADMAP.md), reference documentation, public overview and [ledger](../LEDGER.md) with the evidence and next decisions.

## Alternatives

A new asset syntax would require generators and agents to change their inputs. The measured lexer improvement applies to existing files. Unrestricted pointer tracking would require stronger type and alias guarantees. Replacing the whole frontend or adopting a new backend now would combine several distinct performance questions. A second compiler implementation would also require a durable conformance corpus.

## Evidence

The [public probes](../../bench/alpha7/README.md) include source queries, exact kernel outputs and binary comparisons with prior optimized spellings. Independent reviews checked 12,500 unsigned expression evaluations and 360 member-bound cases. The focused implementation checks also covered 1,280 grouped index and address cases and 20,480 select and mask cases. Regression tests exercise malformed strings, non-BMP filenames, escaping, one-past pointers, vector tails and ABI-sensitive widths.

All 156 tests passed. Replaying the previous agent solution produced 2,000 matching answers per target. The larger private snapshot retained identical context, emitted C, assembly and both objects. The 0.9.2 game retained six artifact hashes and passed 111 scenarios, the wheel check and the native versus WebAssembly traces. Vertex and uniform hashes matched over 16 frames. No game kit was upgraded.

## Consequences

The frontend now rejects more invalid member indices before target selection. Dynamic indices, pointer arithmetic and record values returned by arbitrary calls remain outside these checks. Query text size was unchanged on the measured game query. No fresh agent comparison or frame-rate claim follows. Full build timing includes severe stalls, and the paired build regression remains unresolved. The next step is a controlled comparison of individual compiler stages and parallel recipes on separate workloads and hardware.
