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
