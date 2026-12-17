# ADR-0029 — Reproduce the private source distribution from pinned Git objects

Date 2026-12-17

Status Accepted

## Context

The [0.9 queue](0028-baseline.md) starts with [issue 35](https://github.com/micksoudant/rillasm/issues/35). Checkout tests can accidentally depend on local files or the installed skill. The release must carry a usable agent interface, documented dependencies and evidence for the exact artifact. Preserve the supported source contract, targets and schema under [ADR-0010](0010-road-to-1-0.md).

## Decision

Use an [explicit list](../../tools/release.files) and a [Python builder](../../tools/release.py) that reads blobs from a resolved commit. Require regular file modes, check local Markdown links and reject missing distribution entries under the skill, demos, examples and schemas. Use deterministic uncompressed USTAR with sorted members, zero timestamp, fixed IDs and normalized modes. Include a manifest with the source commit, version and SHA-256 per payload file. Write the archive digest separately and verify both against a fresh reconstruction. Require a new directory. Keep all artifacts private. The [install guide](../../INSTALL.md) becomes README.md in the package. Pin historical report links to their private Git revision.

Ship the complete skill, launcher, all eleven apps, examples and projects, command schemas, installation checks and platform harness. Resolve a launcher symlink before locating its sibling skills directory. Ignore Python environment overrides at launch. Keep raw Python coverage of UTF-8 input and output including latin-1 overrides. Use a fresh home, isolated working directory, installed commands, real diagnostic, symbol query, repair, project tests and cache invalidation. Run the independent C caller and platform fixtures from the extracted copy. The maintainer owns release approval and reproduction under [the procedure](../../bench/releases/README.md).

## Alternatives

A working-directory tar can include local credentials, stale outputs or unpublished edits. A whole repository archive would distribute experiments and historical measurements as part of the installed language. A compressed tar introduces compressor version and metadata dependencies for a small payload. Requiring a compiler binary per target would narrow portability ahead of host verification. Retain the source toolchain and explicit system dependencies. A digest alone cannot authenticate a distribution from an unknown source.

## Evidence

Independent queue and implementation review found dangling matrix links, a launcher failure under a symlink-only installation and interference from Python settings. Reproduced the launcher failure before the fix. The updated launcher passed nested symlink and hostile environment tests. Reviewers independently exercised 40,980 C calls across five routes and validated the original graphics digest in a relocated package. The language review identified documentation and argument order issues for [issue 36](https://github.com/micksoudant/rillasm/issues/36).

A disposable Git fixture produced matching archive bytes after an unpublished edit. The negative tests reject an unreviewed app, symlink, parent traversal, dangling link, changed revision, truncated tar, changed checksum and output reuse. The installation rehearsal passed all three project cases, imported body invalidation, 18 fixtures and a C caller per Linux route. Darwin linked only. All 119 tests, the evidence audit, both tuner schema checks and skill validation passed. The [launcher check](../../bench/releases/launcher.json) measured changes within 1.5% of 968b434 across check, diagnostic, weather and build medians. Rebuild the committed revision independently before closing issue 35.

## Consequences

Require an artifact-specific installation report and verified commit before release. Python, GCC, libc and platform tools remain external dependencies. The installer check executes trusted code and computes exact file membership, so run it before creating outputs in the distribution. Apply the compatibility and migration policy before freezing the 0.9 candidate. Defer signing and broader host support until independently verified.

### 2026-12-17 — #35 committed package replay

Rebuilt revision 9fe46659fb93c75a6c09396373ac66927c5d8cea twice, once from an independent local clone using a restrictive umask and C locale. [The archive report](../../bench/releases/0.5.0.json) records identical 317,440-byte artifacts, embedded manifest and the complete matrix from a relocated installation. Checked all 62 payload digests directly against Git. Negative extractions with an extra file, changed source, missing runtime header or nonexecutable launcher each failed before tests. The isolated repair passed. GCC reported miss, hit and miss after the import edit. All three executed routes and the Darwin link matched the original matrix.

The independent recorder verified tar membership and metadata and [recorded](../LEDGER.md) the two-token increase in the skill, both timing directions and measurement limits. Extend the offline evidence audit to check both recorded summaries, revision, digest, manifest coverage, controls and installation results. To validate actual bytes, rebuild with the pinned recipe. Refresh the installed skill after checking the preceding copy against 968b434. Verified package identity and three installed project tests. Continue with the 1.x compatibility proposal in issue 36.
