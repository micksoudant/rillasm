# ADR-0024 — Rebuild Skylark from the packaged skill

Date 2026-12-17

Status Accepted

## Context

The [small-task trial](0019-ten-tasks.md) had no failed drafts. It left uncertainty about the cost of building and repairing a complete application with an unfamiliar toolchain. [Issue 29](https://github.com/micksoudant/rillasm/issues/29) requests fresh authors of our original interactive game with only the packaged language, skill and game specification. Keep the existing source and prior session out of their context.

## Decision

Prepare a clean package from Git, including the launcher and skill. Before freezing it, document widths for graphics, table lookups and buffers and clarify comparison, assignment and conversion rules in the application reference. These are existing semantics. Keep the one-page skill entry unchanged and charge references when loaded. Freeze the complete specification, protocol, oracle and scoring separately before authoring. Use the same materials for two fresh contexts. Require the actual graphical game with its callable renderer and input loop.

## Alternatives

A screenshot alone cannot establish gameplay, pause handling or correct scoring. Giving an existing implementation would test editing. Hiding available language documentation would test guessing. Run a reconstruction with on-demand references and preserve failures.

## Evidence

Independent review identified omitted operand widths in the skill. Checked against the primitive declarations and the scalar and loop checker. The skill validator passed and the documented game compiled and ran through the SDL dummy driver. The independent Python raster control and deterministic input driver will be checked against the existing game before collection.

## Consequences

The experiment measures transfer on one application and model family. Full model token usage is unavailable. Use counted material only and label it a proxy. New evidence cannot change the earlier pilot retroactively. A release decision still requires the separate compatibility and stability gates.

### 2026-12-17 — Freeze before authoring

Use the [clean eb2777f package](../../bench/rebuild/freeze.json), [protocol and scoring](../../bench/rebuild/README.md). Two independent contexts receive identical instructions, the public specification and on-demand skill references. Each has up to eight submissions. Keep every replacement and materialized source. End feedback on public success. Measure first and final correctness, the visible token proxy and timings for verified builds. Do not expose hidden results to authors. Retain all failures.

The [reference and negative controls](../../bench/rebuild/controls.json) passed before inviting authors. An independent renderer reproduced the pinned snapshot, 360 video frames, 1,200 benchmark frames and 672 interactive frames. Four further 84-frame scripts exercise both edges of the scoring interval. The screen substitute matched those five scripts on x86-64 and emulated ARM. The scorer caught ignored pause, both one-pixel scoring errors, a modified background pixel and an unknown variable. A dry run of the wrapper preserved an initial compile error and its successful edit. These controls are separate from authoring results.

### 2026-12-17 — #29 results

Both [fresh authors](../../bench/rebuild/answers.json) submitted one correct program. They saw neither the original source nor the earlier discussion by instruction. The hidden [replay](../../bench/rebuild/results.json) passed every native and emulated check. Manual review confirmed the common renderer, input order, 160 test presentations, cumulative pacing and timing boundaries. An explicit empty argument is handled differently from the original outside the agreed brief. Similar physics and HUD expressions and the same model family limit independence. There are no failed repairs to measure here.

Keep the optimized original as the demo. The [measurements](../../bench/rebuild/timing.json) show smaller source and linked text in both reconstructions with longer frame times and slower builds. Their background copies, terrain algorithms and glyph iteration differ. This comparison cannot attribute a performance difference to one of them. The progress ledger reports the costs and losses. The evidence checker verifies task materials, submitted edits, scoring, medians and dispersion. Exact replay requires the frozen package. Refresh the installed reference after checking for drift.

Both authors requested all three reference files. Open [issue 30](https://github.com/micksoudant/rillasm/issues/30) to evaluate a short first-choice graphics guide with optional full references. Repeat the same task and checks with fresh contexts. Treat that follow-up as a comparison on a known task.

### 2026-12-17 — #30 short reference follow-up

Freeze the [graphics route](../../bench/guide/README.md) as a separate experiment on the same game with two fresh contexts. Require first and final correctness for both, at least 25% less recorded cost per correct game on both tokenizers, and review of any performance regression over 5% against the previous author pair. All longer references remain available. Change no compiler code. The revised entry recommends the guide for games only. The staged [manifest](../../bench/guide/freeze.json) includes the altered command menu, skill, guide and protocol. Replay uses its own instruction text when counting tokens. Compare the two pairs in one shuffled session and repeat material regressions.

Independent review recommended retaining all longer references, checking the modified packet and counting edits including repeat reads. The short example rendered exactly 64,000 expected pixels. The staged skill passed validation. A dry trial exercised reference reads, a compiler error, a repeated reference read, showing the prior source and an edit. Freeze before receiving new drafts. Keep the candidate in the experiment until results warrant promotion.

### 2026-12-17 — #30 results and input regression

Reject the proposed graphics route. Both new authors loaded the guide, application and contract references, and one also loaded the language reference. The [recorded cost](../../bench/guide/metrics.json) fell by 3.17% and 3.13% per automated pass. The acceptance threshold was 25%. Retain the shipped game. Two matched runs showed longer builds and rendering times for the new pair, including the flawed draft. Different rendering implementations preclude a causal claim about the guide.

Manual review caught a missed input case. On frame 12 of test mode a pause must take effect. One draft set the key mask to zero. Preserve the automated results and add a [separate replay](../../bench/guide/README.md) with an independent pixel oracle on native x86-64 and emulated AArch64. The defective program gives the idle digest under live input on both machines. A single conditional assignment fixes the source under the same compiler. The original, earlier pair, other new author and manual repair passed all three added scripts. The repair also passed the full original suite. Count one fully correct new game from two attempts. Carry the live test into future game evaluations and keep manually assisted work separate.

The independent recorder reproduced the manifest, transcripts, scoring, costs and supplemental replay. The evidence checker now checks both studies, repeated builds, timing samples, input failure and repair. Keep the candidate only as experimental evidence. No compiler, installed guide or demo change follows from this result. A future study should measure repair on a different maintenance task.
