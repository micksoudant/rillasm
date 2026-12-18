# ADR-0085 — Shorten native author instructions and defer unused compiler imports

Date 2026-12-18

Status Accepted

## Context

The [native-first plan](0083-callback-order.md) prioritizes new programs. The [stream trial](0084-byte-distance.md) suggested testing instruction scope separately from arithmetic semantics. Authors repeatedly asked when narrow operands widen. Checks and context queries also paid startup costs for functionality they never used. This continues [milestone 10](https://github.com/micksoudant/rillasm/milestone/10) and issues #46–51.

## Decision

Publish the reviewed [native card](../../skills/rillasm/NATIVE.md) for small Linux object units. Use the existing application guide for broader tasks. Retain the current promotion rules and add executable boundary examples. Tell authors how to handle signed differences, products, mixed-sign comparisons and shifts in the application reference.

Defer imports in `app_cli.py` and `app_context.py` until the command needs subprocesses, output staging, JSON or text output files. Keep CLI flags, diagnostics and generated code unchanged. Update the version, cache and standalone tests, README, roadmap, ledger and experiment materials for 2.0.0-alpha.11.

## Alternatives

Mandating wrapping or automatically using the return width would affect intentional carry and signed differences. The failure controls demonstrate the arithmetic hazard, yet all 44 authors got these particular tasks right without a new rule. Blanket warnings would add cost without an observed repair. The shortest guide omitted an array bound and implied C precedence. Add the upper bound check, the actual precedence and an expression-bodied private function despite 107 extra measured tokens in ten sessions.

A native rewrite has uncertain benefit. Translating one small unit in an already running interpreter took 0.31 ms at median. The fresh baseline command took 113.35 ms to check it, including process startup and GCC. Existing batching, preparation and smaller import sets address some of that cost. A persistent service would need its own evidence on invalidation, isolation and real editing sessions.

## Evidence

Run the [reproduction commands](../../bench/alpha11/README.md#reproduce) and `python3 -B -m unittest discover -s tests -v`. All 163 tests passed. The [ledger](../LEDGER.md) records two tokenizers, runtime and build spreads, hardware, flags and omissions. Against the general application card, E reduced measured o200k tokens from 6,077 to 4,442 with ten first-pass successes per condition. Six of ten paired objects matched. The remaining pairs include slower programs. No runtime improvement is attributed to the card.

Eight further authors tested the CLI on incomplete units with a fixed guide. All passed and cross-version object checks matched. Ten alternating pairs per command and preparation mode showed a median 35.1% lower elapsed time for fresh text context without bytecode. The prepared object median rose 0.3%. Independent reviews checked the import paths, challenged unsafe examples and distinguished the supplied command from actual query discovery.

## Consequences

The native card omits several features including imports, callbacks, query syntax, build variants and detailed conversions. Guide selection overhead can consume the saving. Use these examples as regression fixtures. The remaining decisions require new evidence on complete project edits, repeated builds or a different machine. Keep migration and application-specific work separate.
