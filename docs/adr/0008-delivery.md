# ADR-0008 — Deliver through measured application milestones

Date 2026-12-17

Status Accepted

## Context

The project needs a shared plan before development continues. Supporting every architecture and application is a long-term objective. Each release needs a checkable finish line.

## Decision

Use GitHub issues for execution, milestones for delivery and this record for the plan. The project maintainer owns prioritization and acceptance. Keep one integration milestone active. Pick the highest-priority unblocked item, record its ADR, implement, verify, integrate and close with evidence. P0 blocks release, P1 is the next capability, P2 is exploratory. A closed issue requires a passing check and a commit on origin/main.

| Milestone | Priority | Exit criteria |
|---|---|---|
| 0.2 — application proof | P0 | GNU comparisons for valid and malformed input, portable and dispatched execution, repeatable timing with two output sinks, game smoke test and frame latency, syntax token comparison, updated skill and clean integration |
| 0.3 — language and compatibility | P1 | Versioned semantics and diagnostics, records, modules, lifetime tests and a second OS/architecture test matrix with an executed AArch64 artifact |
| Application portfolio | P2 | Scope each original independently, capture baselines, implement one at a time and publish correctness, runtime and agent cost for each |

## Alternatives

A single optimization percentage ignores correctness and hardware differences. Building nine demos at once would obscure which compiler change caused a regression. The original CLI and one graphical program exercise different constraints first.

## Evidence

Three research passes checked executable references and proposed [nine future application goals](../FUTURE.md). Start with word boundaries, cache-aware image transpose and bit-parallel simulation. The Java challenge remains a future study. The small probes are feasibility checks only.

## Consequences

Track regressions and unsolved portability work openly. No universal speed or architecture claim follows from completing 0.2. Change the roadmap through an ADR. Keep final acceptance tied to the repository commit and reproducible commands.

### 2026-12-17 — Initial project setup

Created three [GitHub milestones](https://github.com/micksoudant/rillasm/milestones) and [14 issues](https://github.com/micksoudant/rillasm/issues). Issues #1–#3 gate 0.2. Issues #4–#5 cover the next language and portability work. Issues #6–#14 correspond to the future portfolio in the order above. No outside collaborators were invited. The initial import passed 15 tests, a Base64 round trip and an SDL dummy-driver smoke run. The local Git config keeps HTTPS authentication scoped to this checkout and overrides a global SSH rewrite for this repository only.

### 2026-12-17 — 0.2 integration

All 23 tests passed, including source-form round trips for both applications and the kernel corpus. Validated the skill manifest, refreshed the local 0.2 installation and compared it with the repository. The installed skill compacted and built the Base64 app, then decoded the wrapped fixture to the original bytes. Mark #3 and the 0.2 milestone complete when this change reaches main. Retain the next two milestones as open work. Archive the committed source for local distribution without Git credentials, project history or machine-specific executables.

### 2026-12-17 — Queue update

[ADR-0009](0009-campaign.md) promotes the benchmark portfolio ahead of the language and architecture roadmap for the current campaign. The second architecture remains a separate milestone.
