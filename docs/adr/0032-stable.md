# ADR-0032 — RillASM 1.0.0 private release

Date 2026-12-17

Status Proposed

## Context

The [independent audit](0031-replay.md) closed the last 0.9 issue. Closed milestone 6 and opened milestone 7 with [issue 38](https://github.com/micksoudant/rillasm/issues/38). [ADR-0010](0010-road-to-1-0.md), [ADR-0011](0011-agent-first.md) and [ADR-0015](0015-syntax-gate.md) govern acceptance.

## Decision

Promote the audited ordinary-source contract to 1.x. Change CLI and reference version labels, update the migration and platform guides and include release notes in the reviewed allowlist. Preserve schema 1, all behavior, the skill entry point and the historical evidence. Clarify documented SDL input and window limits against display.h. Keep dense adapters experimental. Pin the source revision before recording its digest. Require matching independent builds, installation, full regression, historical and author replay, independent probes and measured peer comparisons before tagging the source revision. Keep both tag and release assets in the existing private user repository. Verify downloads and main separately.

## Alternatives

Changing syntax or instruction selection now would invalidate the candidate audit. The measured agent trials do not justify promoting either dense alphabet. A moving main archive would lose the link between the release manifest and a single reviewed tree. Universal performance and zero defects cannot be inferred from finite experiments.

## Evidence

Independent queue and implementation reviewers checked the acceptance boundary, earlier archive reconstruction, version-only compiler diff and package membership. Language review identified the display reference correction. Schema checks including tuning, evidence audit and skill validation passed. The [matrix](../../bench/stable/conformance.json) matches 0.9 apart from the version. Each Linux route passed all 18 fixtures and a C caller. AArch64 used QEMU. macOS linked only. All 124 tests passed without skips. The 66 assembly checks in bench/startup/compat.py against 851f83a reproduced the hashes from bench/surface/compat.json. Final archive and replay receipts are pending.

## Consequences

The [compatibility policy](../COMPATIBILITY.md) binds later 1.x work. Stop promotion on a known wrong result, lifetime violation, or unexplained target failure. Preserve failed trials. Track token, build and run ratios separately, with the original scope of the trials and no universal claim. Leave freestanding Linux experiments outside 1.x guarantees.
