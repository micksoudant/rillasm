# How much does an expression-only edit save?

[Replay](check.py) · [Counts](result.json) · [Retired authoring packet](../author/transfer/README.md)

In one session the host assigns a number to each initial declaration. A request such as `4 min of data and amount` replaces its entire computation. The author replies `data<amount?data:amount`. The host keeps the last accepted declaration through its first `=`, appends the answer and verifies the result before updating that slot. This works for the fixed 2.0 signatures in this packet, including a leading `:=`. A signature change or a lost session needs a new full declaration.

The replay starts with the archived skill, brief and answer 01. The other arms use a shorter brief and copy the same answer. All arms retain history, pay for the guide once and receive one edit instruction followed by 12 numbered requests. Ordinary uses sentence requests and full lines. Terse shortens the initial brief and requests but still returns full lines. Body also drops the signature from each edit response. Every edit and repair is scripted. No new authoring trials were run. This measures the cost of the specified exchanges, with no evidence about comprehension, first-pass success or transfer.

## Results

Pairs give o200k_base / cl100k_base tokens. Each arm finishes four original tasks and twelve revisions. Each has two additional failed attempts. Totals include those attempts, feedback and retries.

| Arm | Visible total | Per correct result | If host hides check commands |
|---|---:|---:|---:|
| Ordinary | 845 / 841 | 52.81 / 52.56 | 611 / 607 |
| Terse | 733 / 728 | 45.81 / 45.50 | 499 / 494 |
| Body | 691 / 686 | 43.19 / 42.88 | 457 / 452 |

Shorter prompts account for 112 / 113 tokens saved. Expression-only answers save another 42 / 42 after paying three extra instruction tokens. One failed `x/0` attempt costs 35 / 34 tokens beyond a correct attempt, including the command and diagnostic. Two extra such errors would erase the gain over terse. Even the smallest total with commands hidden averages 28.56 / 28.25 tokens per correct result. These are deterministic counts on one sequence. The ordering, frequency of failure and mix of short byte filters and longer named declarations affect the result.

## Accounting and checks

Count the text of each message separately, including the initial skill concatenated with its task, all setup, submitted source or expressions, host check commands, actual check replies and any failed output comparison. The checker uses temporary files. Its commands appear as normalized `./rill check try.rk --against N.rk` log entries. Authors never run tools. Hiding those 18 entries removes 234 tokens in either encoding, with the same replies. Host-side reconstruction, file writes, ABI stubs, oracle code and grading commands are internal in every arm. Totals exclude message envelopes, private reasoning, context reprocessing and billing. Use `--trace` to print the exact message texts grouped by arm. The first field of each pair is a category for accounting.

The initial ABI comes from four independent stubs. Each subsequent check compares against the last accepted source. A valid but wrong `x>128` passes the compiler and fails on byte 128. The compiler rejects `x/0` with E_DIVISOR. The replay verifies that neither failure changes the slot. Compiled streams run on empty input and 257 repetitions of all bytes, crossing a 65,536-byte boundary. A ctypes caller invokes the portable assembly through a GCC shared library for lengths 0 through 18, checking Python reference values including unsigned wrap, unused outputs and four scalar values. Only trusted fixtures are executed.

From the repository root on Linux x86-64 with an executable temporary directory, Python 3, GCC, GNU binutils, Node and js-tiktoken 1.0.21 available, run

```sh
python3 -B bench/protocol/check.py | diff -u bench/protocol/result.json -
python3 -B bench/protocol/check.py --trace
```
