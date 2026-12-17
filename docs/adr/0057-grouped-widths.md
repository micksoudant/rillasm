# ADR-0057 — Compare grouped widths and agent instruction costs

Date 2026-12-17

Status Rejected

## Context

The owner renewed the agent token objective after [ADR-0055](0055-widening-sums.md). Widening currently forces a named declaration even for single-letter arguments. Revisit this restriction for #46, #48 and #49 without changing arithmetic or the public interface.

## Decision

Freeze a [three-arm experiment](../../bench/author/width/README.md) with twelve independent sessions. Measure the guide and answer together. Only promote a candidate meeting the recorded accuracy, token and code generation criteria. Retain the named form for arbitrary interfaces. Keep stream behavior unchanged.

## Alternatives

Two explicit widths after the argument letters can use a separator or concatenate. A packed pair is uniquely decodable over the six legal increasing pairs today. Some pairs exceed the three-digit tokenizer grouping. The separator costs more on short pairs and may improve learning. The current guide teaches a single unsigned grouped width.

## Evidence

The byte product `d(x,y):u8->u64=x*y` costs 12 tokens including newline on both tested encodings. `d xy8/64=x*y` costs 8 and `d xy864=x*y` costs 6. These are isolated strings. Blind evidence is pending.

## Consequences

The maintainer must consider mistakes in number grouping, width-changing edits and the cost of teaching unused features. Neither the compiler nor the checkout skill changes until the trial is graded.

### 2026-12-17 · First results

Neither alternative cleared the frozen rule. Sol passed 10, 9 and 6 of 10 lines respectively on base, split and packed. Costs per correct result increased on both tokenizers. Unrelated status responses invalidated the Astra comparison. Retain the drafts, redacted counts and failures. The [ledger](../LEDGER.md) and [replay](../../bench/author/width/check.py) record the evidence. Keep current grammar and evaluate improved instructions separately.
