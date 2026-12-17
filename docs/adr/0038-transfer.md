# ADR-0038 — Freeze fresh CLI development and transfer trials

Date 2026-12-17

Status Accepted

## Context

The [1.1 goal](0035-agent-efficiency.md) and [issue 44](https://github.com/micksoudant/rillasm/issues/44) require fresh costs and correctness. Fixed edits favor a short entry because the agent cannot make a new mistake in replay. The 99-token card lacks a syntax example. Reading its suggested topics would take that context to 263 tokens before command cost.

## Decision

Freeze [four CLI tasks](../../bench/transfer/README.md), controls, scoring, feedback and costs before fresh author collection. Compare three independent contexts per arm. Use the same model for the first group. Repeat separately on another model when authorized. Preserve all submissions and report losses. Start each arm from its normal knowledge and charge RillASM's required skill. Give all authors the same submission, exact edit and on-demand lookup commands. Use the 148-token candidate with a runnable example, width guidance and optional topic lookup. Keep the production skill unchanged. Deduplicate identical reference entries for alias queries like chunks,records and sum,store,kernel. Test stable order and retain all distinct overloads.

## Alternatives

Charging whole reference documents to the peers up front would invent work. Omitting skill tokens would hide the cost of an unfamiliar language. Mandatory revision traffic would penalize the short programs. Editing a prior working program tests transfer across a change. It cannot replace a separate repair of unfamiliar code. Preserve that distinction for replication.

## Evidence

Independent reviewers requested stage progression after failure, unambiguous record termination, a runnable entry and serialized submissions. They cross-checked the four oracles over 21,844 small cases and reproduced duplicate alias output. Added an exact 8 MiB case, advisory lock and lookup of packaged reference paths. The [manifest](../../bench/transfer/freeze.json) contains eight identical assembly comparisons and all four rejected mutants. The staged skill passed validation. Its example returned the expected sums on empty and all-byte inputs on both Linux targets. All 139 unit tests passed.

## Consequences

The [visible proxy](../../bench/transfer/metrics.py) omits agent internals and tool wrappers. No default change from this screen alone. Use held-out tests and subsequent tasks to verify any optimization. Keep timing of independent programs separate from changes in generated code for identical sources.
