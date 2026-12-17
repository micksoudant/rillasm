# ADR-0053 — Measure basic 2.0 optimization opportunities separately

Date 2026-12-17

Status Accepted

## Context

The owner set a tenfold stretch target for token efficiency, agent performance, build time and execution. Treat each as a separate question with measurements against a0cc8f6. Work relates to #46, #47 and #48.

## Decision

Freeze a [small authoring comparison](../../bench/author/README.md) before recruitment. Test the fixed byte stream interface as a leading map marker. Separately test direct byte emission, amortizing startup over independent commands and invariant reductions. Keep the 2.0 baseline available as a control.

## Alternatives

Further punctuation removal alone cannot remove the expression. Reusing compiled results can hide compilation costs. Test genuinely changed inputs and measure cold process startup. A faster kernel can leave end-to-end time dominated by I/O.

## Evidence

The [ledger](../LEDGER.md#compact-streams-and-direct-emission) includes independent expected outputs, target labels, raw timing, spread, failures and follow-up checks.

## Consequences

The pilot cannot establish reliability on new task families. The wider evaluation stays open. Do not equate any single favorable ratio with overall performance.

### 2026-12-17 · First implementation and pilot

Implement `:=EXPR` with an implicit byte input x and output out. The [first pilot](../../bench/author/README.md) lost first-pass parity, 13/16 versus 16/16. Retain the candidate guide for testing only. Three drafts used unsupported integer division. One control author required a permission clarification. Retain that deviation and keep all drafts. Freeze this implementation for replay before investigating division.

The direct AVX2 backend now evaluates a [constant term](../../bench/invariant/README.md) once per unsigned reduction. For eligible standalone byte maps use direct SSE2 with checked register allocation, stack-free code and a Linux x86-64 read/write driver. Fall back to the portable path for unsupported operations. Batch mode amortizes CLI startup across independent file jobs. It cannot run programs. Test guard pages, numerical equivalence, partial blocks, I/O errors, batch failures and ABI checks. Fresh timing and further authoring evidence remain pending.

### 2026-12-17 · Resolve the missing operation

Add unsigned integer division and remainder by positive literals. This is general enough for quantization, extraction and bit splitting. Reject dynamic or zero divisors to keep lane expressions total and without traps. Lower powers of two to shifts or masks. Use GCC for other divisors. Test boundary divisors, masked high bits, ABI and fallback. Keep the original [failed pilot](../../bench/author/pilot.json) at 20eda46 separate from a compiler replay. Freeze a [new, text-only comparison](../../bench/author/transfer/README.md) using the same updated compiler in both arms before recruitment.

### 2026-12-17 · Adopt the revised candidate

The [independent follow-up](../../bench/author/transfer/README.md) met the stopping rule. Keep the 121-token o200k guide and leading map syntax. Both models produced 8/8 correct answers per arm on a single shared brief, using 70 versus 80 visible tokens per correct answer. The separate replay restored all three previously unrecognized expressions. The follow-up did not use division. The two demos now use 33 instead of 49 source tokens, with unchanged library source. The original task by itself costs 123 tokens on the follow-up, above the 32-token target for a whole exchange. New work must address task representation and context reuse to test that target fairly.

Accept direct SSE2 for supported standalone streams on Linux x86-64 and preserve explicit GCC selection. GNU as and ld build stripped, position-independent executables. The [runtime probe](../../bench/speed/README.md) saw 1.76× and 1.89× for large streams. Sharing a process over 16 changed builds improved total time 14.93× versus the original command, including startup. Individual builds improved 2.17–2.37× and independent checks regressed 2.5%. The version command alone took longer than the 9 ms single-build budget. Use [batch](../LANGUAGE.md#batch-compilation) when multiple commands are available. An invariant reduction measured 514.8× at 65,536 terms. The load-dependent control retained identical assembly and showed no corresponding advantage. None of these measurements establishes a universal ratio.

Independent reviewers checked the language, compiler, queue, trial limitations and ledger. All 24 tests passed, including 38,988 vector calls against guarded byte arrays. Both earlier numerical suites reproduced exactly. The operator matrix covers its original fourteen operators. The new division tests are separate. Keep the broader evaluation open for held-out applications, repeated edits, single-process startup, I/O costs and optimized peers.
