# Uniform unsigned widths

Use the [previous two-message setup](../ready/README.md) unchanged, including READY and the same prefix. Test [the accepted short guide](../followup/short.md) against [one suffix rule](skill.md) on a fresh [ten-task brief](task.txt). One independent session for each slot, in order GPT-6.2 Sol uniform, GPT-6.3 Astra short, GPT-6.3 Astra uniform, GPT-6.2 Sol short. No replacements, repairs or author tools. Charge all visible messages including setup and report source separately. Keep every failure. Retire this brief after use.

The candidate permits a numeric width suffix in either signature, e.g. `f xk8/32=x<k` or `f(x,$k)8/32=x<k`. Same input, operation widths and roles as `f(x,$k):u8->u32=x<k`. Preserve old forms, grouped default u32 and the first implicit output o. The new form requires a numeric width for parenthesized parameters. No widening maps, extra unsigned markers, ambiguous implicit widths, slash syntax in old colon types or packed digits.

Use the same [independent grading](../README.md) with ten lines. Require every candidate line correct, lower reply and total costs on each tokenizer on each model with and without setup, and identical operation trees, headers and portable, x86-64, AVX2 and AArch64 assembly on equivalent sources. Test rejected forms and replay old numerical suites before adoption. Keep the prior guide if any condition fails. This trial deliberately targets width-heavy calculations and edits. It can justify an optional form in the preview, with no conclusion about generality. Quantify changes on unaffected demos and the teaching cost for small tasks.

## Results

[Frozen at 98d69bd](https://github.com/micksoudant/rillasm/commit/98d69bd) · [Drafts](answers.json) · [Results](results.json) · [Replay](check.py)

| Author | Guide | Correct | Source tokens | Total tokens |
|---|---|---:|---:|---:|
| Sol | Uniform | 7/10 | 106 / 104 | 463 / 460 |
| Astra | Short | 7/10 | 106 / 104 | 463 / 459 |
| Astra | Uniform | 8/10 | 95 / 93 | 451 / 448 |
| Sol | Short | 10/10 | 116 / 114 | 473 / 469 |

Pairs are o200k_base / cl100k_base. Uniform failed on both models. Sol dropped a named width and added an invalid prefix on the two stdin tasks. Astra omitted an output and joined parameter names inside parentheses. Keep the existing grammar. The short guide also needs review. Astra prefixed three grouped declarations with explicit types, resembling the explanatory prefix in that guide. This observation suggests a test with delimited examples. Causation is unproven.

Replay from the project root with `python3 -B bench/author/width/uniform/check.py` and the [pinned baseline setup](../README.md). The adapter handles numeric suffixes only in the uniform arm. The compiler and skill are unchanged by this rejection. This task is retired.
