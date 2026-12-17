# ADR-0015 — Gate syntax on expressible efficient code and stable behavior

Date 2026-12-17

Status Accepted

## Context

The owner clarified that base-language validation means finding the least costly agent representation that can express efficient machine operations. Parsing alone cannot answer that question. A shorter spelling can hide a change to the caller contract or lose a fast implementation. A zero-defect objective requires reproducible compiler and application checks. A finite suite cannot guarantee universal optimality or prove the absence of all bugs.

## Decision

Apply [ADR-0011](0011-agent-first.md) before further development stack expansion. Close the finished 0.4 agent loop milestone and open the base language milestone with [#17](https://github.com/micksoudant/rillasm/issues/17) for arithmetic and ABI tests and [#18](https://github.com/micksoudant/rillasm/issues/18) for independent application and maintenance evidence. Version the integrated compiler 0.4.0. Preserve the existing source interface. Keep research formats separate and require explicit selection. Do not freeze 1.x or switch defaults on these results.

For each candidate, first check correctness with an independent oracle. Preserve public signatures, argument order, access permissions, aliasing rules, lifetimes and error behavior. Exercise empty inputs, signed and unsigned boundaries, overflow, unaligned data, vector tails and edits. Require identical assembly for equivalent spellings on each supported route or investigate and measure any difference. Compare source tokens separately from all-attempt cost per correct solution. Regressions or missing evidence stay visible. A wrong-code finding blocks release until a reproducer and a verified fix exist. Keep the graphical replay and all scoped application checks in the gate.

Accept unsigned shifts, comparisons and conditional selection in pure lane expressions. Use a typed expression tree for GCC and direct AVX2. Keep the source AST separate for an independent arithmetic oracle. Apply width-masked shifts, unsigned min/max selection, modular power-of-two multiplication and algebraic identities after type checking. Add scalar mulhi for exact unsigned 64-bit high product. Its arithmetic helper is included only when needed. Preserve ordinary source and C calling conventions. For the new [research forms](../../agent/README.md), prefer testing compact declared operands over implicit inference for future interface changes.

## Alternatives

The old kernel operations +, −, *, &, | and ^ preserve congruence modulo 2 for equal low input bits. This property survives arbitrary composition. But 0 and 65536 have the same low bit, while x xor (x >> 16) produces 0 and 65537. The old pure lane grammar therefore could not express that operation. An indexed loop could do it with extra annotation and bounds context. Shortening identifiers would never fix the gap.

A program with raw assembly can specify particular instructions at the cost of target and register constraints. No stable escape is accepted without clobber, memory, portability and calling convention checks. The present grammar cannot specify every instruction, instruction schedule or memory interaction. Still open are explicit fused versus separate floating-point behavior, widening and carry chains, arbitrary permutations, gathers and scatters, concurrency and target-specific operations. Exact lowest cost depends on the tokenizer, workload, hardware and agent.

## Evidence

The [reproduction guide](../../bench/lanes/README.md), [results](../../bench/lanes/results.json) and [ledger](../LEDGER.md) cover six programs, four kernel spellings, checked loops and five compiler routes. The [compatibility run](../../bench/lanes/compat.json) compared 59 assembly outputs against 07ec6e3, including every demo. An initial ARM comparison exposed changed local function labels from an unused helper. Isolating that helper restored identical output. All 71 tests passed, including independent integer results, lifetime failures and malformed input. The original dense pilot replay passed 810 checks. Skylark's SDL dummy test passed and the video SHA-256 stayed afde50d4ff04b858fdb97b03d64177b74f11a364e545a4a1487811f5353dfc3d.

Independent reviewers detected a non-power-of-two unroll that could produce wrong sums in the Python backend, a tab bypass of reserved aliases, Unicode normalization collisions, cross-statement continuations and order-dependent constant conflicts. Reject them and test each family. Reject unsupported dense record conversion cleanly. The independent random check passed 75,744 cases across GCC and supported direct unroll widths. Kernel literals have the declared lane width even inside comparisons. Ordinary unconstrained literal comparisons use u64. Document and test this distinction.

The [eight-author study](../../bench/lanes/answers.json) found a real tradeoff. Both implicit authors added a reference to b masked by zero to retain it in a maintenance edit. This originally produced extra direct instructions. Folding pure zero identities made all final assembly equal. The grouped spelling declares abk regardless of later expression changes. Both grouped authors solved the task without the dummy operation. That pair was a follow-up on a known brief. The shortest static form remains unsafe as an implicit public ABI rule.

## Consequences

The [roadmap](0010-road-to-1-0.md) now puts the whole-application syntax gate ahead of new tooling. Carry the original parser as a compatibility control. Require new held-out programs, unsuccessful attempts, comparisons across models when available, and frozen callers on maintenance tasks. Test algorithms and generated instructions separately. A [future Linux bitmap experiment](../FUTURE.md) can test freestanding constraints. A full kernel rewrite is outside the 1.0 scope. No host kernel is modified.

### 2026-12-17 — Integration record

Re-ran the [matrix](../../bench/lanes/conformance.json) as 0.4.0, with only the version field changing. The independent evidence recorder checked the frozen packets, eight replays, counts and high-product comparison. Carry the grouped declaration candidate forward experimentally. The shortest file does not have the lowest cost in the maintenance trial. The native high product produced four instructions just like optimized Rust, with interchangeable input registers. A 100× speedup has no support here. Refresh the installed skill from the tested repository package after verifying the previous copy matches c52d113. Update both agent instruction files to point to this gate.
