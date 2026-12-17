# ADR-0047 — Shortlist compact ordered kernels and isolate edit cost

Date 2026-12-17

Status Accepted

## Context

The [frozen pilot](0046-syntax-trials.md) closed with 72 fresh contexts. Both waves favor compact kernel declarations. The expression-order ranking flips between tokenizers. The B prompts repeat the changed semantics and include complete signatures. They do not measure changing a fragment whose existing behavior has to be understood.

## Decision

Record the [first decision](../../bench/syntax/README.md#closed-pilot) for [#52](https://github.com/micksoudant/rillasm/issues/52). Shortlist grouped signatures with postfix and ternary. Keep stable 1.1 for general programs. Preserve the A/B results as collected. Freeze [a separate known-signature comparison](../../bench/syntax/edits/README.md) on new tasks, with its own acceptance rules and scope. No new arm in the closed experiment. Prioritize a correct caller and efficient lowering over shaving a token. Treat the observed native regressions as backend research, before recommending a new default.

## Alternatives

Choosing postfix solely on its 15–20% saving against ordinary attributes most declaration savings to expression order. Dropping the missed submission would silently change the protocol. Avoid both. Include an offline check and message costs separately. Replacing control words with punctuation had a small benefit on apps and regressed on one.

## Evidence

The [ledger](../LEDGER.md#blind-syntax-pilots) covers all trial arms, a real two-file program and the application suite. Reviewers checked assignments, native checks, the handoffs and cost comparisons independently. All 413 submitted kernels and 12 programs passed. Seventeen handoffs used peer answers. One used the frozen fallback. The [timing audit](../../bench/syntax/timing/README.md) found an AVX2 penalty for changed operand order and a boolean multiply. Equivalent trees produced identical assembly. Each new edit starter fails all three routes before correction. Two freeze runs matched with the new independent numeric oracle. A reserved fixture name was caught and renamed before recruitment.

## Consequences

The pilots have no billing telemetry or native ARM speed result. They do not rank training corpora. The wider [#46 protocol](../ROADMAP-1.2.md#how-to-decide) remains open. Record all edit outcomes before closing #52. Deferred features stay deferred.
