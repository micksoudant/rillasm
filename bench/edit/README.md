# Fixed-interface edits with a new agent

Freeze this protocol, fixture texts, session order and success gates before the first assignment. The author sees no previous work. An orchestrator supplies the public interface and instructions. Measure the cost of changing computations, including a handoff, a second change with retained context and a repair. This study evaluates the protocol for editing existing functions. It does not measure new programs, open-ended bug diagnosis, source discovery or an entire project.

## Sessions

Use four fresh contexts, in order GPT-6.3 Astra full, GPT-6.2 Sol key, GPT-6.3 Astra key, GPT-6.2 Sol full. No replacements, author tools, hints or retries beyond the fixed repair. Use the same initial message as the [previous study](../author/width/ready/README.md), `Stand by for the user's next task. Do not use any tools. Reply READY.` with no final newline. Count both messages. Give each author three turns.

1. Concatenate [full](full.txt) or [key](key.txt) with [first](first.txt). The five headers are actual `./rill sig start.rk` output. This handoff excludes the previous bodies in both arms. Replace all five. Require exactly one target per requested function.
2. Send [second](second.txt) unmodified to that author. Test another five edits without repeating signatures. Both arms keep prior context. No new hints.
3. Send [third](third.txt) including `./rill sig one.rk` output, then the rejected line from [fault.rk](fault.rk) for full or [fault.txt](fault.txt) for key, its actual plain compiler diagnostic and one final instruction. Full gets `Return the complete declaration only.` and key gets `Return the expression only.` including a final LF. This syntax failure is injected in both arms. It is not a mistake by the agent. Evaluate one repair on the separate one-function file.

Use a file per full answer, check it against the previous version and require exactly the same ABI. Key answers use `rill edit` and name plus expression, switching to `--only quant` for the repair. No signature edits. Preserve original source in every case. A round fails if any target is missing, duplicated, invalid or behaviorally wrong. Compare against independent expected results for every function, including unused arguments, wrapping math, zeros, maxima, threshold equality, partial vectors and varying lengths. Require matching public headers and output. Compare typed operations and assembly of equivalent programs across portable, x86-64, AVX2 and AArch64. Different correct implementations may legitimately emit different instructions.

## Cost and decision

Charge all visible prompts and responses separately using js-tiktoken 1.0.21, o200k_base and cl100k_base. Also count host command text for signature queries, checks and edits, with a success receipt `ok` plus LF per accepted round for each arm. Include supplied headers, rejected lines and diagnostic output exactly once in the author messages. Record raw messages, costs by phase, both totals with and without host commands and receipts, and cost per correct edit. Host file operations, test harness, internal reasoning, billing and message wrappers are excluded. Compare equal file names and show the actual command arrays. Evaluate the bare repair separately. The experiment is small, so require key to pass every edit, no correctness regression on either model and lower total tokens per correct edit on each tokenizer and model both with and without host commands. Keep claims limited to observed edits. If key fails, keep the prototype experimental. Retire this packet after use.

## Results and limitations

All packets are retired. Each cell with two token counts uses o200k_base / cl100k_base. A rejected transaction contributes zero correct edits even when some lines are valid. No author received a second attempt. The host grades the next turn against the last valid file. Replays bill the host commands and receipts even though only the fixed repair includes an error in the author's prompt. Host commands exclude shell redirections and orchestration. Each key edit writes a file and the host supplies the success receipt from its exit status.

| Packet | Model | Full correct | Key correct | Full total | Key total |
|---|---|---:|---:|---:|---:|
| [Pilot](results.json) | Astra | 6/11 | 6/11¹ | 527 / 520 | 441 / 434 |
| Pilot | Sol | 1/11 | 1/11 | 541 / 533 | 469 / 461 |
| [Transfer](transfer/results.json) | Astra | 6/11² | 11/11 | 441 / 438 | 418 / 415 |
| Transfer | Sol | 11/11 | 11/11 | 508 / 505 | 418 / 415 |
| [Mixed](mixed/results.json) | Astra | 6/6 | 6/6 | 280 / 280 | 251 / 251 |
| Mixed | Sol | 6/6 | 6/6 | 282 / 282 | 251 / 251 |

1. The third pilot author received the full repair prompt in error. It returned a correct full declaration. The pilot failed its adoption criteria even before the repair. All first handoffs used `min`, unsupported by that parser. Sol also used declaration markers in expressions. The [pilot replies](answers.json) preserve those errors.
2. One Astra full response was unrelated to the assignment. Its private content is omitted and its 23/23 tokens are included. No handoff command was executed on that response. Do not compare the two unequal transfer totals for Astra or count this as a language error.

The [transfer brief](transfer/README.md) clarified plain names and automatic widening. It used the parser with unsigned extrema. Both key authors gave identical valid replies. Sol's full vs key response tokens were 155 vs 59 on both encodings. With all author messages, cost fell from 440/437 to 344/341. With commands and receipts it fell **17.7% / 17.8%**. The second turn and repair were complete on both models. In each, totals fell from 122/121 to 78/77 for the second batch and 109/108 to 96/95 for the repair. The injected error measures one specific fix. No causal inference between different briefs is warranted.

The [mixed replication](mixed/README.md) passed on both models. Six correct edits cost Astra 72 vs 32 reply tokens, Sol 74 vs 32. Both encodings gave 259→230 and 261→230 author tokens respectively. Each host cost 21 more. Removing the setup subtracts 18/19 from all totals without changing the order. The new form saved **10.4–11.0%** including the host. This small experiment supports edits when a host already knows the interface. It does not show a general advantage on arbitrary code. At least 219 of the 251 tokens were outside the submitted source. Even free replies would leave those costs unchanged under this protocol.

For a separate scripted retrieval on [the transfer file](transfer/start.rk), `./rill sig start.rk` cost 7 command + 56 result tokens. Adding `--only distance` cost 10 + 10 on both encodings. This assumes a known target and excludes the edit. The safe choice for a new interface remains a full declaration.

## Reproduce

Run `python3 -B bench/edit/check.py` with repository history, js-tiktoken 1.0.21 available to Node, GCC, an AVX2 Linux host and AArch64 GCC. [The grader](check.py) reconstructs the exact prompts and commands. It restores the pilot parser from `6ad0993` and checks every accepted file through its original header using the three independent C callers. It runs portable, baseline x86-64 and AVX2 code, then compares typed operations and assembly including AArch64 between accepted programs for the same task. Every comparable output matched. The JSON files retain the messages, charges by phase and tokens per correct edit. This verifies the recorded replies, without sampling new ones.
