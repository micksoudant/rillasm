# ADR-0045 — Compare notation before choosing an API

Date 2026-12-17

Status Accepted

## Context

The owner wants a language designed for agents. The [previous roadmap](0044-research-plan.md) included a Python-shaped expression example and a plan to build guidance around the current language. Neither the alphabet study nor the prior kernel trials established which expression order transfers best to fresh agents.

## Decision

Revise the experiment order in [ADR-0044](0044-research-plan.md). Keep [ADR-0042](0042-agent-priority.md) and [ADR-0015](0015-syntax-gate.md). The [roadmap](../ROADMAP-1.2.md) makes the syntax comparison the first experiment after protocol design. Add [issue 52](https://github.com/micksoudant/rillasm/issues/52) to milestone 10 and update issues 46 through 50 to state the dependency and remove the assumed Python adapter. Preserve issue 51 for replication. Link the comparison from the README.

Compare learning, writing, debugging and changing the same operations in different notations. Separate declarations, expression order, vocabulary and tool-provided context. Use the existing grammar for compatibility and as a baseline. No preference for Python or human readability except the existing human tie-breaker. Make no claims about access to model training corpora. Test observable transfer to unfamiliar tasks.

## Alternatives

Picking a surface by isolated token counts overlooks teaching and mistakes. Discarding typed declarations entirely can change the ABI during an edit. Selecting an API first risks confusing a useful operation with the spelling used to introduce it. Keep the 1.1 compiler and guide unchanged until a candidate proves itself.

## Evidence

The [fixture probe](../../bench/notation/README.md) checks eleven spellings against the same six archived u32 kernels. The [ledger](../LEDGER.md#alternative-syntax-before-12) reports full-source and isolated-expression tradeoffs. All five assembly hashes reproduced the earlier comparison. Both complete runs matched byte for byte and all 147 regression tests passed. An independent reviewer proposed holding the declaration fixed. A separate recorder verified both tokenizers, the C header and archived assembly identities. The small postfix advantage over ternary vanished under cl100k. This is a feasibility screen only.

## Consequences

The [blind experiment design](../../bench/notation/README.md#design-for-the-first-blind-comparison) requires matched tools, failure accounting, separate models and held-out verification. The translators are limited to these fixture shapes. General parsing, diagnostics and the blind trial remain future work. An inconclusive result permits research to continue with the stable control. No alternate syntax enters the released frontend through this decision.
