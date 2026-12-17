# ADR-0032 — RillASM 1.0.0 private release

Date 2026-12-17

Status Accepted

## Context

The [independent audit](0031-replay.md) closed the last 0.9 issue. Closed milestone 6 and opened milestone 7 with [issue 38](https://github.com/micksoudant/rillasm/issues/38). [ADR-0010](0010-road-to-1-0.md), [ADR-0011](0011-agent-first.md) and [ADR-0015](0015-syntax-gate.md) govern acceptance.

## Decision

Promote the audited ordinary-source contract to 1.x. Change CLI and reference version labels, update the migration and platform guides and include release notes in the reviewed allowlist. Preserve schema 1, all behavior, the skill entry point and the historical evidence. Clarify documented SDL input and window limits against display.h. Keep dense adapters experimental. Pin the source revision before recording its digest. Require matching independent builds, installation, full regression, historical and author replay, independent probes and measured peer comparisons before tagging the source revision. Keep both tag and release assets in the existing private user repository. Verify downloads and main separately.

## Alternatives

Changing syntax or instruction selection now would invalidate the candidate audit. The measured agent trials do not justify promoting either dense alphabet. A moving main archive would lose the link between the release manifest and a single reviewed tree. Universal performance and zero defects cannot be inferred from finite experiments.

## Evidence

Independent queue and implementation reviewers checked the acceptance boundary, earlier archive reconstruction, version-only compiler diff and package membership. Language review identified the display reference correction. Schema checks including tuning, evidence audit and skill validation passed. The [matrix](../../bench/stable/conformance.json) matches 0.9 apart from the version. Each Linux route passed all 18 fixtures and a C caller. AArch64 used QEMU. macOS linked only. All 124 tests passed without skips. The 66 assembly checks in bench/startup/compat.py against 851f83a reproduced the hashes from bench/surface/compat.json. Final archive and replay receipts are pending.

## Consequences

The [compatibility policy](../COMPATIBILITY.md) binds later 1.x work. Stop promotion on a known wrong result, lifetime violation, or unexplained target failure. Preserve failed trials. Track token, build and run ratios separately, with the original scope of the trials and no universal claim. Leave freestanding Linux experiments outside 1.x guarantees.

### 2026-12-17 — #38 source and acceptance replay

Pushed and verified source 097c1862f249a22bdb49019d3481ac073d72ed42 on private main. Both [reconstructions](../../bench/releases/1.0.0.json) and the separate local deliverable matched at SHA-256 `45fa4b4f6e67dfadc45a475d8af176a32444f5813bb0ead26028e90f0622ac9c`. Checked hashes against Git, four damaged installs, relocated project repair, cache invalidation and full installed matrix. The [suite](../../bench/stable/suite.txt) passed 124/124 using verified package files. The installed skill still matched the 0.9 tree. Updated the two versioned scripts and three references, checked for exact equality with the new tree and passed three project tests from the installed skill.

[Replay](../../bench/stable/README.md) matched the earlier results across ordinary and experimental source, assembly, fresh candidate submissions, negative checks, historical programs and graphics. The disposable surface harness substituted a thread pool for a process pool to avoid host restrictions. No comparison logic changed. Record hashes after exact comparisons, substituting only the expected version and installed revision. Preserve logs, losses and measurement scope in the [ledger](../LEDGER.md). Extend the offline evidence checks to cover both the new release and final peer timing data.

Queue review recommended pinning the matrix link to the release tag. The implementation reviewer reconstructed earlier releases. Language review checked semantics, control flow, storage and package references. Independent recording verified the archive, replay and ten-task comparisons. The trials favor ordinary source for compatibility. Shorter spellings reduced authored bytes or tokens on many inputs but fell short on measured task cost against peers. No 100× result or universal optimality claim. Neither a full Linux rewrite nor claims of a faster kernel follow from these data.

### 2026-12-17 — #38 acceptance

The final packaged ten-task rerun matched all speed fixtures. Plain built in less time on all ten tasks. Runtime was effectively tied with Rust and ahead of Go overall. The two maintenance sessions confirmed the changed-build advantage and unchanged-build loss to Go. The userspace bitmap scan matched its prior guarded tests and machine-code bytes. Keep the [systems experiment](../FUTURE.md) separate. The independent evidence review, offline checks, schemas, skill validation and archive verification passed. No unresolved release blocker surfaced. Verified private visibility, user ownership, main as default and no conflicting release tag. Approve an annotated v1.0.0 tag on the tested source, with only the tar and SHA256SUMS attached to the private release. Require remote asset and tag verification before closing the issue.

### 2026-12-17 — #38 published

Pushed and verified evidence commit 5b3a1bd on main. The remote annotated tag v1.0.0 resolves to 097c1862f249a22bdb49019d3481ac073d72ed42. Published the [private stable release](https://github.com/micksoudant/rillasm/releases/tag/v1.0.0) under the existing micksoudant user namespace. Both downloaded assets matched local files byte for byte. The checksum passed and `python3 -B tools/release.py verify v1.0.0` with the download directory reproduced the recorded archive digest and 67-file manifest. Keep later evidence commits on main. Reproduce the release from the tag.

GitHub confirmed issue 38 completed. Closed milestone 7 with one completed issue and zero open. The repository remained private, with no open issues at release close.
