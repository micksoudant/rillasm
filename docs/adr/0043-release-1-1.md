# ADR-0043 — Publish the verified 1.1 agent tools

Date 2026-12-17

Status Accepted

## Context

The release checklist in [issue 45](https://github.com/micksoudant/rillasm/issues/45) requires a reproducible installation and public download. [ADR-0035](0035-agent-efficiency.md) distinguishes the comparative token goal from correctness and compatibility gates. [ADR-0042](0042-agent-priority.md) applies to all candidate forms.

## Decision

Release 1.1.0 from a reviewed commit on main. Keep ordinary grammar, ABI, schema and the default skill. Offer the short starter, focused reference and repair topics, short replies, tighter compact output and guarded edits on request. Record deployment and study limits in the installation guide, compatibility guide, release notes and README. Update the CLI version, help and citation together. Include the two-model table alongside the older, separately labeled ten-task results.

Require the installed test to recover the broken rollup project through the new edit command, reject reuse of the old revision, and compare the restored bytes. Verify focused guidance, signatures, short errors, tests and unchanged compact assembly. Independent review identified that a temporary file can inherit a different SELinux label from the source. Compare labels before rename and fail closed. Exercise absent, matching and differing labels with mocks. This does not constitute a live SELinux deployment test.

## Alternatives

Replacing the default skill unconditionally could penalize unfamiliar repair. Shorter method syntax did not show a reliable total cost advantage. Keep the optional workflows and publish the comparison including peer wins. Delaying release for an unproven numerical target would withhold the measured gains from existing users.

## Evidence

All 147 tests passed on Linux x86-64. The schema check including tuning reports, skill validation and offline evidence checks passed. The independent recorder recomputed the two-model figures and found four 0.01 ms rounding errors in the transfer table. Correct the display and preserve the original samples. Neither model achieved the 30% lead over each peer.

Parameterize the archived [receipt comparison](../../bench/stable/receipt.py) with the installed revision and version while retaining the historical defaults. Require identical replay outcomes apart from those labels. Before publication check two source archives, relocated installation, native and emulated execution, assembly, ABI, historical apps and gameplay, and repeat the installed suite. Record the pinned revision and results below once available.

## Consequences

The tag must point to the exact source used in the tar. Verify anonymous downloads and the installed copy before closing the issue and milestone. Record the evidence on main after the source commit to avoid self-referential archive hashes. Keep the research queue and cost target visible after release.

### 2026-12-17 — Approve the pinned distribution

Both builds of 302f3dc9f9ee5cb8161bd68920822dc109b7922a reproduced SHA-256 `fcf269b52158ba74a321c035cfd92dc603c023d01729a2ee9974d85073328f7f`. Verified the relocated installation, restored project, stale revision refusal, manifest, cache invalidation and four corrupted package rejections. Eighteen fixtures passed on each of x86-64, portable and emulated AArch64. Darwin ARM linked only. The [replay procedure](../../bench/releases/1.1/replay.sh) records the verified package overlay and exact historical comparisons. Auxiliary tests used a disposable threaded harness. All 147 tests passed again with the installed files. Both models reproduced their archived scores for all 98 CLI drafts and 24 repair follow-up drafts. No additional recruitment. Historical gameplay retains the deliberately preserved failed draft.

The [ledger](../LEDGER.md#installed-110) reports installed timings and limits. Both fixed series produced identical binaries against 1.0.1. The small second-stage build loss repeated below 1%. Cross-check the receipt, suite, fixture hashes and timing samples offline. Publish the annotated tag at the source commit with only the tar and SHA256SUMS attached. Use the same files for the local deliverable.

### 2026-12-17 — Public verification

Verified evidence commit dda5100 on public main and the annotated v1.1.0 tag resolving to 302f3dc9f9ee5cb8161bd68920822dc109b7922a. Published [RillASM 1.1.0](https://github.com/micksoudant/rillasm/releases/tag/v1.1.0) under the existing user account. Retrieved the tar and SHA256SUMS over HTTPS without authentication. Both matched byte for byte. The checksum, reconstruction against the tag and relocated installation all passed. The full installation JSON from the public download matched the original. Link this release from the README and close issue 45 and milestone 9 after push verification.
