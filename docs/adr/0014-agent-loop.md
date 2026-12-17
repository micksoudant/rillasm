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
