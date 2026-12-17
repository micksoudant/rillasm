# ADR-0063 — Stage builds with fewer imports and prepare checked bytecode on request

Date 2026-12-17

Status Accepted

## Context

Issue #47 includes fresh build latency. A batch amortizes process startup but does little for isolated edits. Correctness requires a failed build to preserve any existing output. The user also needs a checkout that can run without installation.

## Decision

Use an exclusively created private directory beside the build output. Preserve symlink parent semantics, invoke the existing assembler and linker, then atomically replace the requested path. Defer heavier imports to temporary runs or cleanup. Launch through isolated Python and import the entry point. Add `./rill prepare` to create checked-hash bytecode on demand. Leave ordinary invocations free of cache writes.

## Alternatives

Automatic preparation writes inside the checkout and loses on one-off calls. Timestamp caches can miss same-length changes. A persistent service or binary cache would need invalidation and process management. Keep batching as the option for many jobs in one invocation.

## Evidence

The [six-way comparison](../../bench/startup2/README.md) isolates the staging changes, launcher and preparation. The final repeat reduced fresh ROT13 builds from 35.43 to 28.90 ms or 23.22 ms after preparation. Preparation cost 41.54 ms. Unprepared checks rose from 18.92 to 19.36 ms. Both trials reproduced all nine executable hashes. The [tests](../../tests/test_startup2.py) include isolated imports, no unexpected cache writes, unchanged timestamps, symlinks, failed linking and cleanup. The historical [high-bit verifier](../../bench/widen/verify.py) now checks the recorded compiler at ecdd144 so new compiler files cannot change the meaning of that trial.

## Consequences

Use trusted tools, paths and a trusted writable compiler tree for preparation. Re-run it after compiler edits to cache updated code. Checked bytecode affects startup only. Native execution still needs separate measurement. The timing report and [ledger](../LEDGER.md) retain the slower cases and one-host scope.
