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

### 2026-12-17 — #18 whole application and module edit

Use a [two-file heatmap](../../examples/projects/heatmap) as an application-sized counterexample to selecting syntax on small arithmetic alone. The [frozen study](../../bench/heatmap/README.md) compares regular, ASCII and Han RillASM with Rust and Go. Implement explicit sibling imports and function exports in the research unpacker. Stage each sibling separately. Reject a reserved call alias even when followed by an identifier ending in import. Independent review reproduced an expansion of a user call U(1) into a cast returning 1 instead of the function's 11. The archived original adapter is only for replay. The current [tests](../../tests/test_heatmap.py) exercise the rejection, ABI, three equivalent assemblies, multiple targets and exact bytes.

All 16 submissions passed, including 544 native and 408 emulated checks across the two studies. A separate recorder reproduced both sets of results, token counts, fixture hashes and timing statistics. The [ledger](../LEDGER.md) preserves the losses. The lowest initial RillASM source cost was ASCII. Counting supplied context made plain cheaper and Go beat all three. Two short-card Han authors were cheaper again on a known brief. Different choices about how to emit the header explain part of the change. There is insufficient evidence to promote a new default. A shorter card should retain crucial effects such as say writing text verbatim without a trailing newline.

Retain the existing default, explicitly declare exported signatures and continue grammar research separately from the toolchain. Treat compiler-caused misbehavior as a blocker. The supported control covers the original applications, multi-file rendering and the arithmetic improvements, with bounded evidence. Open questions include larger edits, other models, failed attempts, call-site width inference and whether array update syntax can avoid repetition while preserving exactly-once evaluation. The [future systems experiment](../FUTURE.md) remains outside current support.

Independent review also checked 48 reserved aliases, 18 shuffled rasters across six execution routes and 72 renderer calls linked to a separate caller that observed the input buffer after rendering. All preserved the expected results. The complete suite passed 73 tests and the fixed adapter passed the independent packet replay.

### 2026-12-17 — #19 outside-kernel systems feasibility

Use existing syntax to test [one bitmap operation](../../bench/bitmap/README.md) with an independent C control. Compare the two-argument entry bytes after supplying the missing word count in a small C adapter. Avoid a new backend or kernel changes. The default AArch64 compiler vectorized the source. Compiling the C lowering under matched integer-only constraints produced the same entry bytes as C on both targets. The independent reviewer also found that another primitive, population count, introduced an undefined helper on both. Retain that case in the probe.

This demonstrates one capability and two constraints on architecture support. The source still includes hosted headers. The harness uses neither the Linux build nor its implementation. Kernel flags, ABI integration, kernel-specific tests and any speed advantage remain unverified. Keep a kernel port outside the 1.0 milestone. The next systems task would require a real profile before adding features.

### 2026-12-17 — #20 ordered updates and narrow indices

Allow a single unsigned variable as a checked index across text, arrays, buffers and spans. Require u64 for index arithmetic to avoid silently choosing where narrow expressions wrap. Accept typed compound updates on byte buffers and local Buf elements. Reject read-only and write-only targets. Retain the operation when expanding source, since textual substitution can evaluate an index twice. Keep the compatibility syntax as the default. No new tools or input formats are required.

Independent review found an order dependency in compound record division. With a field initially 5 and a right operand that writes 100 to the same field and returns 3, signed division printed 33 while unsigned division printed 1 on the native compiler. Ordinary operands previously had unspecified order. Strengthen the contract for compound updates. Evaluate and check the address, snapshot the old value, then evaluate the right operand and write the result. The [regression](../../tests/test_updates.py) checks aliasing, remainder, observable index effects, permission failures, invalid indices, bounds, wrap, shifts and source forms. Signed division now prints 1 on native and emulated targets. Keep ordinary expression order unchanged.

Use [the updated heatmap](../../examples/projects/heatmap/main.rill) as the example, preserving frozen trial answers. The [replay](../../bench/heatmap/updates.py) shows 111 to 102 project tokens and unchanged target assembly. This does not establish independent agent savings. Recheck all 59 original assembly comparisons, the bitmap scan, all 16 heatmap drafts, the evidence audit and the skill manifest. All passed, along with the full 78-test suite. Clarify the card count, piped input, compiler dependencies and local Node resolution in the reproduction guide. Refresh the installed skill after comparing its previous contents with the repository. Keep the syntax gate open for coverage and maintenance evidence. Neither total agent cost nor universal instruction coverage is settled.

### 2026-12-17 — Integrated comparison

[ADR-0028](0028-baseline.md) records the 0.5 compatibility decision and whole-corpus checks after the additional authoring, editing, platform and demo trials. Keep this gate in force for changes to semantics, source representations and generated code. No experimental grammar has qualified to replace the current one.
