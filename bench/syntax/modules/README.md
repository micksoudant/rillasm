# Blind two-file transfer protocol

Precommitment under ADR-0045. Test whether compact control flow transfers to an unfamiliar streaming CLI with a real import. Each fresh author writes the entry point and edits an exported helper with a deliberately unusual argument order. The task combines creation and repair. It cannot isolate their individual costs.

## Assignment and access

Compare ordinary 1.1 with existing ASCII `agent/dense.py` on the same backend. Three blocks each contain one fresh GPT-6.3 Astra and one fresh GPT-6.2 Sol author per form. Shuffle within blocks using seed 7411. Lock assignments, scripts, cards, prompt hashes, cases, oracle outputs, reference assembly digests and control results in [freeze.json](freeze.json) before recruitment. No crossover or replacement after observing responses. Use the same effort setting across arms. Record deviations separately.

Start from the workspace root with no inherited conversation. Substitute the two-digit slot in this exact instruction.

```text
Read only work/decision/run/NN/card. Follow it. No other access or delegation.
```

Only `cat work/decision/run/NN/card` and `cd work/decision/run/NN && ./put` with a quoted heredoc are allowed. The final reply is `done`. Each card has the same task and one equivalent example plus the editable helper. No external documentation or solutions. Isolation relies on instructions. Use trusted drafts only, as the harness builds and executes programs. Each `log.json` retains both files, the separator line and the public response for each submission. Retry once following public failure only. Feedback reports the first build error or failed public case on x86-64. Hidden cases never guide retries.

## Grading

Replay **every** submission on native x86-64 and AArch64 under QEMU. Require compilation, preserved module interface, correct stdout including LF, zero exit and empty stderr on both targets. Run three public and 30 hidden inputs including plateaus, record delimiters, chunk edges and seeded long streams. A separate Python oracle splits records and zips shifted slices. Repeat with the dependency replaced by a function that encodes the three bytes as a big-endian word. This catches bypasses and argument swaps. Check successful sources manually for constant space, actual `chunks(61)`, genuine calls and adherence to the task. Record any disqualification separately and withhold promotion on discrepancies.

The reference forms must agree byte for byte in emitted assembly on each target. Four compiling mutants must fail hidden cases on both targets for resetting at chunk edges, strict comparison, swapped arguments or a wrong delimiter. An inlined predicate with a dummy call must fail the dependency probe. Execution checks functional behavior. These trials measure neither native ARM speed nor general ABI coverage.

## Outcomes and costs

Compare first and last submission correctness by model and form, then summed visible tokens per final success. Charge failed attempts to the arm. Missing submissions count as failures. Zero successes leaves cost per success undefined. Report raw counts and treat any savings with lower success as inconclusive. With only three authors per cell on one task, even a clean sweep is exploratory and cannot justify replacing 1.1.

Use js-tiktoken with o200k_base and cl100k_base. Count each exact prompt, card, normalized `cat card`, each normalized `./put`, each submitted payload including the separator, each public response and a nominal `done` separately. Report final payload cost separately. Prompt, card, read command and closing are fixed charges even for absent authors. These proxies exclude shell routing, heredoc wrappers, tool metadata, private reasoning and unsubmitted edits. They do not measure billed tokens.

## Reproduction

Run from the repository root with Python 3.11+, host and AArch64 toolchains, qemu-aarch64, Node and js-tiktoken available. Configure PATH, writable TMPDIR and NODE_PATH first. Use a fresh scratch directory. Keep evaluator files outside author directories.

```sh
study=bench/syntax/modules/study.py
scratch=$(mktemp -d)
run="$PWD/../../work/decision/run"
python3 -B "$study" freeze > "$scratch/manifest.json"
cmp "$scratch/manifest.json" bench/syntax/modules/freeze.json
python3 -B "$study" prepare "$run"
# After all authors finish
python3 -B "$study" collect "$run" > "$scratch/answers.json"
python3 -B "$study" replay "$scratch/answers.json" > "$scratch/scores.json"
python3 -B "$study" metrics "$scratch/answers.json" "$scratch/scores.json" > "$scratch/metrics.json"
```

Preparation refuses to overwrite an existing author directory. For archived submissions, begin at replay using the archived answers.
