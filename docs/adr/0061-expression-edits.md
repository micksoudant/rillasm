# ADR-0061 — Measure compiler-checked expression edits

Date 2026-12-17

Status Accepted

## Context

The owner renewed the agent-efficiency and native performance objective. The previous [guide experiment](0060-example-guide.md) saved setup tokens. Repeated signatures dominated many longer edits. Address #46, #48 and #50 without altering program grammar.

## Decision

Freeze a [fresh author comparison](../../bench/edit/README.md) for a handoff, five follow-on changes and a separate repair. Test a prefix query, target-keyed expression changes and an explicit host-selected target. Validate the original and the reconstructed programs and their interfaces, emit a separate source file only on success and report locations relative to the submitted patch. Keep machine syntax and CLI command syntax distinct.

## Alternatives

Numbered slots and position-only patches are sensitive to reordering. Full declarations can change a signature and repeat tokens. Bare bodies suit a single target known to the host. A keyed edit needs the name but supports multiple targets and order-independent application. A whitespace separator keeps comparisons like `x==0` unambiguous. Reusing the checked parser avoids maintaining a second expression grammar.

## Evidence

An independent reviewer counted 105/104 tokens for eight prior full lines and 36/35 for names and expressions. This excludes the handoff and checks. The [previous scripted comparison](../../bench/protocol/README.md) was sensitive to errors. The dated entries below record the subsequent author and safety results.

## Consequences

The adoption gates cover path aliases, line endings, failed transactions, batch isolation, correctness and emitted code before adoption. Passing validation cannot guarantee the intended behavior. The caller must pin a trusted base revision and independently check output.

## 2026-12-17 pilot and next test

All four initial handoffs failed. Every author used `min`, and both Sol authors repeated dollar signs in expressions. One also wrote explicit arrows. I mistakenly delivered the full repair to the third author. Preserve the [actual responses](../../bench/edit/answers.json), count the delivered prompts and exclude this pilot from adoption evidence. Keep the tool experimental. Freeze the [second packet](../../bench/edit/transfer/README.md) before trying a more explicit guide and native unsigned extrema on fresh tasks. No changes to the pilot or replacement sessions.

## 2026-12-17 transfer and replication

Both keyed authors delivered all 11 edits. Sol also delivered all full declarations. The first Astra control handoff received an unrelated status response. Charge its 23/23 tokens and retain only counts for that response. Do not compare unlike denominators. Freeze one [balanced mixed handoff](../../bench/edit/mixed/README.md) before recruitment to cover grouped signatures and seek an intact comparison on both models. Retire all three packets after use.

## 2026-12-17 adoption

Accept `sig`, `edit` and `--only` with [separate edit instructions](../../skills/rillasm/EDIT.md). Keep the original creation guide unchanged. The balanced mixed replication passed 24/24 edits. Astra needed 280→251 tokens and Sol 282→251 including setup and commands on both encodings. In transfer, the paired second change and repair cost 231→174 / 229→172 on each model. These gains survive excluding host commands. The [full accounting](../../bench/edit/README.md) includes errors, protocol deviations and the incomplete control. Do not treat the incomplete control as a performance result.

A reviewer found the single-signature query saves 43 tokens on the five-function transfer file when the target is known. Implement it using the same flag as a single edit. The [CLI tests](../../tests/test_edits.py) cover reordered edits, aliases, failed writes, symlink parents, batch errors, mixed line endings, ABI stability and native execution. The caller chooses which targets must change. Use standalone files to avoid introducing persistent state. See the [ledger](../LEDGER.md) and [next experiments](../ROADMAP.md) for missing discovery, state recovery and generalization evidence.
