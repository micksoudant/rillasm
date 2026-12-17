# Combined kernel skill smoke test

This is a new one-shot interface test for the combined skill under ADR-0051. It is separate from the [paired teaching comparison](../../teaching/README.md). Read the [frozen script](test.py) and [manifest](freeze.json). Before collection lock the exact prompt, card hash, tool, skill, compiler, assignments and ordinary reference. Reject one compiling negative control per kernel on all three routes. Six fresh authors, three per model, seed 329, default effort. One matched card with four new kernels per context. Use the sole prompt in the manifest, substituting the two assigned digits. No inherited context, assistance, reference lookup, retry, follow-up, extra authors or replacement. Authors may only read their assigned card and submit a single quoted heredoc through its local ./put. Isolation is by instruction. Use trusted drafts.

Count intact four-line libraries with the required interface and all 520 caller checks passing on x86-64, AVX2 auto and QEMU AArch64. Manually check the requested grouped form. Retain all errors. A perfect result supports use as a checkout guide on these examples only. This has no comparison arm, default promotion or general reliability claim. Count skill, submitted source and visible proxy separately in both tokenizers with js-tiktoken, including the prompt, normalized cat card, skill, brief, normalized ./put, source, reply and done. Excludes private work, shell routing, tool metadata and billing. The expected reply is received followed by LF.

From the repository root with the [native prerequisites](../README.md#reproduce) and js-tiktoken installed, run `python3 -B bench/basics/skill/test.py freeze`. The original run used `prepare DIR` then `collect DIR` after the six submissions. Rebuild the saved programs with `python3 -B bench/basics/skill/test.py replay` and compare stdout to results.json. Retire this task after authoring.

## Results

[All six first submissions](results.json) passed after the [protocol freeze](https://github.com/micksoudant/rillasm/commit/5090410). Each author wrote `tax yx=y-5*x` in grouped form and preserved all three named signatures. Four authors parenthesized the nested select in `remap`. Two relied on right association. Both spellings produced identical assembly to the ordinary reference within each route.

| Authors | Complete libraries | Checks across three routes | Source tokens per submission | Visible tokens per submission |
|---|---:|---:|---:|---:|
| GPT-6.3 Astra | 3/3 | 4,680 | 65 | 363 |
| GPT-6.2 Sol | 3/3 | 4,680 | 65 | 363 |

Counts in the last two columns agree for o200k_base and cl100k_base. The skill itself took 128 and 127 tokens respectively. All authors received the same four tasks. The brief is retired. See the [paired study](../../teaching/README.md) for controlled comparisons on the grouped subset.
