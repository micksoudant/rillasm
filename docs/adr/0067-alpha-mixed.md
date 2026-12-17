# ADR-0067 — Release 2.0.0-alpha.1 with independent backend selection

Date 2026-12-17

Status Accepted

## Context

The owner asked to work through the next release and the game. [ADR-0065](0065-adversarial-review.md) identified a loss of optimized code when another declaration shared the file. Address #47 and #51 in a scoped public prerelease. The general-purpose language experiments remain open.

## Decision

Select the stream emitter for a supported main on x86 regardless of sibling functions. The default on Linux x86-64 follows the presence of main. Other exports can use direct AVX2 or the existing C path. Emit GCC output before Intel syntax. Use the syscall driver for all-direct native programs and the C driver for programs that need GCC. Preserve explicit portable, GCC and strict direct modes. Update the CLI, citation, startup checks and documentation to 2.0.0-alpha.1. Publish a matching prerelease tag before starting the game.

## Alternatives

Splitting files manually exposes a compiler detail to authors. Dropping unused exports would break callers. Linking with the syscall driver when GCC may introduce runtime dependencies would make build success unpredictable. A stable 2.0 release would promise more than the tested subset.

## Evidence

Independent tests reproduced the previous failure before the change. The new [mixed file tests](../../tests/test_mixed.py) exercise guarded arrays, all exports, alternate declaration orders, fallback, strict backends, missing GCC and linked programs. The [same-caller comparison](../../bench/review/README.md) verifies identical standalone and mixed machine code for the energy entry on both x86 targets. The [ledger](../LEDGER.md) includes the observed losses and gains. The startup and AVX2 verifiers use ac549d5 for archived source hashes, retaining live assembly comparisons for the AVX2 kernels.

## Consequences

The alpha keeps the existing grammar. A mixed executable can still require GCC, and the measurements cover one machine. Retain the archived release for replication, test larger workloads and keep sparse-edit and composition studies on the roadmap.
