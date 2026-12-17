# ADR-0060 — Delimit examples and teach one full signature form

Date 2026-12-17

Status Accepted

## Context

The [previous trial](0059-uniform-widths.md) exposed transfer errors with two signature forms and inline examples. This follow-up for #46 and #48 measures how much an author needs to read before generating correct code.

## Decision

Freeze a [final comparison](../../bench/author/width/examples/README.md) with six fresh authors, the same pinned compiler and ten new tasks. Test only teaching changes. Keep the existing grammar.

## Alternatives

The baseline explains two forms. The shorter guide uses inline examples. A fenced named-only introduction reduces the number of rules in the initial prompt. It can cost more source tokens for eligible grouped programs.

## Evidence

The candidate costs 103/102 tokens on o200k_base/cl100k_base. Before adoption, require perfect independent grading and lower visible costs on each model and tokenizer with and without setup. Check emitted assembly against references.

## Consequences

The maintainer must document the selected skill, preserve the complete language reference, record negative findings and avoid broader ranking claims. Retire this test after use.

### 2026-12-17 · Adopt the examples guide

The [holdout](../../bench/author/width/examples/README.md#selection) passed all 60 lines. Each guide received ten correct answers from each model. The selected guide saved 37 tokens versus the original on both encodings and 9/8 versus short. The complete exchange per author fell from 499/497 to 462/460. Typed operations, public interfaces and emitted assembly matched on all four targets. No runtime or build change is claimed. Install the tested guide verbatim and test its three library examples and two independent programs.

This supersedes only the guide choice in [ADR-0058](0058-width-teaching.md). The [numeric suffix experiment](0059-uniform-widths.md) remains rejected. Keep grouped syntax available for informed authors. Preserve the unsuccessful pilots, update the README, roadmap and ledger and close this round. The next comparison should charge real checks and repairs on multi-turn tasks.
