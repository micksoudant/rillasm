# ADR-0073 — Publish and preserve the first playable voyage

Date 2026-12-17

Status Accepted

## Context

The [skill-only trial](0071-independent-game.md) produced two playable editions. The owner extended the game brief with helm control, a walkable ship, crew conversations and dynamic combat. Preserve the audited turn-based build as a control for #46, #47, #48, #49 and #51.

## Decision

Integrate the [first voyage](../../demos/last-berth/README.md), ship native and self-contained WebAssembly builds, retain separate-object linkage, and default to [inline definitions](0072-inline.md). Keep generated artifacts outside Git. Store reproducible replay, timing, parity and gameplay tests, the [design](../demos/PIRATE_CREW.md), roadmap and evidence. Keep the subsequent hands-on experiment distinct.

Review input against the displayed screen. Invalidate previous hit regions on any transition, defer native ticking until after events, and verify browser press and release were on the same action and screen. Bound formatted text, sequence portrait random draws, clarify deferred missions, mark duplicate skills, preview the return cost and warn about lethal moves. Recommend AVX2 directly when a forced library backend is unavailable. Leave default target selection unchanged.

## Alternatives

An earlier prototype had only two batch kernels. Reusing its code would invalidate the independent trial. Publishing the unreviewed host would permit releasing a skip click on the next screen to spend a rescue watch. Switching directly to dynamic combat would discard a repeatable comparison.

## Evidence

The [evaluation](../../bench/agent-game/README.md) reports commands, source costs, timing ranges and rejected attempts. Two independent reviews covered inputs, presentation and code. A playtester completed both spell paths on seed 7. Stormcall with the rescued sailor left 7 hull. Sheltering Tide with the apprentice left 1. Automated tests exercised 10,000 seeds per spell, 50,000 randomized voyages, 324 crew and rescue combinations, candidate declines, repeated preview cancellation, SDL input at both sizes, Chromium offline, and 128,105 cross-target decisions. Separate sanitizer checks exercised the state tests and a reduced-size victory. Leak checking was disabled. The game uses no network, Python or model at runtime.

## Consequences

The game demonstrates the language at the arithmetic boundary. Most of the implementation is host code. Both editions still need human playtesting. Preserve seed and action fixtures alongside the compiler experiment. Review hands-on controls and simulation timing separately. Do not extrapolate replay results to frame rates or language superiority.
