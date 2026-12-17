# ADR-0071 — Evaluate a skill-only game builder on the released compiler

Date 2026-12-17

Status Accepted

## Context

The owner wants a separate session to finish the game with the published teaching material, report friction and submit its work to independent review. This is a practical integration exercise for #46, #48 and #51.

## Decision

Give the builder a fresh context, its own completion goal, the [brief](../../bench/agent-game/brief.md), a black-box compiler and the skill directory from [alpha 2](https://github.com/micksoudant/rillasm/tree/85cadf1). Exclude prior implementations, session history, art and compiler internals. Allow ordinary platform tools. Freeze the kit while observing issue reports. Require an offline Linux build first, then an offline browser build. Review the submitted work separately from any subsequent fixes.

## Alternatives

Giving the builder the prototype could speed up delivery but would hide teaching gaps. Accepting self-reported results alone would miss runtime errors. A language-only restriction on rendering would require host features outside this release.

## Evidence

The first logged check accepted three rules. Apply the brief's gameplay, target parity, input, art and arithmetic checks to the completed submission. Have separate agents challenge the result and record evidence. Count the supplied skill and actual source separately, record failed attempts and name the host code. Never present these counts as complete transcript costs. Report omitted checks and any intervention.

## Consequences

One run can identify a missing instruction or a useful workload. It cannot establish a general completion rate, a preference over other languages or whether humans enjoy the game. Keep raw session data and machine paths private. Preserve the earlier headless workload separately.
