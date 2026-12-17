# Independent trial after separating setup from authoring

The previous test stopped after C because unrelated status messages invalidated both model comparisons. D was never issued. Freeze [eight new-to-authors tasks](task.txt) including those unissued tasks, with the [base](../base.md), [short](../followup/short.md) and [group](../followup/group.md) guides unchanged. Use six new sessions without conversation history. Each starts with the same task-free setup message, then one assignment regardless of the initial status. No further exchanges or replacements.

Setup message, no final newline

```text
Stand by for the user's next task. Do not use any tools. Reply READY.
```

Prefix the assignment with this line and one newline before the guide, then concatenate the guide and task verbatim.

```text
The user resumed work. No tools, files or delegation.
```

Order by slot is GPT-6.3 Astra base, GPT-6.2 Sol group, Astra short, Sol base, Astra group, Sol short. Require eight answers. Same [grading rules](../README.md) with additional checks for equality, XOR and wrapping. Include setup and acknowledgement costs. Also report the exchange without setup so unrelated status variation cannot determine a winner. Charge any non-task messages while keeping private text out of Git. Require perfect first-pass accuracy, a complete comparison on both models and lower visible tokens per correct line than baseline on each model and tokenizer with and without setup. Group must also beat short by that criterion to justify new grammar. Otherwise retain a passing short guide or keep the baseline. Verify exact typed operations, headers and assembly of equivalent forms. Include a separate scripted estimate of command and repair cost. The single brief oversamples typed kernels. Retire the brief after use.

## Results

[Plan frozen before recruitment](https://github.com/micksoudant/rillasm/commit/e5e1714) · [Raw answers](answers.json) · [Grades](results.json) · [Scripted repair](repair.json)

Each author responded READY and completed the same eight tasks. Pairs are o200k_base / cl100k_base.

| Arm | Author | Correct | Source | Exchange excluding setup | Including setup |
|---|---|---:|---:|---:|---:|
| Base | Each model | 8 | 88 / 88 | 417 / 416 | 435 / 435 |
| Short | Each model | 8 | 88 / 88 | 389 / 387 | 407 / 406 |
| Group | Astra | 8 | 63 / 63 | 364 / 362 | 382 / 381 |
| Group | Sol | 7 | 67 / 67 | 368 / 366 | 386 / 385 |

Select the short guide. It taught the existing language in 112 / 110 tokens and saved 28 / 29 per author. Identical replies imply identical source, public headers and machine code for base and short. Sol combined named parameters with the new slash in `equal($k,t):u8/u16=t==k`. That missed the accuracy requirement. All exercises used one attempt with no author tools or repair feedback.

Separately, [repair.py](repair.py) models a host showing one check command and its response per line. Eight successful checks add 72 tokens per author. For the failed Sol declaration the actual pinned diagnostic, scripted eight-token replacement and additional command add another 50 tokens, erasing the 21-token reply saving over short. This is a cost illustration. A model may require more or fewer retries.

Replay from the project root using the [same dependencies](../README.md).

```sh
python3 -B bench/author/width/ready/check.py
python3 -B bench/author/width/ready/repair.py
```
