# ADR-0059 — Test one width rule across parameter forms

Date 2026-12-17

Status Rejected

## Context

The earlier [ADR-0058](0058-width-teaching.md) trial retained the original grammar. One author transferred a grouped-only slash to a named argument list, repeating the type of error observed in [ADR-0057](0057-grouped-widths.md). This motivates another approach under #46, #48 and #49.

## Decision

Test one optional numeric suffix on both forms with the [predeclared protocol](../../bench/author/width/uniform/README.md). Preserve explicit width and widening rules, argument roles and arithmetic. Use fresh assignments and the short guide as control.

## Alternatives

A shorter guide alone is the new control. Accommodating particular invalid replies after grading would compromise independent verification. Use new tasks and decline to adopt any form that fails the frozen criteria.

## Evidence

Previous named punctuation includes both the colon and u marker. Dropping those for unsigned examples lets both parameter forms end in exactly the same width text. Performance and transfer evidence pending.

## Consequences

The maintainer must guard against accepting ambiguous declarations, verify the existing assembly and record the cost on files that have no opportunity to benefit. Wider applicability needs independent replication.

### 2026-12-17 · Decline the numeric suffix

The [results](../../bench/author/width/uniform/README.md#results) were 15/20 for uniform and 17/20 for short. Both authors made errors under uniform. The candidate failed before the assembly equivalence gate. Retain the grammar and record this limitation in the progress ledger. The accepted short guide also showed transfer failures. Test delimited examples on a final holdout.
