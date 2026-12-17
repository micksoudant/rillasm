# ADR-0076 — Compile stateful applications alongside kernels

Date 2026-12-18

Status Accepted

## Context

The [independent voyage](0071-independent-game.md) needed C for nearly all application behavior. The [live workload](0074-live-helm.md) adds continuous simulation and procedural art. Evaluate the builder feedback under #46, #47, #48, #49 and #51. Keep the existing game available.

## Decision

Release alpha 3 with an opt-in [application compiler](../APPLICATIONS.md), ordered .ra units and optional .rk kernels. Use explicit types, grouped declarations, mutable records, functions, callbacks, range iteration and host declarations. Preserve the standalone kernel commands and short guide. Teach applications in a [separate skill page](../../skills/rillasm/APP.md). Lower to checked C11, allow assembly inspection and support native or freestanding WebAssembly objects. Protect every input and replace output files only after successful compilation.

Port the live simulation, UI, browser API and procedural artwork. Keep platform services, drawing primitives, event capture, synchronization, formatting and verification outside the language. Keep the existing inline game as default. The port is a comparison build.

## Alternatives

Keeping kernels alone leaves the game in C. A new graphics runtime, inheritance, a second kernel grammar and a game-specific instruction set lack measured justification. A direct assembly backend for all application constructs would duplicate ABI work before establishing the workload. Requiring braces for ranges costs tokens but eliminates an ambiguous postfix parse. Preserve external function bindings even when a compiler recognizes a name.

## Evidence

Run `python3 -B -m unittest discover -s tests -v` and the [paired experiment](../../bench/application/README.md). [Ledger](../LEDGER.md) records two small independent attempts, 88 passing tests, native and browser parity, source counts and both benchmark rounds. Review caught shadowed loop bounds, missing returns, excess initializers, unsafe output paths, cast ambiguity and optimization of external calls. Regressions cover those cases. The final game sources saved 3.20% against compact C on both tokenizers. Builds and replays lost time.

## Consequences

The application ABI depends on C toolchains. No pointer safety or general cross-platform floating point identity is promised. Revisit build and replay costs with matched controls. Preserve the original language and game baselines. Use a fresh game author to test transfer before making larger claims.
