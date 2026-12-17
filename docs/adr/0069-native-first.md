# ADR-0069 — Prepare the language before finishing either game edition

Date 2026-12-17

Status Accepted

## Context

The owner selected native Linux first, a shareable browser edition second, and a serious anime-inspired fantasy art direction. The immediate priority is language work. This updates the delivery order in [ADR-0068](0068-playable-voyage.md) for #47, #49 and #51.

## Decision

Preserve the [full design](../demos/PIRATE_CREW.md) and use headless voyage inputs to prepare the next compiler prerelease. Hold graphical implementation until the language milestone. Prioritize direct native linkage, and retain a WebAssembly build for sharing. Both editions must agree on gameplay and keep a local model optional in the future.

## Alternatives

A browser-only demo cannot establish the performance of native assembly. Two unrelated implementations would make replay differences harder to diagnose. Continuing to polish the art before measuring the compiler would reverse the requested order.

## Evidence

The first alpha is published. Its mixed-kernel results establish the starting point. The game uses small maps for three route lengths and two combatants, unlike the long buffers in earlier studies. No frame rate or game speedup follows from those studies.

## Consequences

Keep both the original art direction and the acceptance rules in the living plan. Future compiler records must identify the tested inputs, targets, costs and any regressions. Preserve prototype art until work on the interface resumes.
