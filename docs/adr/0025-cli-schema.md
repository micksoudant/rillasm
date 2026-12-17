# ADR-0025 — Consistent CLI diagnostics and machine-readable contracts

Date 2026-12-17

Status Accepted

## Context

An independent review for [issue 31](https://github.com/micksoudant/rillasm/issues/31) found a violation of the [diagnostic contract](0012-compiler-contract.md) at 1675ee8. A misplaced --name or --cache returned E_USAGE with exit 1 and the source path. An unknown target returned exit 2 with file <cli>. A misplaced --args was silently accepted. An automated repair loop could blame the source for an invocation error. Standard input also followed the process text encoding, and the JSON loader silently kept the last occurrence of a duplicate test assertion.

## Decision

Validate explicit options from both parsers before supplying defaults, accessing project files or invoking tools. Return E_USAGE, exit 2 and <cli> for incompatible flags, empty paths or invalid tuning arguments. Preserve the argument boundary for run. Use strict UTF-8 for stdin source and normalize line endings as with file input. Reject duplicate JSON keys and strings containing unpaired surrogates in project data.

Publish [schema 1](../schema/1/README.md) with the flag matrix, successful check, symbols, test and build responses, error objects, original tuning reports and project manifests. Keep JSON validation outside the startup path. Clarify the target C ABI and host baseline in the skill. Refresh the installed skill after comparing it with the previous package. These changes support the existing interface under [ADR-0015](0015-syntax-gate.md). The grammar and generated code stay unchanged.

## Alternatives

Changing the contract to allow both statuses would leave consumers guessing which component failed. Always invoking argparse would reintroduce the startup cost measured under ADR-0020. A schema alone cannot reject duplicate fields lost during JSON decoding, verify sibling files or prove that a foreign caller matches an ABI.

## Evidence

All 111 tests passed including [22 invalid combinations, stream encoding and argument forwarding](../../tests/test_cli.py). The [Ajv check](../../tools/check_schemas.cjs) passed on live outputs including a cache miss and hit, both tuner formats and deliberately damaged objects. Node 26.15.0's synchronous input pipe timed out even with cat on this host. A regular file attached as stdin allowed the validator to run. The [matrix](../../bench/lanes/conformance.json) reproduced with 18 cases per executed target and C callers on x86-64, portable and emulated AArch64. macOS ARM64 linked only.

The independent recorder verified 66 exact assembly comparisons and 150 latency samples. Reproduce the [measurements](../../bench/contract/check.json) using the [startup commands](../../bench/startup/README.md) for check.py and compat.py with 1675ee8 as before and c52d113 as old. The [ledger](../LEDGER.md) preserves the slight check cost increase. The stream build difference reversed on repeat. The evidence checker verifies fixture hashes, counts, medians and dispersion. Skill validation passed.

## Consequences

Remove previously ignored options in existing scripts. Put every application argument after --args. Runtime and billing claims require separate evidence. Two reviewers independently found an order-dependent rejection of f32 expressions. Resolve [issue 32](https://github.com/micksoudant/rillasm/issues/32) before freezing ordinary expression semantics.
