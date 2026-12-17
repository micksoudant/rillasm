# ADR-0050 — Fix basic expression coverage and measure kernel teaching cost

Date 2026-12-17

Status Accepted

## Context

The owner wants to settle the foundations before expanding the language and asks whether the short spelling also costs less to teach. The general [1.1 skill](../../skills/rillasm/SKILL.md) and [compact kernel manual](../../agent/KERNEL.md) have different jobs. The earlier creation pilot spent 137 versus 121 o200k tokens on rules, guide and examples. Shorter examples saved 15 of those 16 tokens. It also omitted a critical select constraint.

## Decision

Freeze a [focused teaching pilot](../../bench/teaching/README.md) for [#48](https://github.com/micksoudant/rillasm/issues/48). Add a checkout-only [rill-k skill](../../skills/rill-k/SKILL.md) and a same-scope ordinary kernel control. Measure a shorter ablation separately. Retain the single-comparison rule. Keep the general skill, installed tools and release unchanged. Preserve this commit as the exact pre-recruitment snapshot before developing more general kernel signatures.

Fix a precedence-preserving expansion bug in the experimental parser. Retain explicit groups and wrap lowered ternaries. Avoid inserting parentheses around every binary operation. Strip decimal padding before checking the u32 range and diagnose keyword names directly. Add regression tests for flat expressions, grouping, decimal padding and reserved names.

## Alternatives

Counting the entire long manual against the general quick start would measure unrelated coverage. Removing safety instructions without testing actual behavior risks more repairs. Replacing the 1.1 parser or using inferred arguments would jeopardize existing callers.

## Evidence

Independent review reproduced a valid 201-term sum rejected by redundant nesting. The new tests and 155-test suite pass. All 126 archived definitions retained their headers and assembly on three routes. The motion demo passed all 793 cases per route and the image oracle. Two teaching manifests matched and the skill validator passed. Negative controls rejected seven wrong programs per route and a dropped argument. The new whole skill uses 136 / 137 o200k / cl100k tokens against 150 / 152 for the control. 14 tokens in each difference come from the examples. These counts alone do not measure correctness.

## Consequences

Require fresh author evidence before drawing usability conclusions. Keep the wider evaluation under [#46](https://github.com/micksoudant/rillasm/issues/46) separate. Reserve named parameters, multiple scalar slots and explicit widths for a separate, unambiguous grammar path with checked ABI and target coverage. Do not silently overload the grouped letters.
