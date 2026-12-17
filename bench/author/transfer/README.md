# Follow-up after the initial loss

Freeze this check with the candidate compiler before recruitment. Same compiler in both arms. Compare the [original](../before.md) with the [revised skill](skill.md) on a fresh brief. One user message per new context, concatenating the exact guide and [task](task.txt). No tools, retries, follow-ups or replacements. The sole response is recorded as received, with no trailing newline added for counting. Charge the full message and full response independently in o200k_base and cl100k_base using js-tiktoken. Report visible tokens per correct answer for each model, and first-pass accuracy. No private reasoning or billing estimate.

| Slot | Model | Guide |
|---|---|---|
| 01 | GPT-6.3 Astra | revised |
| 02 | GPT-6.2 Sol | original |
| 03 | GPT-6.3 Astra | original |
| 04 | GPT-6.2 Sol | revised |
| 05 | GPT-6.2 Sol | revised |
| 06 | GPT-6.3 Astra | original |
| 07 | GPT-6.2 Sol | original |
| 08 | GPT-6.3 Astra | revised |

Grade the filters independently on 257 repetitions of all byte values, match each ABI and check kernel outputs against an independent C caller. Invalid line counts fail the packet. Require first-pass parity or better on each model, and lower visible tokens per correct result for each model on each tokenizer before adopting the revised skill. Otherwise retain the original. This tests instruction use for one packet. It cannot separate syntax from prompting, measure discovery or establish generality. Retire the task. This has a different brief and procedure from the first check. Do not pool the studies.

## Results

[Protocol frozen at 90636b7](https://github.com/micksoudant/rillasm/commit/90636b7) · [Responses](answers.json) · [Per-author grading](results.json)

All eight authors passed all four tasks on the first attempt. Two authors per model used each guide. Every response within an arm had the same token count. Both models gave these per-author results.

| Guide | Skill | Prompt including skill | Source | Visible per correct result |
|---|---:|---:|---:|---:|
| Original | 147 / 147 | 269 / 268 | 51 / 51 | 80 / 79.75 |
| Revised | 121 / 120 | 243 / 241 | 37 / 37 | 70 / 69.5 |

Pairs are o200k_base / cl100k_base. The revised guide met the pilot rule. Keep it as the checkout skill. The response used 27.5% fewer o200k tokens and the whole exchange used 12.5% fewer. The identical brief alone costs 123 o200k tokens. With that brief fixed, a target of 32 total tokens per packet is out of reach even if the answer and teaching were free. A different interaction protocol could change the budget.

Run `python3 -B bench/author/transfer/check.py` from the repository root with GCC, Node, js-tiktoken 1.0.21 and an executable temporary directory. The script replays each saved response under the current compiler. Inspect the raw responses for the grouped spelling and absence of extraneous material. All authors used shifts or masks and comparisons on the filters. This check does not establish how agents use division. The [first trial](../README.md) separately records the loss and later replay.
