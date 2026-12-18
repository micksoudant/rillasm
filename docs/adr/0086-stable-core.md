# ADR-0086 — Preserve the RillASM 2.x core

Date 2026-12-18

Status Accepted

## Context

The owner wants a version that others can build on without large changes in syntax or logic. [Milestone 10](https://github.com/micksoudant/rillasm/milestone/10), especially [#51](https://github.com/micksoudant/rillasm/issues/51), asks for independent workloads, ABI checks, installation evidence and an explicit release decision. The alpha policy in [ADR-0083](0083-callback-order.md) allowed incompatible changes. This decision replaces that policy for 2.x.

## Decision

Publish 2.0.0 with the [stability contract](../STABILITY.md) for documented kernels and applications on Linux x86-64. Keep signed and unsigned behavior, precedence, lane widths, callback order, I/O, native interfaces and basic command forms. Require backward-compatible minor releases and tested, documented corrections. Reserve incompatible changes for another major version. Update the contributor rules, roadmap, references, citation metadata, launcher version, version tests and introduction together. Preserve attribution, license and existing release history.

Fix the application parser to carry declared dimensions, fields and callback types through a reversed C subscript when the whole inner expression is a known array reference. Use the actual index token range for bounds checks. Alpha 11 returned 21 where the ordered result of `0[table](next(),next())` was 12, and accepted reads at the array length. Retain the valid one-past address case. Keep computed callees outside the ordering promise.

## Alternatives

Rejecting reversed indexing would remove a valid C-style expression. Ignoring the difference would retain target-dependent results for a documented indexed callback. Tracking every computed pointer would need a more general type analysis. Preserve the existing spelling and reuse the declared-reference metadata. Clarify C11 aliasing and the required floating-point environment instead of promising behavior under incompatible pointer access or altered rounding modes.

A promise covering every target and tool output exceeds the evidence. Continuing to allow incompatible syntax changes in minor releases would make published examples unreliable. Support the documented native core now and leave other targets, exact generated text, tooling protocols and performance outside the guarantee. The release does not claim independent hardware replication or close the remaining research by declaration.

## Evidence

Independent reviewers found the callback issue and rounding and aliasing assumptions. The application reviewer confirmed the correction at O1 and O3. See [agent trials and replay commands](../../bench/stable/README.md) and [the ledger](../LEDGER.md). Both authors' callback submissions failed the original executable oracle and passed the corrected compiler. Their unrelated kernels passed both compilers. The regression suite pins C declarations separately from generated headers, checks grouped and named signatures, default float rounding, invalid edits and stream boundaries. Replayed all alpha 11 native author drafts at O1 and O3. Integer and typed suites passed 1,001,904 calls including emulated AArch64. Earlier reference headers have different digests, while assembly and oracle digests match.

The [Rust comparison](../../bench/rust-alpha11/results.md) keeps the first run, quieter repeat, source and scripts, including the native build losses. It measures the pinned alpha 11 compiler. It does not imply overall superiority. Performance studies remain distinct from the stable behavior tests.

## Consequences

Use the [frozen fixtures](../../tests/test_stable.py) on future releases and add regression cases. Keep release archives reproducible with `git archive --format=tar.gz --prefix=rillasm-2.0.0/ HEAD` and provide SHA-256. Test the extracted archive and the README quick start. Confirm the remote main and release tag match the tested commit. If a defect surfaces after publication, record the reproducer and issue a patch. Never move a published tag. Prioritize native build latency, generated code and agent discovery under the new contract.

### Release verification

The staged Git archive passed all 168 tests without skips, the ADR check and both README examples. Rebuilding the six stream executables and five native objects from the saved Rust comparison against alpha 11 and 2.0.0 produced identical bytes per workload. The earlier timing labels stay on alpha 11. The tested implementation adds no new syntax.
