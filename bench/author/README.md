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

## First result

[Preregistration](https://github.com/micksoudant/rillasm/commit/e60439b) · [Drafts](drafts/) · [Results](pilot.json)

Before scored 16/16, after 13/16. Slots 02, 06 and 07 used `x*16+x/16`, a valid arithmetic idea with unsupported division. The 114-token guide failed the preregistered parity condition. On o200k, Astra went from 758/8 to 662/6 visible tokens per correct result and Sol from 758/8 to 663/7. Both arms include the entire source. On cl100k the respective numerators were 758 and 664 per model.

One protocol deviation occurred. Slot 01 asked whether the local submission tool was authorized. The coordinator reconfirmed that permission before submission, with no task or language hints. This violates the no-follow-up rule. The normalized costs exclude that exchange. Excluding slot 01 leaves 12/12 for the control with the same per-result cost. Treat the results as exploratory. The failure on Astra is independent of that deviation.

Reproduce with `python3 -B bench/author/check.py` from this experiment's commit, with js-tiktoken, GCC and Git history available. The control is extracted from a0cc8f6. The candidate always uses the checkout's compiler. Each byte table is repeated 257 times. Kernel signatures and a separate C caller check both library operations. Keep subsequent compiler replays separate from first-pass results.

[20eda46](https://github.com/micksoudant/rillasm/commit/20eda46) pins the first candidate. [Replaying the same drafts](replay.json) after adding literal division at 90636b7 passed 32/32 including the three earlier failures. This is a compiler repair. The original first-pass result stands. See the [separate follow-up](transfer/README.md).
