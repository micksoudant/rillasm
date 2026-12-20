# ADR-0087 — Keep published versions and test the cost of first use

Date 2026-12-20

Status Accepted

## Context

The project has two priorities. Make RillASM useful for agent-driven development and give others a reproducible way to try it. Calling the redesigned language 1.0 would appear to mark its first stable release. GitHub already has public [1.0.0](https://github.com/micksoudant/rillasm/releases/tag/v1.0.0), [1.0.1](https://github.com/micksoudant/rillasm/releases/tag/v1.0.1), [1.1.0](https://github.com/micksoudant/rillasm/releases/tag/v1.1.0) and [2.0.0](https://github.com/micksoudant/rillasm/releases/tag/v2.0.0) releases. The prototype uses a different grammar. [ADR-0052](0052-clean-slate.md) preserves it and [ADR-0086](0086-stable-core.md) commits to compatibility for the redesigned language. [Issue 46](https://github.com/micksoudant/rillasm/issues/46) asks for controlled comparisons.

## Decision

Keep published commits, tags, downloads and version numbers intact. Describe 2.0.0 as the first stable release of the redesigned language on Linux x86-64. The first outreach campaign can begin independently of release numbering. Align the README with the four-byte exercise. Supply an optional [counter checker](../../tools/check_counter.py) on main, compatible with the original archive. Keep the public exercise separate from blind tasks. Link the [roadmap](../ROADMAP.md) to voluntary reports, engineering triage and the next matched study. Preserve credit and licensing.

## Alternatives

Reusing 1.0.0 would give an existing release identifier two meanings. Rewriting history or starting a new repository would complicate reproduction and break existing references without improving the language. Counting source alone would miss first-use instruction costs. Equating downloads with adoption would count internal verification and unconfirmed runs.

## Evidence

Verified the release list, archive branch and tags. Ran the counter checks on the original release and exercised empty input, thresholds, all byte values, a block tail, two valid expressions and three incorrect expressions. All 169 tests passed. A reviewer examined the authoring methodology and a separate recorder reproduced the [pilot](../../bench/author-cost/README.md), including both negative controls, object hashes and token counts. The two RillASM solutions cost 131 source tokens versus Rust’s 217. Visible prompts and replies cost 830 versus 597 on o200k_base. Rust built both objects faster. The supplied guide and single task limit interpretation. No language or compiler behavior changed.

## Consequences

The [ledger](../LEDGER.md) preserves the loss on first use. Measure reuse and guide discovery before claiming an agent advantage. Keep 2.0.x corrections separate from 2.1 experiments. The outreach review distinguishes internal checks, external reports, verified fixes and released fixes. External campaign results are pending.
