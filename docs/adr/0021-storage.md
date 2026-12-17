# ADR-0021 — Share typed storage facts across native routes

Date 2026-12-17

Status Accepted

## Context

The [0.5 plan](0010-road-to-1-0.md) needs common layout, alias and lifetime facts. Before [issue 26](https://github.com/micksoudant/rillasm/issues/26), the ABI builder, AVX2 emitter, call checker and record operations derived related facts from annotation strings, local names and a length table. The short contract only mentioned disjoint kernel outputs. The original C reference also requires disjoint outputs in ordinary functions. An ordinary function can forward its parameters directly to a kernel.

## Decision

Use an immutable [storage descriptor](../../skills/rillasm/scripts/storage.py) for each argument and local binding. Track type, element, byte stride, extent in elements, permissions, storage origin, defining scope, possible owners and nominal record layout. Retain the source spellings for syntax tools. Use descriptors for checking calls, computing lengths and element addresses, generating C signatures, assigning vector arguments, tuning and querying record identities. Preserve all bounds checks. No change to source syntax, exported ABI or target selection.

Assign independent roots to local allocations and each output. Treat external inputs conservatively as possibly overlapping. Reject any repeated root involving a typed output, including through forwarding. Distinguish shared incoming lengths from local constants. Byte slices and record views inherit their sources' roots. A conditional borrow carries both possible roots. A block can introduce views only of live roots. Removing that block drops its names. Retain the existing restrictions on rebinding, storing or returning borrows. Clarify the existing disjointness requirement for foreign callers in the [contract](../../skills/rillasm/references/contract.md).

## Alternatives

Keeping the parallel length table and checking aliasing by spelling alone leaves the two emitters free to disagree. Restricting every input would reject legitimate overlapping reads. Removing checks on views would require proof of each access, including overflow and every control-flow path. This change carries no such optimization.

## Evidence

All 99 tests passed. The [guarded caller and replay instructions](../../bench/storage/README.md) cover 28,896 calls per version, with matching reports against 9aba5b1. The seeded [stress test](../../bench/storage/stress.json) passed 95,000 calls across 500 generated expressions in map and reduction form. Direct AVX2 executed 70,832 calls. GCC executed 24,168 including fallback. The five-route lane report matched, as did 66 current and 59 historical assembly outputs. The target matrix matched on native x86-64, portable and emulated AArch64. macOS ARM64 only linked. The skill and evidence validators passed. The [ledger](../LEDGER.md) records small increases in CLI time. Retain this cost for shared correctness checks and monitor future builds.

## Consequences

The representation models lexical storage and checked lane operations. It does not prove arbitrary foreign pointers safe or give general alias analysis for arbitrary programs. Keep the default syntax and existing version during this migration. Independent reviewers found additional release blockers. Track dropped record fragments and selected-file byte reads in [issue 27](https://github.com/micksoudant/rillasm/issues/27), and accidental graphics dependencies from user identifiers in [issue 28](https://github.com/micksoudant/rillasm/issues/28). Address them separately before a release candidate.
