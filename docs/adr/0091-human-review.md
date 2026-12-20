# ADR-0091 — Make compiler source human-first and investigate deterministic program views

Date 2026-12-20

Status Accepted

## Context

The owner wants humans to read, check and control the future Rust compiler. The earlier agent-first rule could be applied to compiler implementation code. [ADR-0088](0088-release-gates.md) proposes a staged Rust migration. Reviewers also need a way to inspect compact programs without learning every operator or trusting a generated narrative.

## Decision

Scope agent-first compactness to RillASM programs. Give human readability and auditability first priority in all Rust compiler design decisions, with correctness required. Update the [project rules](../../AGENTS.md) and [roadmap](../ROADMAP.md). Require a human walkthrough before replacing each reference stage. The [review specification](../review/README.md) defines concrete code, optimization and safety criteria.

Investigate an optional deterministic graph from checked compiler operations, with source-linked overview, decision, typed and native views. Include readable pseudocode, change comparisons and explicit uncertainty. Keep one editable program. This decision accepts the requirements and experiment. A general renderer remains proposed.

## Alternatives

Optimizing compiler source for token count would hinder maintenance. A second human syntax adds migration and synchronization costs. An LLM summary can infer intent incorrectly. A raw assembly dump hides source structure, while a flowchart alone hides widths and side effects. Keep these questions separate and let reviewers choose depth.

## Evidence

The [worked example](../review/rot13.py) generates an offline report for the exact ROT13 demo. A hand-authored decision tree matched an independent alphabet table on all 256 byte inputs. The native executable agreed on empty input, all bytes and a 65,539-byte stream. Two generations matched byte for byte. Browser checks exercised all four views including skipped comparisons, wrapping and unchanged punctuation. [Regression test](../../tests/test_review_example.py) runs the generator twice and checks the listing and substitutions. All 176 tests passed without skips on Linux x86-64. No compiler, CLI, syntax or runtime changes.

## Consequences

The example establishes feasibility for a single expression. It gives no evidence yet for human comprehension, general extraction or precise machine-code provenance. Test those separately against the specification. Preserve the [2.x contract](../STABILITY.md) and [agent trial requirements](../AGENT-TRIALS.md) for any later compiler integration.
