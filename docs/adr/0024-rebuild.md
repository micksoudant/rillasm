# ADR-0024 — Rebuild Skylark from the packaged skill

Date 2026-12-17

Status Accepted

## Context

The [small-task trial](0019-ten-tasks.md) had no failed drafts. It left uncertainty about the cost of building and repairing a complete application with an unfamiliar toolchain. [Issue 29](https://github.com/micksoudant/rillasm/issues/29) requests fresh authors of our original interactive game with only the packaged language, skill and game specification. Keep the existing source and prior session out of their context.

## Decision

Prepare a clean package from Git, including the launcher and skill. Before freezing it, document widths for graphics, table lookups and buffers and clarify comparison, assignment and conversion rules in the application reference. These are existing semantics. Keep the one-page skill entry unchanged and charge references when loaded. Freeze the complete specification, protocol, oracle and scoring separately before authoring. Use the same materials for two fresh contexts. Require the actual graphical game with its callable renderer and input loop.

## Alternatives

A screenshot alone cannot establish gameplay, pause handling or correct scoring. Giving an existing implementation would test editing. Hiding available language documentation would test guessing. Run a reconstruction with on-demand references and preserve failures.

## Evidence

Independent review identified omitted operand widths in the skill. Checked against the primitive declarations and the scalar and loop checker. The skill validator passed and the documented game compiled and ran through the SDL dummy driver. The independent Python raster control and deterministic input driver will be checked against the existing game before collection.

## Consequences

The experiment measures transfer on one application and model family. Full model token usage is unavailable. Use counted material only and label it a proxy. New evidence cannot change the earlier pilot retroactively. A release decision still requires the separate compatibility and stability gates.

### 2026-12-17 — Freeze before authoring

Use the [clean eb2777f package](../../bench/rebuild/freeze.json), [protocol and scoring](../../bench/rebuild/README.md). Two independent contexts receive identical instructions, the public specification and on-demand skill references. Each has up to eight submissions. Keep every replacement and materialized source. End feedback on public success. Measure first and final correctness, the visible token proxy and timings for verified builds. Do not expose hidden results to authors. Retain all failures.

The [reference and negative controls](../../bench/rebuild/controls.json) passed before inviting authors. An independent renderer reproduced the pinned snapshot, 360 video frames, 1,200 benchmark frames and 672 interactive frames. Four further 84-frame scripts exercise both edges of the scoring interval. The screen substitute matched those five scripts on x86-64 and emulated ARM. The scorer caught ignored pause, both one-pixel scoring errors, a modified background pixel and an unknown variable. A dry run of the wrapper preserved an initial compile error and its successful edit. These controls are separate from authoring results.
