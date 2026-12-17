# Does shorter syntax need shorter teaching?

Preregistered pilot for [#48](https://github.com/micksoudant/rillasm/issues/48) under ADR-0050. Limit this comparison to the common wrapping u32 map and sum subset. The [archived compact skill](compact.md) and [ordinary control](ordinary.md) teach two matched examples, positional and unused arguments, a scalar between arrays, the output contract, operations, shifts, comparisons, checks and emission. The ordinary card is a purpose-built control. The shipped general skill and the long compact manual cover different jobs.

## Protocol before recruitment

The [runner](study.py) and [manifest](freeze.json) lock the two skills, teaching costs, assignments, card hashes, parsers at collection, caller hashes and matched reference binaries. The second version of each skill, called lite in the archive, keeps metadata, examples, the last command line and four core reminders. It removes detail about syntax and operators. This tests instruction removal separately from syntax. The compact file at collection has since been archived here, preserving the original prompts.

Use three blocks of four conditions per model, GPT-6.3 Astra and GPT-6.2 Sol with default effort. Rotate seven new tasks and shuffle assignments with seed 273. Exactly 24 fresh contexts, one arm each. The sole instruction uses the two assigned digits.

```text
Read only work/teaching/run/NN/card. Follow it. Its ./put is authorized for this local test. No other access or delegation.
```

Read the card and submit seven definitions to the local tool in one quoted heredoc. Permit one full resubmission on public failure only. No replacements, delegation, follow-up, extra feedback or task reuse. No hidden oracle feedback during collection. Isolation is by instruction. Use trusted submissions. Each card includes the whole skill as text, common brief and protocol. This tests use after loading, without measuring automatic discovery. No installation, peer or general language comparison. [#46](https://github.com/micksoudant/rillasm/issues/46) stays open for wider preregistration including repeated work.

The actual parsers feed the same signature checks, three public lanes and [independent C caller](../syntax/native.py). Match each function name, scalar, input position and output role. Charge invalid lines as failures even when a reference fills a hole to score valid siblings. Score every draft on baseline x86-64, direct AVX2 and QEMU AArch64. Each kernel gets 1,012 caller checks per route, including zero, vector tails, thresholds, wrap and output guards. Seven compiling mutants must fail on all routes. Dropping the unused input must fail signature checks.

## Accounting and stopping rule

Count whole skill, frontmatter including separator, loaded body, examples and prose separately with js-tiktoken, o200k_base primary and cl100k_base sensitivity. The body includes code fences. Independently counted sections need not sum to whole-file cost. The previous A pilot compared teaching cards, whereas this pilot measures repository skill-shaped documents. No claim about the minimum teachable length.

Report first and final correct kernels and perfect packets by model, then normalized visible protocol tokens per correct kernel. Include each full skill, prompt, normalized `cat card`, brief, protocol, each normalized `./put`, all drafts, feedback and nominal `done` separately. Include missing attempts as failures with fixed charges. Report any extra messages separately. Exclude shell routing, tool schema, private reasoning and unobserved billing. A cell with zero correct results cannot win.

Contrast compact versus ordinary full skills, then lite versus full within each syntax. A promising cost result requires equal or higher first and final kernel and perfect-packet counts per model, at least 10% lower o200k per correct on each model, positive cl100k savings, and positive lower endpoints of the central 95% independent whole-author resampling range (729 ordered pairs of three draws per arm with replacement, floor indices at .025 and .975 times 728). Missing intervals block promotion. No automatic changes to defaults regardless of result. Three authors per cell and repeated tasks give limited evidence about reliability. Retire this family after use.

## Results and replay

See [the full ledger](../../docs/LEDGER.md#kernel-teaching-cost), [drafts](answers.json) and [metrics](metrics.json). The paired whole guides used 150 → 136 o200k tokens and 152 → 137 cl100k tokens. Both example pairs saved 14 tokens. The prose alone differed by just one or two tokens. Full compact needed one retry on Sol and failed first-pass parity.

The [79-token short card](../../skills/rill-k/SHORT.md) exactly reproduces compact lite. Only its comparison against full compact passed all pilot criteria. It covers the grouped subset. The [current 128-token skill](../../skills/rill-k/SKILL.md) separately covers named arguments. Its mixed-width smoke test is a different task. Do not assign these u32 results to it.

From the repository root, run `python3 -B bench/teaching/replay.py` with Node, js-tiktoken and the [cross compilation prerequisites](../basics/README.md#reproduce). Replay uses the archived card and present parsers, verifies all card digests, regenerates counts and grades every attempt. For exact pre-recruitment file hashes, use commit [9caabe2](https://github.com/micksoudant/rillasm/commit/9caabe2) and run `python3 -B bench/teaching/study.py freeze` there. The collection used `prepare DIR` and `collect DIR` with fresh scratch directories. The frozen runner reads the skill from the checkout where it runs.
