# Blind grouped width experiment

Freeze this protocol, guides and briefs before authors. Compare the [ecdd144 skill](base.md) with two smaller guides for unsigned grouped widths. [Split](split.md) appends an optional input width and an optional slash with a wider sum width, such as `x16/64`. [Packed](packed.md) joins the same digits as `x1664`. Legal single widths are 8, 16, 32, 64. Legal pairs are 8→16, 8→32, 8→64, 16→32, 16→64 and 32→64. No other combinations, aliases or widening maps. Default u32 and the existing explicit named form remain available. No grouped o input. No implicit scalar except k in grouped declarations.

## Slots

One fresh session per cell below, in order from left to right then top to bottom. Each gets the exact Markdown guide including front matter, concatenated with [A](a.txt) or [B](b.txt) as one message. No session history, tools, repairs, follow-ups or replacements. Count the received text with no added newline. A is new authoring. B includes ABI-preserving edits with an unused argument and arbitrary names. Deliberately oversample widths. Retire both briefs after this test.

| Brief | Slot 1 | Slot 2 | Slot 3 | Slot 4 | Slot 5 | Slot 6 |
|---|---|---|---|---|---|---|
| A | Astra base | Sol split | Astra packed | Sol base | Astra split | Sol packed |
| B | Sol packed | Astra split | Sol base | Astra packed | Sol split | Astra base |

Use GPT-6.3 Astra and GPT-6.2 Sol. Score five lines independently. Wrong line count fails the packet. Match the exact parameter names, order, roles, input and computation widths. Verify against independent outputs over edge inputs including unsigned overflow, zero lengths and partial blocks. Grade base with ecdd144 and candidate syntax only in the assigned arm. Preserve raw errors. Check whether equivalent sources produce identical typed operations and assembly. A different correct algorithm may pass behavioral tests without having identical instructions.

## Decision rule

Charge each prompt including its guide once plus the whole reply on o200k_base and cl100k_base. Divide each model and arm total by the number of correct lines across both briefs. Commands, diagnostics and retries are zero by design. Exclude hidden context, reasoning, message envelopes and grading. Require zero candidate errors, no regression on either brief or model and strictly fewer visible tokens per correct result for both models on both tokenizers. Among passing arms choose the lowest worst model/tokenizer cost. Keep the existing spelling if no arm passes. Check exact ABI and identical assembly for all equivalent forms before integration. This evaluates the combination of syntax and guide. It does not isolate a language effect or establish generality. Examine unaffected files and guide costs separately.
