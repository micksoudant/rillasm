# ADR-0002 — Give agents a familiar, typed source language

Date 2026-12-17

Status Accepted

## Context

An untrained model must express a computation compactly and reliably without spelling out register allocation or tail handling.

## Decision

Use Python syntax trees as input, never execute Python source. Keep a statically checked subset, fixed-width arithmetic, explicit buffer access roles and JSON diagnostics. Use untyped shorthand only for well-defined u32 sum/store kernels. In application code add local inference, uppercase constants, compound assignments, conditional expressions, block control flow, signed widths, text and mutable byte spans. Use a self-contained [skill](../../skills/rillasm/SKILL.md) with the compiler and reference.

## Alternatives

Raw assembly exposes register constraints but greatly increases token and repair costs. A wholly unfamiliar grammar would need more context. Requiring all types remains available where inference cannot determine intent.

## Evidence

The [0.1 measurements](../../MEASUREMENTS.md) compare explicit and shorthand forms using two tokenizers. Four kernels used 74 source tokens versus 137 explicit tokens. Both yielded the same direct assembly. A fresh agent wrote a kernel and independently checked lengths 0 through 4096. The packaged trial is in [tests/agent](../../tests/agent/).

## Consequences

Source savings can be smaller than skill loading costs. Inference and diagnostics need regression coverage. A skill is the first integration. MCP and training data distribution remain open choices. No model provider integration is assumed.

### 2026-12-17 — #3 source forms and agent package

Added compact and expand commands with rechecking of function signatures and lowered bodies. The editor-facing source keeps comments. Use the compact form for context only. Avoid automatic name mangling, which harms diagnostic readability. Explicit and compact forms yielded byte-identical assembly for each demo. The [two-tokenizer report](../APPS.md) shows a 23.5% reduction from explicit form and 10.3% from original source on o200k_base. The 0.2 skill adds the application reference, optional SDL backend and the full compiler. Future changes to forms must keep the round-trip test.

### 2026-12-17 — Priority changed

[ADR-0011](0011-agent-first.md) supersedes the editor-readability and context-only restrictions above. Familiarity and name length are empirical questions about the agent. The typing, semantics and round-trip requirements remain in effect.
