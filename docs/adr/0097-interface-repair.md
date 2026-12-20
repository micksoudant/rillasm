# ADR-0097 — Show the expected kernel declaration when a fixed interface changes

Date 2026-12-21

Status Accepted

## Context

The [2.2 roadmap](../ROADMAP.md) prioritizes correctness and diagnostic recovery. The [2.x contract](../STABILITY.md) preserves rejection on incompatible signatures. A valid expression edit can accidentally narrow all intermediate calculations or reorder the caller interface. The old diagnostic identifies the function but leaves the reader to retrieve the expected width and parameter roles.

## Decision

On a mismatched existing kernel checked against a baseline, report the baseline prefix through its assignment operator. Preserve the existing E_ABI code, location, structured failure and output behavior. Reuse sig to preserve parameter roles, order, implicit stream markers and widening. For a prefix longer than 160 characters, point to sig. Distinguish unexpected declarations and retain the missing-declaration diagnostic. Do not copy expressions into hints or change which programs pass.

## Alternatives

An automatic fix could change the intended arithmetic and cannot reconcile renamed parameters safely. Emitting full C signatures costs tokens and requires translating back to kernel syntax. A separate sig lookup remains available. Keep the optional skill unchanged.

## Evidence

The [frozen author study and raw measurements](../../bench/width22/README.md) show one fewer lookup on each of four candidate repairs at equal correctness. [Regressions](../../tests/test_interface_hint.py) cover widths, roles, equivalent spellings, line endings, large prefixes, bad contracts, batch recovery and preserved output. See the [ledger](../LEDGER.md). The first implementation incurred extra latency on a large rejected input. Independent review also identified baseline text retention through code emission. Address these before release.

## Consequences

The change helps only callers that supply a reference. It cannot catch arithmetic mistakes with the same signature. The hint is a prefix and may require corresponding operand renaming. Only diagnostic text changes. This study covers one narrow 2.2 gate. It establishes no general speed, code size or correctness advantage. Keep the release pending.
