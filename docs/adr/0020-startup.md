# ADR-0020 — Reduce compiler startup time without changing generated code

Date 2026-12-17

Status Accepted

## Context

The [historical replay](0019-ten-tasks.md) crossed the build regression threshold on task 4. [Issue 25](https://github.com/micksoudant/rillasm/issues/25) calls for faster fresh invocations on the same sources while preserving the command interface, output and assembly.

## Decision

Defer backend, diagnostic, process and temporary file imports to the paths that use them. Replace eager dataclass setup with a function initializer and immutable lane and layout tuples. Preserve per-function state. Use shell parameter expansion for the launcher. Skip temporary directories for builds and avoid constructing signatures for text checks. Let process creation report missing tools. Preserve structured errors.

Parse common command-first forms directly and send unusual arguments, invalid options and help to argparse. Check both parsers against each other. Keep source validation, output path protections, flags, target selection and cache keys under the same rules. Refresh the installed skill after validating the package and checking the previous copy for drift.

## Alternatives

Import profiling with Python 3.14 and `-X importtime` showed that even after deferring backend imports, constructing help still loaded color and file utilities on routine invocations. A resident process would introduce shared state. Depending on an installed bytecode cache would change the deployment contract. Lower optimization levels might speed up builds but could change application performance. Leave those options aside.

## Evidence

The [reproduction guide](../../bench/startup/README.md) and [ledger](../LEDGER.md) record the fixed submissions, raw samples and controls. On a Ryzen 9 7940HS the geometric mean fell from 110.46 to 92.21 ms. Task medians ranged from 81.20 to 102.44 ms, previously 99.82 to 120.92 ms. All 600 builds passed the large oracle. Every plain RillASM executable matched its control byte for byte. Rust took 1.167× as long and Go 1.317× on this workload. Two Rust comparisons were within 5%. The isolated streaming build fell from 98.53 to 79.38 ms against 94.37 ms on 0.2.1.

All 95 unit tests passed, including parser comparisons, path handling, missing tools and independent function state. The independent reviewer also exercised the CLI. All 66 current and 59 archived assembly comparisons passed. Replaying the ten-task freeze changed only source fingerprints. The plain, ASCII and Han controls passed on x86-64 and emulated AArch64 with unchanged assembly. The conformance report matched the previous matrix with 18 cases per executed target and independent C callers on x86-64, portable and emulated AArch64. macOS ARM64 linked only. The skill validator passed.

## Consequences

The fast parser duplicates defaults. Extend the differential tests with any new CLI option and use the full parser alone if equivalence fails. Keep this experiment separate from the original authoring trial. Application runtime and agent costs were outside this retest. Preserve the baseline before further work on shared storage and lifetime checks. The syntax gate stays open.
