# ADR-0013 — Verify the portable application and C contracts on ARM

Date 2026-12-17

Status Accepted

## Context

The [0.3 integration criteria](0008-delivery.md) require a second architecture with execution and a second OS in the matrix. Host CPU detection alone cannot determine target flags, object format or execution capability.

## Decision

Use an explicit Linux aarch64 target. Select baseline ARMv8-A, exclude x86 headers, directives, features and direct lowering, use matching GCC for compilation and linkage, and link statically when crossing from x86. Require a separate QEMU user runner for cross execution. Default to the host baseline on Linux x86-64 and AArch64. Keep portable as a host backend. Add a macOS arm64 link-only feasibility row through portable C and Zig. Update the skill, reference and [support matrix](../PLATFORMS.md). Publish 0.3.0 as an integration milestone on private main.

## Alternatives

An assembly listing cannot prove the calling convention or behavior. Claiming support for macOS from a Mach-O file alone would leave the runtime unverified. Emulation is appropriate for correctness checks. Native hardware is required for architecture performance claims.

## Evidence

All 57 tests passed with the ARM toolchain available. The [harness](../../tools/conformance.py) and [run log](../../bench/conformance.json) cover byte comparisons for 18 cases per execution route, including the project examples and all 10 non-graphical demos. The C caller checked 258 lengths and a byte-order probe. Three Linux routes passed. The second OS cross-linked all programs and the caller. The skill validator passed. The [0.3 compiler record](0012-compiler-contract.md) captures #4, including migrations 8aa38af and 5814824. Addressed its remaining weather finding by rejecting line breaks in newly inserted keys. A regression covers the missing separator. The measured version remains pinned for replay.

## Consequences

Close #4 and #5 on verified integration, preserving limitations in the record and issue links. ARM timing, an ARM host, cross SDL and execution on a second OS remain unverified. This milestone does not promise universal compatibility. Promote the [0.4 agent loop](0010-road-to-1-0.md) next, with separate work on the project interface and reproducible incremental builds. Keep the existing dense adapters experimental.
