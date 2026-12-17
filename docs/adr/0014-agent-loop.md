# ADR-0014 — Measure project edits and build reuse

Date 2026-12-17

Status Accepted

## Context

The [agent-first policy](0011-agent-first.md) requires evaluating total effort through a correct result, including discovery, tool responses and failed work. The original interface checked only individual source files. A body error could hide the declaration needed to repair it.

## Decision

After verifying 7662166 on private main and both closed issues, closed milestone 0.3 and opened 0.4 with [#15](https://github.com/micksoudant/rillasm/issues/15) for project edits and [#16](https://github.com/micksoudant/rillasm/issues/16) for clean and repeated builds. Add a versioned rill.json with sibling entry, arguments, stdin, expected stdout and status. Provide symbols from signatures before body validation. Keep comments in conservative fmt via a syntax tree comparison. Test explicitly runs a trusted application with a timeout. No shell hooks. Ship these operations through the existing skill and CLI. Keep the optional MCP transport a separate decision pending measured value.

## Alternatives

A build script adds executable behavior to discovery. Full-file expansion loses comments. Hiding every signature behind a successful body check can force an extra source read. Adding every reference to the skill entry increases cost on simple tasks.

## Evidence

All 60 tests passed with the ARM toolchain, including the [project interface](../../tests/test_workspace.py), a packaged [example](../../examples/projects/rollup/) and CLI diagnostics. The skill validator passed. Four independent contexts handled a [caller repair](../../bench/edit/README.md), two with an archived single-file skill and two with the new project interface. Each edited draft passed all 13 held-out cases. The [ledger](../LEDGER.md) records fewer compiler calls but a 2.2% higher o200k_base cost proxy. No retries were needed. The experiment measures one package task and cannot establish a saving.

## Consequences

Retain the project interface for capability and measure leaner context routing separately. Keep this exact package and pilot hashes at the introducing revision. Track build latency independently and preserve all current target, conformance and test behavior when introducing reuse. A symbol lookup alone does not certify semantics. No isolation is provided for executing untrusted code.

### 2026-12-17 — #16 measured cache tradeoff and #15 follow-up

Finish recording the existing experiments and stop expanding the development stack. The [ledger](../LEDGER.md) records independent verification of all 60 paired ELF hashes across two runs, baseline build parity with Rust and Go, a 33.5% saving on unchanged builds and 8–9% slower edits. Keep the assembly cache explicit and off by default. Compile the exact preprocessed input fingerprinted on misses. Reject shared writable cache directories, detect accidental corruption and re-link. The cache remains trusted. It does not establish a safe boundary for executing unknown code. The launcher skips Python site initialization. All 63 tests passed including invalidation, imported body changes, corrupted entries and headers. The cached AArch64 rollup passed three cases. No decision to add a daemon, MCP server or build system.

Preserve the exact interface trial via git archive at aca06e3. An independent reviewer replayed all four solutions, finding identical 1,380-byte linked .text sections. Fixed final-draft scoring on reverts, direct-file output aliases of manifests, FIFO manifest entries and ambiguous span identities in symbol output. Two new authors repeated the same repair, changing only the card. Both passed 13/13 with 610 tokens each on the o200k_base proxy. Route simple edits to signatures first. This post-hoc retest on a known problem needs replication.

The owner clarified that base-language selection comes before further tooling. Make the next work a blocking comparison of token efficiency and expressible machine operations under [ADR-0011](0011-agent-first.md). Include semantic and assembly equivalence checks for all demos and the implementations used as references. No new development stack work or stable syntax freeze until that evidence is reviewed.
