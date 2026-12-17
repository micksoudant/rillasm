# ADR-0042 — Prioritize agent reliability and total token cost

Date 2026-12-17

Status Accepted

## Context

The earlier interpretation gave human comprehension an independent acceptance gate. The owner clarified that agents are the intended authors and readers. A minified source form is welcome when agents can reliably generate, interpret and change it.

## Decision

Supersede [ADR-0040](0040-readable-source.md). Restore [ADR-0011](0011-agent-first.md) with one qualification. Human readability can break a tie among otherwise equivalent options. Never increase measured token cost, reduce agent reliability or sacrifice performance to improve it. Keep formatting available separately. No human study is a prerequisite for agent improvements.

Require correct results, stable contracts and efficient native code under [ADR-0015](0015-syntax-gate.md). Among qualifying candidates compare agent first and final correctness, then total tokens per correct solution including all attempts, context, replies and repairs. Report build time and runtime separately. Apply this priority to the [1.1 roadmap](0035-agent-efficiency.md), project instructions and [static method trial](0041-blueprints.md). The frozen briefs and scoring remain unchanged.

## Alternatives

Optimizing for the smallest source string alone overlooks costly instructions, misread programs and extra repairs. Requiring a human-readable default could exclude an agent-efficient representation before testing it.

## Evidence

The [forms comparison](0039-inline.md) found the most compact mechanical spelling. The [agent study](0038-transfer.md) separately measured how reference traffic and failures can outweigh even large source reductions. Three independent language investigations inform the next experiments. Compare actual generation costs before adoption.

## Consequences

Keep an optional source view for inspection. Measure alternative forms in isolated contexts and retain rejected versions and evidence. The 30% target against each peer remains open and separate from any release claim.

### 2026-12-17 — Research queue

Three independent reviews of other languages informed the [research comparison](../LANGUAGE-RESEARCH.md). Projecting an implicit entry point on 24 existing programs preserved all headers and both assembly outputs after reconstruction. It saved about 5% of visible traffic assuming no extra instruction or repair costs. This cannot close the gap to Go on its own. Test argument alignment and targeted type hints on unseen repairs first. Prototype adjacent values and explicit wide reductions only with boundary and alias tests. Token estimates alone qualify none of these spellings for 1.x.
