# ADR-0088 — Set evidence gates for four compatible releases

Date 2026-12-20

Status Accepted

## Context

The [pilot](../../bench/author-cost/README.md) in [ADR-0087](0087-outreach.md) found 131 vs 217 source tokens for RillASM and Rust but 830 vs 597 with prompts and replies on o200k_base. Both optimized Rust objects built faster. [Issue 46](https://github.com/micksoudant/rillasm/issues/46) needs an unseen comparison that charges discovery and reuse. Published exercises including the counter and pilot are retired.

## Decision

Use the [roadmap gates](../ROADMAP.md#release-gates-for-2124--2026-12-20) in order. Separate evidence for author guidance from evidence for compilation speed in 2.1. Preserve [ADR-0086](0086-stable-core.md) throughout. Reproduce correctness problems immediately, including before 2.2. Distinguish invalid C lifetimes and unchecked caller obligations from wrong results on defined inputs. Scope 2.3 support statements to demonstrated native systems. In 2.4 measure existing composition and generated assembly before proposing syntax or a backend.

Freeze hashes of briefs, guide variants, independent oracles, mutants, retry rules and model assignments before recruitment. Compare fresh Astra and Sol authors with an identical discovery menu and retain non-readers in their assigned groups. Balance handoff directions. Report fallback checkpoints separately. Repeat any promising intervention on a different reserved workload. Count visible requests, replies and failures once each and report unavailable costs. Review correctness, reliability, builds, memory, object size and runtime separately.

Adopt readable, idiomatic Rust as the eventual compiler implementation per the owner’s direction. Follow the [staged migration](../ROADMAP.md#compiler-migration-to-rust). Start with a measured stage and a reversible opt-in comparison. Require maintainability review of names, types, error paths, invariants and unsafe boundaries. Keep RillASM itself agent-first. Keep Python as a differential reference, compare diagnostics and defined behavior with independent oracles and the frozen compatibility suite, and measure installation, build stages, memory, object quality and runtime before each cutover.

## Alternatives

Replacing the whole compiler at once would make regressions hard to localize. A faster Rust peer build does not predict gains from porting the frontend. A source-only score would reverse the pilot ranking. Giving one arm automatic documentation confounds retrieval with content. Reusing the same project measures accumulated effort but provides no independent replication. Combining guide and compiler changes obscures attribution. Calendar releases, a blanket memory-safety promise and treating emulation as native support lack evidence.

## Evidence

Verified the clean handoff at 359ff18 against origin/main and the released v2.0.0 at 9c8048e. The launcher, compiler and checkout skill match the tag. A methods reviewer recommended balancing the author transitions, testing deliberately damaged controls and recording missing chains. The new study and prospective release decisions remain pending.

## Consequences

The engineering owner records evidence with independent reviewers and a separate progress recorder before integrating each change. Keep existing defaults on an inconclusive trial, preserve release tags and verify main after each push. This planning decision changes no compiler behavior or support claim.

### 2026-12-20 · First study freeze

Before recruiting, recorded SHA-256 `8896b928efb13f48e530f0819f110e14544f1c4814e98b1deb0dbec753215041` for the sorted GNU sha256sum manifest of the frozen files. Keep the reserved brief private until its own trial closes. Review identified a too-specific example and possible loss of interrupted drafts. Replaced the example, journaled submissions before compilation, separated transition costs and extended the controls. Four positive stages passed and six faulty controls failed for the expected reasons. All 169 tests passed with the local Clang, AArch64 GCC and QEMU tools enabled after a first run skipped nine. The study changes no shipped guide.

### 2026-12-20 · First matched results

Retire the [first project](../../bench/matched21/README.md). Preserve its prompts, requests, drafts, controls, feedback, aggregate counts and native evidence. The frozen broker mutated cached snapshots across sends. Reconstruct from the original requests and verify every retrieval. There were no retries. An independent reviewer checked all 24 stages, including two repeated export failures in the original group, and reproduced costs, disassembly, object hashes and checksum. A separate recorder verified the [ledger](../LEDGER.md).

The optional focused guide reduced visible o200k_base cost per correct stage from 385.7 to 269. Rust used 432.5 across the sequence and won on first use. Full-file resubmission, a single failed chain, correlated edits and missing provider usage limit inference. Both focused recipients lost runtime to the original recipients on this host. Optimized Rust built clean and changed files faster, with higher child peak RSS. Keep the current guide and compiler defaults. Test the reserved task, investigate emitted code and separate startup from native build costs before adoption.

### 2026-12-20 · Offer the ABI guide for specified unsigned kernel interfaces

The [holdout](../../bench/matched21/signal/README.md) met the prespecified criteria on both encodings. SHA-256 of the second manifest before recruitment was `9790e9146369b6786a44dbf0235270310904d7784bce3ac316b165e5b9ca19e9`. A separate reviewer verified the oracle controls. Both focused authors passed, at 440 / 435 tokens per correct answer versus 959 / 954 for one of two original authors and 516.5 / 515.5 for two Rust authors. Both original-group export failures across studies were Sol sessions. Each focused implementation built slightly slower than the one successful control here. Rust built and ran faster. The earlier project’s runtime loss followed the conditional billing object when independently paired with each credits object. The [ledger](../LEDGER.md) preserves samples, caveats and feedback.

Offer the exact tested [ABI guide](../../skills/rillasm/ABI.md) alone for unsigned kernels with given C signatures. Test the frozen text and both example symbols. Keep the general guide, syntax, CLI, export prefix and compiler unchanged. Replacing the default, stacking guides, adding syntax and automatically rewriting conditional products lack transfer evidence. The README routes readers to the optional card. Discovery outside the menu remains unmeasured. Use the original broker only as a historical record. The holdout stores each complete submission separately, shares tokenizer code via a main guard and uses the actual probe prefix. Retire both projects. Continue build profiling before choosing a first Rust component.

This optional guide can be integrated separately because its two trials held the compiler fixed and the adoption criterion was author cost with preserved correctness. The 2.1 release still requires separate build evidence. All 170 tests passed with cross tools, including the new header check. The original costs reproduced byte for byte and the holdout replay matched the costs, symbols and valid object hashes.
