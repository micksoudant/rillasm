# Final instruction holdout

The [uniform suffix trial](../uniform/README.md) exposed mistakes when declarations appeared inside explanations. Test a [short fenced guide](skill.md) against the original [base](../base.md) and accepted [short](../followup/short.md) guides. Teach one form capable of expressing all tested interfaces. Keep grouped syntax in the language and full documentation. Change no grammar, arithmetic or diagnostics. This comparison varies both example selection and layout.

Freeze the [brief](task.txt) before recruitment. Use the same two messages as the [eight-task trial](../ready/README.md) with its setup and assignment prefix. Order is GPT-6.3 Astra examples, GPT-6.2 Sol base, Astra short, Sol examples, Astra base and Sol short. One fresh session per slot. Require ten raw lines in order. Grade each line on the unmodified pinned baseline. Verify exact interfaces including unused parameters, native outputs, zero lengths, overflow, threshold equality and stream boundaries. Compare equivalent examples against typed operations, headers and four assembly targets. Charge both messages and responses. No tools, repairs, follow-ups or replacements. Report cost with and without setup on both encodings and keep failures.

Adopt examples only with 20/20 correct, fewer visible tokens per correct answer than both alternatives on each model and tokenizer with and without setup, and equivalent native emission for equivalent programs. Otherwise keep a perfect incumbent or return to base if short fails again. No additional tuning on this set. This ends this sequence. A small targeted holdout does not settle optimal syntax. The test does not require authors to edit a preexisting grouped declaration or discover CLI syntax.

## Selection

[Protocol frozen at 970db12](https://github.com/micksoudant/rillasm/commit/970db12) · [Raw acknowledgements and answers](answers.json) · [Grading](results.json) · [Installed guide](../../../../skills/rillasm/SKILL.md)

All six authors passed all ten tasks. Each row gives the cost for one author. The counts were the same for GPT-6.3 Astra and GPT-6.2 Sol. Pairs are o200k_base / cl100k_base.

| Guide | Skill only | Source only | Total without setup | Total with setup | Per correct line with setup |
|---|---:|---:|---:|---:|---:|
| Base | 140 / 139 | 116 / 115 | 481 / 478 | 499 / 497 | 49.9 / 49.7 |
| Short | 112 / 110 | 116 / 115 | 453 / 449 | 471 / 468 | 47.1 / 46.8 |
| Examples | 103 / 102 | 116 / 115 | 444 / 441 | 462 / 460 | 46.2 / 46.0 |

The examples guide saved 37 tokens per session versus base, about 26% of the guide or 7.4% of this exchange. It saved 9 / 8 tokens over short. All answers used the same declarations, with extra trailing spaces in slot 6. The saving comes entirely from the guide. The guide was paid once per ten tasks. Setup includes the initial request and acknowledgement. Each prompt includes the instruction prefix, complete guide and assignment. There were no author tools or repairs. Counts exclude internal reasoning, platform context, message wrappers and grading. They are not a billing estimate.

Install the examples guide. Its first three examples are library declarations. The last two are separate stream programs, each declaring main. The reference manual still covers grouped u32 declarations. Output volume may increase when the author could use that shorthand. These ten independent tasks include edits and a mix of argument orders. The experiment does not cover maintaining a project over many turns or measure timed execution.

## Verification

Run the following with the [grader prerequisites](../README.md) and aarch64-linux-gnu-gcc. Use the measurement revision when comparing a future compiler.

```sh
python3 -B bench/author/width/examples/check.py | cmp - bench/author/width/examples/results.json
python3 -B bench/author/width/examples/verify.py
```

[check.py](check.py) compares argument order, types, names, roles and results with independent values, using ecdd144. [verify.py](verify.py) checks all 60 submitted declarations against one another and compares checkout assembly with the archived compiler on portable, x86-64, AVX2 and AArch64. Matching text is reused only after equality checks. The compilation and grading steps are separate from authoring.
