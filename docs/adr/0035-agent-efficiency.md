# ADR-0035 — Spend fewer tokens per correct solution in RillASM 1.1

Date 2026-12-17

Status Accepted

## Context

The public release has shorter submitted programs and higher measured visible agent cost than both peers on the [ten tasks](../../bench/ten/README.md). [ADR-0011](0011-agent-first.md) prioritizes agent cost after correctness and efficient assembly. Keep [ADR-0015](0015-syntax-gate.md), the [1.x contract](../COMPATIBILITY.md) and [public distribution policy](0033-public.md) in force.

## Decision

Open [milestone 9](https://github.com/micksoudant/rillasm/milestone/9). Target at least 30% fewer visible tokens per correct solution than each optimized Rust and Go workflow at equal or higher correctness. Compare first drafts and final answers. Count all attempts, instructions, task material, commands, loaded guidance, submitted code, diagnostics and feedback. Include failed sessions in the numerator. Zero successes cannot win. Separate source from visible traffic. Use o200k_base as primary and cl100k_base for sensitivity. Report missing telemetry explicitly.

| Issue | Order of work | Check before moving on |
|---|---|---|
| [41](https://github.com/micksoudant/rillasm/issues/41) | Pin 1.0.1 and separate fixed and variable costs | Historical text, outcomes and counts reproduce |
| [42](https://github.com/micksoudant/rillasm/issues/42) | Compact diagnostics, positional signatures and focused reference lookup | Opt in, preserve existing commands and schema, retest skill and measure all traffic |
| [43](https://github.com/micksoudant/rillasm/issues/43) | Guard incremental edits and evaluate compact authoring | Preserve unaffected bytes, signatures and generated code, reject stale or ambiguous edits |
| [44](https://github.com/micksoudant/rillasm/issues/44) | Freeze matched fresh development and repair trials, then iterate and replicate | Equivalent tools, explicit access limits, hidden cases and negative controls, first and last drafts, time, cost, uncertainty and losses |
| [45](https://github.com/micksoudant/rillasm/issues/45) | Test and ship the verified public distribution | Audit applications, gameplay, ABI, lifetime errors, assembly, Linux execution, builds, runtime and installed use |

Use fresh isolated contexts on a common protocol with at least three authors per arm. Include 1.0.1, the candidate, optimized Rust and Go. Use additional model families when available and authorized. Report distributions across authors, tasks and model groups separately. Keep the 30% target explicit even when unmet. Never remove task context from only one arm or label replayed savings as fresh agent performance. Preserve the existing grammar until a replacement qualifies. Block promotion on unexplained correctness or compatibility regressions. Investigate repeatable build or runtime regressions above 5%.

## Alternatives

Minimizing source alone cannot reach this target on the original protocol. The 4,878 tokens in three ordinary packets already exceed 70% of the entire Rust total of 6,371 and Go total of 5,983. The 30% goal would permit at most 4,459 or 4,188 whole tokens respectively for 30 correct submissions. Hiding instructions in the harness would misstate the savings. Keep the historical comparison immutable. Shorten the actual default workflow and offer the same common task and edit affordances to peers.

## Evidence

Verified the 1.0.1 archive from tag edb56d8 against its release receipt. Replayed three archived repairs with the installed compiler, preserving all command statuses and replies. The [profile](../../bench/efficiency/baseline.json) matched all 384 checks and both original token totals. Entry skill cost 292 o200k tokens. Error, symbol and test responses cost 73, 65 and 17. Full references cost 743 to 2,373 each. Recomputed the ten-task and two-edit cost records. Independent reviews identified fixed packet cost, redundant symbol traffic, explicit positional order and overlapping replacement matches as high priorities.

## Consequences

Record every optimization and rejection with reproducible commands, matched evidence and independent review. Ship a shorter interface only with evidence for usability. Maintain compatibility with installed 1.0 clients and keep the original descriptions and benchmark history available.

### 2026-12-17 — Agent priority clarified

The [current design rule](0042-agent-priority.md) supersedes ADR-0040. Prioritize agent correctness and total token efficiency, with human readability only as a tie-breaker. Retain the original experiments and evidence.

### 2026-12-17 — Maintain the active plan as requirements change

Keep the 1.1 milestone active through verification and publication. Capture steering in dated ADRs and revise dependent checks in this plan. A scope clarification alone does not suspend work or establish completion. Retain the original targets and frozen trials for comparison.

Issue 44 now includes unfamiliar repair, reusable record behavior, independent cross-language research and the agent-first evaluation in [ADR-0042](0042-agent-priority.md). Human readability breaks ties only. Review [the research queue](../LANGUAGE-RESEARCH.md) against total visible cost, first and final correctness and native performance before promoting any new notation. Issue 45 also requires an installed repair and stale edit check, short profile and compact source verification. Record the peer target outcome separately from packaging success.

### 2026-12-17 — Release outcome and remaining objective

The [verified release](0043-release-1-1.md) completes the 1.1 delivery plan. The optional profile reduced visible cost on both models relative to 1.0.1. The target of 30% below both optimized peer workflows remains unmet. Preserve it for further research. On Astra, removing every source token alone would still exceed the Go budget. Prioritize reductions in repeated task and reference traffic that peers can also use. Measure agent success and cost on new held-out development and repair tasks before promoting any format.
