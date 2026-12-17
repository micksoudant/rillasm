# ADR-0033 — Publish RillASM under Apache 2.0

Date 2026-12-17

Status Accepted

## Context

The creator authorized public distribution of the existing personal repository with attribution to Mick Soudant. Milestone 8 and [issue 39](https://github.com/micksoudant/rillasm/issues/39) track this release.

## Decision

Supersede the visibility requirement of [ADR-0007](0007-repository.md). Keep the existing owner, history, tag and main branch. Make GitHub public and update its description. Preserve the 1.0.0 artifact and publish 1.0.1 with the official Apache License 2.0, NOTICE, author list, citation, contribution and naming guidance. Include exact license and notice copies in the standalone skill. Update the maintainer rules, installation guide, quick start and release guide. The compiler changes only its version labels.

## Alternatives

MIT lacks the explicit notice and patent provisions selected here. A new repository would disconnect releases from their history. Replacing the 1.0.0 archive would break reproducibility.

## Evidence

Independent reviewers checked history, runtime distribution and packaging. Scans of 50 commits, 797 blobs and one tag found no common credential or personal path matches. Reviewed issue and milestone text and release metadata. No Actions runs or issue comments were present. Automated checks cannot guarantee detection of every sensitive detail or establish copyright title.

All 125 tests passed including independent checks on the Apache text digest, author, citation and bundled copies. Validated CFF 1.2.0, skill and CLI schemas. The quick start passed three project tests and counted two lines. All 66 assembly comparisons matched 1.0.0. The conformance matrix matched apart from the version. Linux x86-64, portable and emulated AArch64 each passed 18 cases and a C caller. macOS linked only.

## Consequences

Anyone can download and fork published code. Keep attribution with redistributions and account for embedded runtime code. Contributions require no copyright assignment. Naming guidance does not claim trademark registration. Verify anonymous access and checksums after publishing.

### 2026-12-17 — #39 public verification

Pushed edb56d8 to the existing main branch and verified the upstream hash. GitHub now reports PUBLIC, the original user owner and Apache License 2.0. The anonymous repository page showed Mick Soudant in its title and offered the citation control. The annotated tag v1.0.1 resolves to edb56d8f18744fa256e0a0113fff9b46c7b309f3. Published the [latest release](https://github.com/micksoudant/rillasm/releases/tag/v1.0.1) with the tar and SHA256SUMS. Downloaded both assets without authentication. Each matched its local counterpart. Reconstruction from the tag and both compiler and standalone skill project tests passed on the downloaded release.

Added the [receipt](../../bench/releases/1.0.1.json), reconstruction instructions and offline checks on the two build summaries, installation, altered packages and standalone notices. The prior 1.0.0 archive and tag remain unchanged. Close issue 39 and milestone 8 on verified integration.
