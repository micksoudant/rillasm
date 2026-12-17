# ADR-0006 — Test real-time graphics with Skylark

Date 2026-12-17

Status Accepted

## Context

Streaming tests miss frame latency, rendering, input and changing application state.

## Decision

Build an original flight game with familiar arcade mechanics. Render a 480×270 BGRA framebuffer in [RillASM](../../apps/skylark.rill). SDL3 supplies the window, keyboard, mouse, timing and presentation. Use fixed-step play, a deterministic visual replay and separate headless timing mode. Render only visible ridge intervals and cache the sky.

## Alternatives

A static screenshot would not test input. A game engine would hide most work outside the language. The initial renderer painted full columns through hidden layers. A title screen ring could obscure instructions, so its vertical range is constrained.

## Evidence

An initial A/B run on one logical CPU reduced median software rendering from 245,411 ns to 63,750 ns per frame. Both 360-frame BGRA streams hashed to `afde50d4ff04b858fdb97b03d64177b74f11a364e545a4a1487811f5353dfc3d`. SDL dummy mode completed. The [preview](../skylark.png) is a real program frame. Timing excludes window presentation, input devices and display synchronization.

## Consequences

The replay tests the renderer. It does not replace human playtesting. Keep SDL optional for non-graphical programs. Preserve a deterministic smoke test and frame timing distribution.

### 2026-12-17 — #2 release acceptance

The integrated SDL dummy test passed. The [1,200-frame run](../../bench/apps.json) measured 0.076 ms median and 0.207 ms p99 software rendering. A repeated 360-frame replay matched the earlier digest exactly. The check covers rendered bytes, the headless driver and scripted input. Interactive display latency and playability on physical hardware still need human evaluation.

### 2026-12-17 — Local preview

Converted the 360-frame replay to a six-second 960×540 H.264 preview with nearest-neighbor scaling. This is a local release artifact. It shows a scripted path and is not evidence of live input latency.

### 2026-12-17 — #22 measured renderer and input coverage

[ADR-0017](0017-raster.md) records the renderer revision and the new checked rectangular fill. Keep the original frame and replay digests as acceptance checks. Use [the additional state oracle](../../bench/sky/states.py) for interactive logic absent from the video. Physical playtesting remains open.
