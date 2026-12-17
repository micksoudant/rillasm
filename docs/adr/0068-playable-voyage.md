# ADR-0068 — Expand the first voyage to include combat and compiler feedback

Date 2026-12-17

Status Accepted

## Context

The owner added fun ship combat, learnable sea magic and optimization based on the running game. Preserve the complete requirements beyond this session. This updates the earlier exclusion of naval combat in [ADR-0066](0066-pirate-crew.md). The [alpha](0067-alpha-mixed.md) was published first.

## Decision

Use the [living game plan](../demos/PIRATE_CREW.md) as the scope and acceptance reference. Add an outward encounter, a choice of magic and a return fight. Keep the seeded, offline crew system. Ship a local browser game with RillASM kernels compiled via emitted C to WebAssembly. Verify their behavior against native code. Profile actual gameplay inputs and use them to evaluate the compiler for #47, #49 and #51.

## Alternatives

An AI-first generator would postpone the playable loop. A renderer-only demo would exercise little of the language. A native-only host would add setup friction for players. Keep the shipyard and specialized local model on the later roadmap.

## Evidence

Release v2.0.0-alpha.1 and main were verified at 863b330 before game development. At planning time gameplay and compiler results are pending. Record measured outcomes separately.

## Consequences

The application must remain playable without network or inference. Preserve the distinction between deterministic test results and subjective feedback. Own the host code and the compiler integration separately and report both.
