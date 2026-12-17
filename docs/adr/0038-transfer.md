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

### 2026-12-17 — Two-model results and follow-up

The owner selected GPT-6.3 Astra and GPT-6.2 Sol. Used fresh contexts for all 24 assignments under 715afa6. The [ledger](../LEDGER.md) and [reproduction commands](../../bench/transfer/README.md#results-and-follow-up) preserve raw attempts, feedback, controls, scores, uncertainty and timings. All finalists passed. The two failed 1.0.1 attempts and subsequent repairs remain in the costs. Independent recording verified the packets, reconstructions, targets, both tokenizers and resampling. The offline audit checks source identities, outcomes and timing summaries.

The candidate saved 77.7% and 79.6% relative to 1.0.1. All baseline authors opened the long I/O reference. The candidate required no diagnostic on these tasks. Short source alone could not compensate for the entry packet and other context against Rust or Go. Neither group met the peer target. The original 1.0.1 choices also produced faster programs on some jobs. Retain the detailed default and offer an explicit short profile. Avoid attributing a workflow difference to compiler code generation.

Independent review suggested removing unpredictable branches and using explicit batch output. Rechecked the [rewrites](../../bench/transfer/tuned) and variants on both targets and compared timings on random and uniform inputs. Publish the speedups and losses. Do not silently delay print or change the error contract. Explain the optional idioms through focused lookup. Compare independent sources separately from the identical-source startup investigation. Matched clean builds did not confirm a persistent regression over 5%. A disposable installation with checked-hash Python bytecode improved check and build time without changing any executable. Keep generated caches out of the verified package.

The next investigation should reduce mandatory context while preserving enough information to handle a broken unfamiliar program. Measure syntax alternatives against exact source, execution and agent outcomes before any promotion. No marketing claims beyond these tasks.
