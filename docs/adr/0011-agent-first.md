# ADR-0011 — Optimize for the agent first

Date 2026-12-17

Status Accepted

## Context

The project owner makes agent effectiveness the primary design objective. The programming language may diverge completely from conventional source code. [ADR-0002](0002-language.md) used familiar syntax and discouraged automatic name shortening. The first three blind reconstructions in [ADR-0009](0009-campaign.md) established feasibility on one task. They did not compare unfamiliar grammars or establish total cost.

## Decision

Design priority. **Human readability has zero weight in choosing the language an agent writes, reads, edits or exchanges.** This is a governing project rule. It supersedes the preference for editor-facing source, context-only compression and the readability objection to renaming in ADR-0002. No alphabet, syntax family or text representation is privileged. Preserve public symbols, compatibility and behavior. A familiar spelling earns its place only through agent performance. A compact spelling must earn it on the same tests.

First require correct behavior, stable ABI and efficient generated code. For a representation-only change, require identical assembly from the same program and target or investigate and measure any difference before promotion. Reject a speedup obtained by dropping validation or changing work. Preserve the existing portable and optimized paths.

Among qualifying candidates optimize **measured agent tokens per correct solution**. Sum tokens across all attempts, including failed ones, and divide by successful solutions. Include instructions, references loaded, source, tool traffic, diagnostics and repairs. Report first-try and final success, time, build latency, executable performance and memory separately. Report an incomplete count as a proxy with named omissions. Zero successes cannot win. Account for new projects, repeated edits, debugging and transfer to fresh agents. A smaller file alone cannot justify promotion.

### First controlled pilot

Compare current minified Python-shaped RillASM, dense ASCII and the same dense grammar with Han spellings. Separately isolate keyword substitution and identifier shortening on a fixed corpus. Use the existing o200k_base and cl100k_base tokenizers. Count complete programs. Include all eleven applications and report examples separately. Validate transformations, preserve literals and exported names and compare output assembly, including direct AVX2 kernels.

Freeze instructions, compiler, task inputs, reference solutions and scoring before fresh authors start. Use two fresh contexts per condition with the same three tasks, matched reference cards and at most two submissions per task. Keep validation hidden. Save failed drafts. Compare complete first and final submissions. Count the brief and assigned card once per context, all submitted drafts and returned compiler feedback in the pilot proxy. Report source-only counts separately. Include the task input in the cost for edits. This is a screening experiment, too small to establish superiority.

Keep the current default until a candidate has at least equal first-pass and final correctness, lower cost per correct solution and equivalent assembly or verified runtime on held-out tasks. A pilot win warrants independent replication with additional tasks, models, editing sessions and full cost telemetry before changing the default. Keep results for regressions and losing candidates. The goal is dense information that models can use reliably.

## Alternatives

Counting characters, bytes, isolated glyphs or final source alone ignores tokenizer boundaries and failed attempts. A custom tokenizer could create attractive counts for a vocabulary a deployed model cannot emit. A postprocessor can reduce storage or later context without reducing the cost of the agent's initial draft. Evaluate direct authoring and mechanical compression separately.

## Evidence

At `8a59e24` the [ledger](../LEDGER.md) records 14,102 authored and 13,083 compact o200k_base tokens across the eleven applications. The two original demos saved 332 authored tokens while all three reference documents grew by 685. These are separate quantities. The first controlled comparison follows this precommitment.

## Consequences

Apply this rule to syntax, typed operations, the compiler interface, skill, future MCP tools and performance studies. This changes selection criteria immediately. It leaves 0.2.1 source and the 0.3 delivery queue intact. New experiments can live beside the frozen compiler until the evidence supports migration.

### 2026-12-17 — Relevance to 1.0

Linked the alternative route into [the 1.0 proposal](0010-road-to-1-0.md). Early prototypes showed that structural compression warrants a direct authoring trial. Isolated character substitution remains a control. Evaluate a change to the default grammar separately from accepting a compressor for tool traffic. The owner's 100× performance and token targets are independent research objectives. No universal ratio follows from a finite suite.

### 2026-12-17 — Compare three surfaces and retain dense ASCII for further study

Built [the experimental front end](../../agent/README.md) beside the frozen compiler. The dense grammars share brace blocks, iteration, increments and call aliases. Direct authoring works for both. The corpus test verifies normalized syntax and compares exact assembly for six forms on 21 program and target pairs. The independent character research and review suggested explicit controls for one-token words, identifier collisions, multibyte diagnostics and instructions. The [experiment](../../bench/density/README.md) separates character substitution, structural compression, shortened names and direct generation.

The [ledger](../LEDGER.md) records 11,087 o200k_base tokens with short ASCII names across eleven apps against 13,083 using existing compact syntax. The Han version took 11,266. The apparent source advantage narrowed to 5.0% for ASCII and 4.2% for Han when scoring the assigned material and replies. All 18 first drafts passed 45 hidden cases apiece, with one assembly hash for each task. An independent post-trial check also streamed 380,368,697 bytes of 0xff through each A program and verified the wrapping result 46,115,877,899. Keep that separate from the frozen inputs.

Retain the familiar interface as the control. Dense ASCII is the leading experimental representation, with a small margin over this Han dictionary. Neither has sufficient evidence for default adoption. No second compiler attempt was needed, so error recovery remains untested. The next comparison needs longer edits, different models, typed data, unfamiliar tasks and complete telemetry. Do not extrapolate these 18 submissions to all agents or character sets.

A post-trial reviewer reproduced source overwrite with implicit a.out, call aliases conflicting with declarations, a typed store that cannot use shorthand and a local colliding with an uppercase constant. Protected explicit, implicit and hardlinked input files, reserved the exact six call names, normalized call spacing, kept typed declarations and excluded constants and callees from name shortening. Kept the trial hashes and a replay patch. All 42 tests passed. Repeating the corpus analysis after hardening reproduced the same report.

### 2026-12-17 — Readability policy updated

The [successor decision](0040-readable-source.md) supersedes the zero weight for human readability. Historical results and the agent effectiveness tests still stand.

### 2026-12-17 — Agent priority clarified

The [current design rule](0042-agent-priority.md) supersedes ADR-0040. Prioritize agent correctness and total token efficiency, with human readability only as a tie-breaker. Retain the original experiments and evidence.
