# ADR-0036 — Compact CLI replies and on-demand lookup

Date 2026-12-17

Status Accepted

## Context

The [1.0.1 profile](../../bench/efficiency/baseline.json) found 628 response tokens per repair and only 72 submitted tokens on average. [Issue 42](https://github.com/micksoudant/rillasm/issues/42) targets repeated context under [ADR-0035](0035-agent-efficiency.md).

## Decision

Add optional -q on check, symbols, build and test. Preserve the existing text defaults, JSON schemas, CLI misuse behavior and application arguments. Retain the diagnostic code, file, start and exclusive end. Relative paths reduce local installation noise. Attach the resolved user function to an arity exception outside its schema 1 dictionary. The compact path shows declaration order, types and module identities, including the defining module for a record span. Project symbol lookup can still run before checking broken bodies.

Use rill ref for short topical examples or built-in signatures without opening project files. Derive calls from the packaged registry. Keep the existing detailed language, ABI and effects references. Include the helper in the release allowlist and document usage in the [CLI guide](../schema/1/README.md). Stage the [shorter skill](../../bench/efficiency/entry.md) separately until [issue 44](https://github.com/micksoudant/rillasm/issues/44) measures how real authors use it.

## Alternatives

Minifying JSON preserves machine fields but charges for keys agents may never need. Replacing the default would risk breaking 1.x clients. Dropping the lookup from the paired replay would change the frozen task, even though the compact arity diagnostic could avoid one call. Keep both commands for now. Keep project and library queries separate to avoid returning an intrinsic for a local declaration with the same name.

## Evidence

The [reproduction guide](../../bench/efficiency/README.md), [fixed replay](../../bench/efficiency/compact.json) and [ledger](../LEDGER.md) cover both tokenizers. Per-correct visible tokens fell 34.0% on o200k_base and 32.9% on cl100k_base for the same three edits. The unmodified skill with default JSON reproduced the original transcript exactly. Each condition passed 384 checks. The new and old compilers matched on all 66 target assembly comparisons. The full 130-test suite, tuning schemas, skill validation and offline evidence checks passed. The new [regressions](../../tests/test_concise.py) cover typed signatures, Unicode, multi-line spans, project failure, successful checks, binaries, registered calls, positional order and misuse. The fast parser is compared with argparse.

Independent review caught an ambiguous default type description and the missing meaning of item in the emit signature. Clarified both, accepted spaces around reference terms and made the profiler reject unexpected repeated commands instead of overwriting them. The offline evidence checks pin source counts, skill hashes, check counts and totals.

## Consequences

The replay cannot price future lookups, failed drafts or confusion induced by less context. Do not equate its reduction with a gain against Rust or Go. Publish fresh development and editing outcomes separately. Preserve machine-readable interfaces for clients that need exact fields.
