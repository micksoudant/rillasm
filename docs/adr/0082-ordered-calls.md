# ADR-0082 — Sequence direct calls and require agent trials for language improvements

Date 2026-12-18

Status Accepted

## Context

Alpha 7 inherited target-dependent call argument order through C11. A counter passed twice to a two-digit encoder produced 21 on Linux and 12 on WebAssembly. A separate byte experiment demonstrated that application promotions can surprise an author used to kernel wrapping. The owner requires multiple fresh authors to test each change and provide feedback. This decision covers the [standalone milestone](https://github.com/micksoudant/rillasm/milestone/10) issues #46 through #51.

## Decision

Release alpha 8 with left-to-right argument evaluation for direct fixed-arity calls in function bodies. Keep the existing syntax and application integer promotions. Teach explicit narrowing and show how comparisons contribute to counters. Keep aliases, callbacks and variadic boundaries explicit in [Applications](../APPLICATIONS.md).

Track possible effects in the expression parser. Defer affected named calls until parameter types are known, including forward references and kernel helpers. The source grammar rejects embedded NUL, so internal call markers cannot collide with source tokens. Typed automatic variables capture preceding arguments using C11 comma expressions. Keep the last argument in the call. Evaluate inside the original control-flow branch and loop. Private file-scope aliases avoid local shadowing of types. Keep simple calls on the previous path. Invalidate application receipts through the release version.

Require the [trial protocol](../AGENT-TRIALS.md) in AGENTS.md. Record baseline and candidate tasks, feedback, outputs, limitations and decisions. Preserve the experiment, reference documentation and roadmap in the same commit.

## Alternatives

The guide-only treatment clarified the manual temporary-variable idiom. It also kept extra source in callers. Changing all promotion rules risks breaking deliberate wide calculations. Sequencing arbitrary expressions or indirect calls needs further work on effect and type information. A native compiler replacement is unnecessary for this change.

## Evidence

The [trial archive](../../bench/alpha8/README.md) records 24 independent authors, including versions with guide changes alone. The first prototype missed grouped callees and kernel helpers, and a later record name could conflict with an earlier parameter. Independent review reproduced these defects. Regression tests cover the corrections, shadowing, pointers, conversions, assignments, loops, lazy evaluation and native and WebAssembly behavior at both optimization levels. The final compiler passed 159 tests. All 24 final author submissions replayed successfully. Native and WebAssembly objects matched byte for byte in all six baseline versus release comparisons.

The [ledger](../LEDGER.md) records both tokenizers and the impact of the single retry. The private game passed 111 scenarios with matching state and geometry checks despite changed artifacts. Build and geometry timings showed no reliable speedup.

## Consequences

Programs relying on a particular toolchain's old unspecified order can change behavior. Indirect and variadic calls still require explicit sequencing. The new guide is shorter on both tokenizers but omits some flags. Follow-up trials must check discovery and larger tasks. The agent trials are directional evidence and do not establish a general pass rate. Hold the compiler rewrite and further changes to expression semantics for independent experiments.
