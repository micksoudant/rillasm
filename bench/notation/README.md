# Which notation should agents write?

[ADR-0045](../../docs/adr/0045-notation.md) · [Roadmap](../../docs/ROADMAP-1.2.md) · [Fresh-agent comparison](https://github.com/micksoudant/rillasm/issues/52)

The Python-shaped language is the compatibility control. It has no preference in the experiment. Two questions matter. Which notation lets an agent express the same work cheaply? Which can a fresh agent learn, generate and change correctly across a whole project? This screen answers part of the first question.

## Six kernels, eleven spellings

The [probe](probe.py) translates fixed examples for unsigned 32-bit rotate, threshold count, maximum, mixing bits, selection and variable shift. All use the [archived kernels](../lanes/inputs.json). The examples below show only selection. The two token counts cover the **whole six-function module** with a final newline, using js-tiktoken 1.0.21. See [all spellings and per-line counts](result.json).

| Family | Select b if a ≤ k, otherwise shift a right by k | o200k | cl100k |
|---|---|---:|---:|
| Ordinary 1.1 | `def choose(o,a,b,k:u32):store(o,b if a<=k else a>>k)` | 93 | 94 |
| Brace block | `fn choose(o,a,b,k:u32){o=a<=k?b:a>>k}` | 85 | 86 |
| Dense 1.x experiment | `choose o a b k:u32:=b if a<=k else a>>k` | 74 | 75 |
| Equation | `choose(a,b,k:u32):=a<=k?b:a>>k` | 71 | 72 |
| S-expression | `(map choose (a b k:u32) (if (<= a k) b (>> a k)))` | 97 | 99 |
| Postfix | `choose a b k:u32 := a k <= b a k >> ?` | 66 | 68 |

The first table varies multiple conventions together. For a more targeted comparison, hold the [grouped declaration](../../agent/README.md#lane-spelling-experiments) constant. Letters a and b are input arrays, k is a scalar. The declarations preserve operand order even if the body stops using b. The operator `:=` maps to output o, while `=` adds the results across lanes. This restricted namespace is a real cost. It cannot encode arbitrary names or layouts.

| Same declaration | Selection | o200k | cl100k |
|---|---|---:|---:|
| Ordinary expression | `choose abk:=b if a<=k else a>>k` | 61 | 60 |
| C-style conditional | `choose abk:=a<=k?b:a>>k` | 58 | 57 |
| Spreadsheet-style conditional | `choose abk:=if(a<=k,b,a>>k)` | 59 | 58 |
| Parenthesized prefix | `choose abk:=(if (<= a k) b (>> a k))` | 77 | 77 |
| Postfix | `choose abk:=a k <= b a k >> ?` | 57 | 57 |

Changing the declarations and map/sum conventions saved 32 o200k tokens with the original expressions. Changing those expressions to postfix saved four more. Only two of six kernels use conditionals. Token boundaries matter. Isolated postfix expressions total 38 o200k tokens against 32 for ternary. Joining expressions to their headers and terminating lines reverses that order. A token count for an isolated symbol cannot predict the cost of the module.

The earlier [inferred declaration](../lanes/README.md) was even shorter but could drop an unused argument during a repair. Keep that failure as a negative control. No notation wins on these measurements. The examples exclude onboarding, diagnostics, author choices and retries.

## Mechanical verification

The fixture translators handle only the written subset, including a single outer ternary. Brace and equation forms reuse infix parsing for the shown operations. They are neither complete language parsers nor a way to load untrusted input. The probe requires the same normalized syntax tree, type checking, C header and assembly bytes within each target route. It builds and tests the one shared binary per route with the [independent C caller](../lanes/check.c). Each completed 18,576 calls including wraparound, tails, sentinels and non-vector-aligned starts. Routes are baseline x86-64, host portable, emulated Linux AArch64, GCC AVX2 and direct AVX2. This tests 92,880 calls across five binaries. No agent or speed result follows.

Start at the repository root with the [lane test prerequisites](../lanes/README.md), Node with js-tiktoken, GCC 16.2.1, the AArch64 cross compiler 16.2.0 and QEMU. Set scratch to a fresh absolute directory. Compiler version and host can affect assembly hashes.

```sh
python3 -B bench/notation/probe.py > "$scratch/notation.json"
cmp "$scratch/notation.json" bench/notation/result.json
python3 -B tools/check_evidence.py
```

## Design for the first blind comparison

[Issue 46](https://github.com/micksoudant/rillasm/issues/46) must freeze the implementation, prompts, independent oracles, groups and stopping rules before recruitment. [Issue 52](https://github.com/micksoudant/rillasm/issues/52) then measures actual use. This page proposes the design.

1. **Test transfer from prior knowledge.** Randomize fresh GPT-6.3 Astra and GPT-6.2 Sol contexts to one notation each. Keep names and descriptions neutral. Compare matched examples with matched rule coverage in separate arms. Do not show participants translations or any other syntax. Measure valid first drafts, correct results, and how often agents accidentally write constructs from another language. We cannot inspect or rank the models' training data. [Identifier-swap research](https://arxiv.org/abs/2305.15507) suggests familiar names with changed semantics deserve explicit tests.
2. **Change one variable at a time.** Compare full and compact declarations with the same expressions, then compare conditional and operand order with the same declarations. Include an ordinary 1.1 control, brace blocks, ternary, formula and postfix. Preserve identical operations, caller contracts and tool capabilities. Test a known-signature edit where the agent supplies just the expression. Charge for the supplied signature, revision and tool request. Measure new-file work separately.
3. **Test understanding through changes.** Use independent unseen task families. Include noncommutative operations, nested predicates, shifts and an argument that becomes unused. Require a second fresh agent to change a working program without its author's conversation. Include error localization, streams, control flow, imports, records and observable effects before considering a general-purpose default. Provide diagnostics in the authored notation. Never leak the common expansion to one arm alone.
4. **Select by correct work.** Include all instructions, examples, requests, source, tool replies, edits, failed and abandoned attempts. Divide by correct solutions. Report both tokenizers, model-specific results, actual usage if available, uncertainty across authors and tasks, first and final correctness, build time and runtime. A form that costs one fewer source token can lose on teaching or repairs. Preserve ABI and exact code generation for equivalent spellings. Test original answers against independent oracles. Require the [roadmap replication criteria](../../docs/ROADMAP-1.2.md#how-to-decide) before changing any default. An inconclusive result leaves 1.1 intact.
