# ADR-0095 — Test six review tools against byte programs and a native application

Date 2026-12-20

Status Accepted

## Context

The [previous viewer](0094-visual-review.md) at ae9010c could explain one byte and compare two revisions. It lacked a review of a whole application, a reversible sequence of operations, buffer state, same-source simplification evidence, links to assembly and measured timing. The [plan](../../bench/app-review/PLAN.md) defines a check for each question. Readers should be able to inspect the evidence without an agent.

## Decision

Keep all six features opt-in. The [application explorer](../../bench/app-review/README.md) uses the application index for navigable static references. Associate native instructions with available source lines only after matching the two .text sections. Measure three array kernels separately, without running arbitrary applications. Keep real timing runs distinct from deterministic reports that reuse recorded samples.

Extend the [byte viewer](../../bench/byte-review/README.md) with reversible logical stepping and a small editable buffer. Reconstruct the input to the simplifier using the compiler's own parser and require the simplified tree to match the normal parse. Evaluate distinct trees with the Rust evaluator and reject any result disagreement across the entire byte domain. The [reader exercise](../../bench/byte-review/reader.py) scores assisted and source-only tasks locally. Leave the compiler, CLI, syntax, ABI and default builds unchanged.

## Alternatives

A live process debugger would require executing each program and providing target-specific instrumentation. Logical replay can demonstrate the result within the pure byte domain. Line metadata with different machine code risks attributing the wrong instructions. A static instruction count cannot replace timing, and a rule microbenchmark cannot replace frame profiling. Preserve unknowns. Keep these tools outside the default release while the human evidence is missing.

## Evidence

On the bundled game, compiler context queries confirmed paint → tick and render, and loadTest → fare, mend and strike. The normal and debug .text sections matched. Of 27,694 disassembled rows, 27,531 had an application line and 163 remained unattributed. On this build app/api.ra line 48 had 28 associated rows. Repeated generation with the recorded trial produced identical HTML. Review found false unresolved built-in types and line drift on Unicode separators in comments. Regressions cover both, plus rejection of changed native bytes.

The byte replay matched v2.1.0 ROT13 and energy programs at lengths 0, 1, 15, 16, 17, 31 and 32. The inversion example reduced two operators to one with identical results on all 256 inputs. Passing two deliberately different comparison tables through the guard identified byte 127. Browser checks exercised stepping, undo, empty input, an overflowing sum, a selected native line, an unavailable kernel mapping and timing samples. The reader pilot was tested with synthetic answers, including a skip. The [ledger](../LEDGER.md) and [raw timings](../../bench/app-review/trial.json) record the environment and limits.

## Consequences

These results demonstrate additional inspectable facts and functional correctness for the tested cases. Human accuracy, review time, agent cost, application speed and build improvements remain unproven. Native mapping covers Linux x86-64 .text and whole .ra lines only. The timing trial covers separately compiled array functions. Complete application snapshots can be large and expose private source if shared. Roll back the optional viewers together without changing generated programs. Require [independent readers](../review/README.md#next-human-review-trial) before promoting a comprehension claim.
