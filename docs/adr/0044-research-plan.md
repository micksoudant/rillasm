# ADR-0044 — Research lower agent cost and checked native optimizations for 1.2

Date 2026-12-17

Status Accepted

## Context

The [1.1 release](0043-release-1-1.md) improved the short CLI workflow over 1.0.1. Both peer workflows still used fewer total tokens. The owner asked for alternative approaches to representation, native speed, agent understanding and built-in features before selecting the next implementation work. Preserve [agent priority](0042-agent-priority.md), the [syntax gate](0015-syntax-gate.md) and [1.x compatibility](../COMPATIBILITY.md).

## Decision

Adopt the [research roadmap](../ROADMAP-1.2.md) and link it from the README and existing language investigation. This decision authorizes an experimental queue. It selects no new grammar, default skill, release date or backend strategy for distribution.

Open [milestone 10](https://github.com/micksoudant/rillasm/milestone/10) following the completed 1.1 milestone. Create issues [46](https://github.com/micksoudant/rillasm/issues/46) for preregistration, [47](https://github.com/micksoudant/rillasm/issues/47) for checked scalar and vector lowering, [48](https://github.com/micksoudant/rillasm/issues/48) for examples and targeted feedback, [49](https://github.com/micksoudant/rillasm/issues/49) for reusable operations, [50](https://github.com/micksoudant/rillasm/issues/50) for conditional large edits and [51](https://github.com/micksoudant/rillasm/issues/51) for independent replication and scope selection. Keep the 30% lead over each optimized peer as a research objective. Freeze actual screening thresholds and matched controls in issue 46 before new trials.

## Alternatives

Three independent reviews proposed smaller starting examples, a reusable typed API, compiler-selected execution strategies, diagnostic-bound edits and constrained generation. A different alphabet alone leaves too much overhead. Reducing only setup still leaves too many submitted tokens. A benchmark-specific primitive would hide the work in its implementation. Test reuse on unseen compositions and offer equivalent libraries to both peers. A syntax mask would have admitted the well-typed empty-array failures. Test typed context and bounded feedback first.

Expanding only direct AVX2 emission overlooks ordinary checked loops. On this host nine of eleven application assembly files matched between baseline x86-64 and dispatch. Retain the scalar fallback. Test both a lower-cost word check and an adjacent vector loop before paying for another backend. Keep buffered I/O explicit.

## Evidence

The [static analysis](../../bench/strategy/budget.json) uses the frozen CLI records and both original encodings. After matching Go's non-submission cost, Astra would still need 373 fewer submitted tokens and Sol 246 to reach the original 30% target. The shortest speculative API was designed with knowledge of the answers and has no agent or execution evidence.

The [probe](../../bench/strategy/README.md) changes the generated C for one pinned program. An initial four-way screen suggested a vector opportunity. The follow-up retained explicit word checks and produced the same assembly as the corresponding unchecked experimental controls. The [ledger](../LEDGER.md#adjacent-16-bit-words) records shorter large-input times, small-input losses and code growth. The independent evidence recorder checked both six-way runs, recompiled the generated assembly, and verified fixture hashes and timing statistics. Repeated the final commands for both designs and retained the verification samples. They matched the earlier code, fixture and output hashes. No ARM timing, new blind result, peer speedup or product change follows.

## Consequences

The maintainer can proceed from the protocol issue to independent compiler and agent pilots, then test their combination. Publish negative results in the ledger and ADRs. A default change requires evidence on separate tasks and a fresh-agent handoff. Preserve stable installation and original results while the research proceeds.

### 2026-12-17 — Verification

All 147 regression tests passed. Reproduced the budget file byte for byte and verified the historical README tables. Extended the offline audit to check both token budgets against prior authors, variant coverage and paired assembly hashes, fixture consistency, sample medians and dispersion. The audit, local roadmap links and staged ADR checks passed.

### 2026-12-17 — Compare syntax first

The [successor for experiment order](0045-notation.md) places the blind syntax comparison after protocol design and before compiler, guide and API pilots. The Python-shaped sketch remains illustrative. All other evidence and compatibility gates remain in force.
