# ADR-0083 — Capture typed callbacks before arguments and design forward

Date 2026-12-18

Status Accepted

## Context

Alpha 8 defined argument order for direct calls. Native GCC could still return 21 for a callback on two successive reads where the intended result was 12. A callback can itself be reassigned during a read. Agents conserved correctness with local temporaries even when the compiler could do the work. The owner has also clarified priorities for [milestone 10](https://github.com/micksoudant/rillasm/milestone/10). Older programs may be migrated separately or rewritten. Issues #46–51 track the language experiments.

## Decision

Extend the binding metadata in `compiler/app.py` to carry a declared callback type through variables, aliases, grouping, indexing, record fields and pointer operations. Select the function before arguments, including a single argument with effects. Sequence the preceding argument values using typed temporaries in place, within the original lazy control flow. Leave pure calls alone. Document the [boundary](../APPLICATIONS.md#callback-selection-since-alpha-9) and ship the tested E guide. Update the CLI, launch cache test, standalone version test, README, experiments, ledger and roadmap for 2.0.0-alpha.9.

Design forward from new workloads. Optimize for correct agent output at low total token cost, efficient code and fast builds on Linux x86-64 first. The [project rules](../../AGENTS.md) allow breaking a prior alpha contract when supported by evidence. Cross-target comparisons can expose incorrect results, but broader portability, legacy compatibility, old game behavior and migration work do not decide the next release. Record altered semantics and affected scope. Preserve the old evidence and compare versions on equivalent requested behavior.

## Alternatives

Keeping explicit temporaries costs source tokens. Changing the compiler alone left agents paying that cost. Ordering just the arguments can invoke the wrong callback when an argument replaces it. Always allocating callback temporaries for pure calls adds work without an observed need. Inferring the result type of every expression and resolving variadic calls expands the scope substantially. A proposed compiler rewrite still lacks measured end-to-end justification.

## Evidence

Run the [reproduction commands](../../bench/alpha9/README.md#reproduce) and `python3 -B -m unittest discover -s tests -v`. Thirty independent sessions included an intermediate syntax error and two rejected guide revisions. All eight final author pairs passed first try. Final o200k source cost fell 484 to 376 while the measured subset including guides fell 4,802 to 4,678. On identical compact input, the native mismatch count fell from 1,932 of 3,072 rows to zero under the new rule. Optimized object pairs matched on all three tested targets. The fresh build median rose 3.6% with large variation. The [ledger](../LEDGER.md) preserves the measurements and earlier application checks already run.

Independent review and execution exposed an initial duplicated call, pointer increment and address-of propagation gaps, and a distinct function designator case for `(&*f)`. The 160-test suite includes shadowing, changed callees, pointer forms, aliases, nested indexes, skipped calls and malformed inputs. Historical checks remain observations only.

## Consequences

Changing the order can intentionally change results of code written against another toolchain. Computed receivers and variadic imports still need explicit sequencing. The header example and guide save source without new tokens in the grammar. The next wave will evaluate direct byte reductions, integer widths and first-use costs independently of the game. A future tool or rewrite can migrate older sources only when needed.
