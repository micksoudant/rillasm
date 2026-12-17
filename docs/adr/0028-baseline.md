# ADR-0028 — Retain ordinary source for the 0.5 compatibility baseline

Date 2026-12-17

Status Accepted

## Context

The [agent-first policy](0011-agent-first.md) and [syntax gate](0015-syntax-gate.md) require evidence on efficient operations, ABI, maintenance, correct execution and agent cost before further stack expansion. [Issue 34](https://github.com/micksoudant/rillasm/issues/34) revisits all eleven applications after the arithmetic, storage, stream, graphics, record and inference changes. The compiler has a shared typed representation for checked lanes and storage. Target-specific acceleration still requires explicit coverage.

## Decision

Version the integrated compiler and packaged references as 0.5.0. Carry ordinary source with explicit public signatures, compact and expanded forms for single files and diagnostic schema 1 into release candidate testing. Retain the experimental dense and grouped adapters separately. The [agent guide](../../agent/README.md) distinguishes the Python module unpacker from the CLI that checks a single file. Preserve the grammar, target choices and caller obligations. Keep each new optimization subject to ADR-0015.

Adopt the release process in [ADR-0010](0010-road-to-1-0.md). Advance the queue from the base language milestone to 0.9 after the tested commit reaches private main. Prioritize a verified installation from a clean archive, versioned reference and migration rules, then an independent compatibility replay. A stable 1.x promise depends on those results. No public release or new platform claim.

## Alternatives

Promoting the smallest source would save about 15% over compact demo source with local renaming. In the [ten-task trial](0019-ten-tasks.md), ASCII used 213.03 visible o200k tokens per correct solution against 219.57 ordinary, 212.37 Rust and 199.43 Go. In the [successive edits](0027-repair.md) the saving over ordinary was 2.1%. The [heatmap](../../bench/heatmap/README.md) showed that supplied context can reverse the ordering. Han did not consistently improve the cost. There is no independent cross-model replication or full token telemetry to justify a switch. Inferring public arguments from operations also risks silently dropping parameters. Human readability carries zero weight.

## Evidence

The [comparison](../../bench/surface/README.md) checked seven forms of 16 files, with 96 header comparisons and 600 assembly comparisons against the originals across 100 program and route combinations. A second run reproduced the report byte for byte. Independent language review checked x86-64 and four direct widths. The recorder checked both encodings and 150 latency samples. The [ledger](../LEDGER.md) records the current costs and limitations. All 66 assembly comparisons with 7d5dfd8 matched, including project files. All 116 unit tests passed. The [target matrix](../../bench/surface/conformance.json) changed only its version. The 1,200-frame graphics digest, state traces and userspace bitmap report reproduced. The bitmap scan matched an independent C control on x86-64 and AArch64 under matched constraints. No kernel performance result follows.

Implementation review found two blockers. With latin-1 stdout, rewriting a UTF-8 literal containing bytes c3 83 c2 a9 silently produced c3 a9 in fmt, compact and expand. A literal double dash after the application argument marker triggered a usage error. The [regressions](../../tests/test_cli.py) failed before the fixes. Set UTF-8 output on compiler and dense entry points, use UTF-8 file writes, and pass the tail after --args through without parsing it. Recheck emitted source through execution, including Han, empty arguments and literal switches. Schema validation, skill validation and the offline evidence audit passed. Compare the installed skill to 7d5dfd8 before refreshing it. The updated package matched the checkout and passed three rollup tests.

## Consequences

The evidence supports compatibility on the tested grammar and platforms. It cannot prove minimum token cost, arbitrary instruction coverage or absence of all defects. Dense module packing, broader target support, freestanding code and full billing comparisons remain open. The 100× goals are unmet. Reopen the gate on any reproducible wrong code or invalid lifetime acceptance. Preserve unsuccessful trials and require a regression before proceeding.

### 2026-12-17 — Private integration and release queue

Verified private main at 232c2d033b4c306397c104fb70a486a2688eff36 and closure of issue 34. Closed [the base language milestone](https://github.com/micksoudant/rillasm/milestone/5) with 18 closed issues and zero open. Opened [0.9](https://github.com/micksoudant/rillasm/milestone/6) as the sole active milestone. Verified its three open issues in delivery order.

1. [#35](https://github.com/micksoudant/rillasm/issues/35) builds repeatable standalone archives and tests the installation outside the checkout.
2. [#36](https://github.com/micksoudant/rillasm/issues/36) defines the compatibility and deprecation policy with migration evidence from c52d113 and 232c2d0.
3. [#37](https://github.com/micksoudant/rillasm/issues/37) requires an independent replay with previous examples, target coverage, fresh agents and a review of release blockers.

Keep the reproducibility and installation tests first so subsequent checks exercise what agents will receive. Preserve the 0.5 reference revision for comparisons. Leave repository ownership and visibility unchanged.

### 2026-12-17 — Readability policy updated

The [successor decision](0040-readable-source.md) supersedes the zero weight for human readability. Historical results and the agent effectiveness tests still stand.
