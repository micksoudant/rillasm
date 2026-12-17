# ADR-0070 — Release 2.0.0-alpha.2 for game hosts

Date 2026-12-17

Status Accepted

## Context

The [native-first plan](0069-native-first.md) needs efficient host linkage on Linux, a separate browser target, and compiler evidence from gameplay. The owner requested a fresh, skill-only builder after the release. Preserve the headless prototype separately as a measured workload for #47, #49 and #51.

## Decision

Add `obj` for native or wasm32 relocatable objects and `wasm` for import-free kernel libraries. Reuse typed C for Clang and native fallback, direct assembly where supported and atomic output staging. Make host guidance a [supplement](../../skills/rillasm/LINK.md) to the creation skill so simple tasks do not pay its cost. Update the version, citation, documentation, tests, and historic startup harness.

Optimize matching unsigned differences and numerical nonzero comparisons in the AVX2 emitter, with bounded pair handling for eligible maps of two and three elements. Keep the existing grammar. Preserve the C voyage simulation and its recorded calls for reproducible validation. Release this compiler before the independent game implementation.

## Alternatives

Keeping assembly-only output complicates native linkage. An independent WebAssembly parser would duplicate type and expression semantics. A specialized assembler launch path did not beat the old build in an exploratory run. Shared staging has less maintenance overhead. A universal tiny-map branch would affect more programs than the measured workload justifies.

## Evidence

Independent tests exercised native objects, AArch64 under QEMU, both Wasm modes, error handling, path aliases, batch jobs and guard pages. The [benchmarks](../../bench/berth/README.md) record all 294 headless calls, real and synthetic sizes, six link orders, assembly hashes, size and build-time costs. The [ledger](../LEDGER.md) preserves cross-target results. The archived startup experiment now extracts the original staging function from ac549d5 after the CLI refactor.

## Consequences

The native AVX2 gains do not imply browser speedups. Four-element inputs and cold object builds can regress. The compiler remains Python-based at build time. Host applications run independently. Keep the new game builder separate from the benchmark sources and earlier art. Evaluate its work and language feedback independently.
