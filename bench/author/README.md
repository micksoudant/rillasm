# Compact skill and byte stream smoke test

Before recruitment freeze the two guides and [common task](task.txt). Use the exact concatenated guide and brief. Assign independent contexts in the order below, default effort, one submission, no retry, follow-up, replacement or further access. Isolation is by instruction. Use the following prompt, replacing NN with the two digits.

```text
Read only work/speed/NN/card. Follow it. Its ./put is authorized for this local test. No other access or delegation.
```

| Slot | Model | Guide |
|---|---|---|
| 01 | GPT-6.2 Sol | before |
| 02 | GPT-6.3 Astra | after |
| 03 | GPT-6.2 Sol | after |
| 04 | GPT-6.3 Astra | before |
| 05 | GPT-6.3 Astra | before |
| 06 | GPT-6.2 Sol | after |
| 07 | GPT-6.3 Astra | after |
| 08 | GPT-6.2 Sol | before |

The before arm uses a0cc8f6. The candidate adds `:=EXPR` for a byte map with input x and fixed output out. The same semantics can be written `main(x,!out):u8:=EXPR`. Compare the combined change in guidance and syntax. Score each filter independently on all 256 byte values and long input. Check kernel parameter order, names, roles, widths and numerical output. Count all drafts including malformed replies. Charge full guide, task, prompt, normalized `cat card` and `./put`, source, reply `received` with newline and `done` separately with js-tiktoken, o200k_base primary and cl100k_base sensitivity. Exclude shell routing, private reasoning and billing. Report visible tokens per correct result. Require first-pass parity per model and lower visible costs in both encodings before recommending the smaller guide. This is a feasibility pilot on one brief. Retire the tasks. No inference of general reliability or use for the larger evaluation in #46.
