# ADR-0060 — Delimit examples and teach one full signature form

Date 2026-12-17

Status Proposed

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
