# ADR-0027 — Measure successive edits under a fixed caller

Date 2026-12-17

Status Accepted

## Context

The [ten-task study](0019-ten-tasks.md) produced no failed drafts. The [graphics trial](0024-rebuild.md) needed a manual correction after review. [Issue 33](https://github.com/micksoudant/rillasm/issues/33) asks what an agent spends recovering from diagnostics and revising behavior on the same code. The comparison remains under the [base language gate](0015-syntax-gate.md).

## Decision

Freeze [the protocol](../../bench/repair/README.md) on compiler 5909303. Assign fifteen fresh authors to five representations in equal groups. Supply one real type error, require its repair, then expose a second requirement with a failing public execution from the saved draft. Keep callers, expected behavior, test counts and eight-edit budget fixed. Charge attempts, material and feedback per fully correct two-stage solution. Compare build, edit and execution costs separately. Keep the candidate grammars experimental under [ADR-0011](0011-agent-first.md).

## Alternatives

Waiting for accidental compile failures did not produce enough information in the previous trial. Sending both tasks together lets an author bypass the second feedback step. Reusing the earlier flag generator would let a function infer every flag from the index. Supply independent bytes and inspect all three output fields. Cold Go dependencies would obscure the effect of code changes. Use unique source comments to distinguish main package builds while retaining the user's warm toolchain.

## Evidence

Independent queue and language review found the positional shortcut and erased C signature. Check the nominal layout and typed function header. The implementation reviewer detected a Python module search collision and verified that clearing carry at exactly 255 passed public examples but failed hidden checks. The [controls](../../bench/repair/freeze.json) check all three RillASM spellings on both targets and the two native peers. The dry run covered a failed patch, successful edit, second-stage public failure and a fresh compiler error. The second brief counts even in the sensitivity analysis excluding responses.

## Consequences

The experiment measures repair of supplied defects on one task, with an incomplete cost proxy. It cannot estimate a model's natural error rate. A fixed caller also contributes to execution time. Preserve failures and cross-target checks. Record the results before deciding which grammar to carry toward a release candidate.

### 2026-12-17 — #33 results

Collected after afbfe71. All 15 fresh authors passed on their first edit at each stage. The [ledger](../LEDGER.md) reports both timing runs and the limits of the proxy. The independent reviewer reconstructed 56 replacements and checked the two flag fields, mutation, arithmetic width and carry behavior of all 30 functions. Stage one had one exact text per form. Stage two had 14 distinct texts and six different expanded RillASM syntax trees across nine RillASM authors. Each chain shares a starter and the same model family. The 1,344 replay checks include 504 emulated checks. Only the controls require assembly identity, since authors may choose different algorithms.

The independent recorder checked the visible costs and timing summaries. Rebuilt the frozen controls and recomputed the counts byte for byte. Extend the [offline audit](../../tools/check_evidence.py) to check packet identity, edit reconstruction, score and timing provenance, sample dispersion and both cost summaries. Keep the two separate timing runs. On unchanged rebuilds plain took 5.1% and 6.6% longer than Go. The harness forces linking on all builds, leaves Go's main object reusable only for unchanged builds and disables RillASM's optional assembly cache. Changed builds favored plain both times. Keep cached work as a separate experiment.

ASCII saved 16 visible o200k_base tokens per correct chain over plain. The ASCII edits alone averaged 96 tokens versus Rust's 113, but the complete proxy cost 735 versus Rust's 705 and Go's 653.33. Removing responses preserved the ordering. Han saved just 2.33 tokens over plain on the full proxy. The 25% cost ambition and 100× goals are unmet. Retain the current default for compatibility and recheck all current applications before choosing the 0.5 baseline.
