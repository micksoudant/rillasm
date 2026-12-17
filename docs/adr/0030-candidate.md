# ADR-0030 — Freeze the 0.9 compatibility candidate

Date 2026-12-17

Status Accepted

## Context

The [release queue](0028-baseline.md) requires a precise candidate before an independent installation replay. [Issue 36](https://github.com/micksoudant/rillasm/issues/36) covers documented interfaces, changes from both baseline revisions and deprecation. [ADR-0011](0011-agent-first.md) requires measuring material the agent receives. A JSON consumer that sorts object keys could silently reorder arguments even with a correct symbol table. The first core reference also retained several obsolete restrictions.

## Decision

Version the candidate 0.9.0. Ship the [proposed 1.x boundary](../COMPATIBILITY.md), migration instructions, one-minor advance deprecation notice with removal deferred to a major release, [standalone C example](../../examples/abi/caller.c) and [positional library index](../../skills/rillasm/references/signatures.txt). Expose order as an array of names in each function symbol. Keep the existing args map and schema version. The nested response object permits extensions. Older messages remain valid. Update the schema, validator, tests, release file list, installer check, skill and references. No changes to source acceptance, target selection or instruction generation.

Treat compiler diagnostics, observable defined behavior, documented commands and the public target C ABI as compatibility surfaces. Keep native optimization availability dependent on hardware. Treat hardware queries as observable. Leave the research spellings, exact assembly, timing, private helpers, cache formats and unexecuted targets outside the promise. Release 1.0 remains contingent on [issue 37](https://github.com/micksoudant/rillasm/issues/37).

## Alternatives

Preserving order by relying on a particular JSON decoder fails after key sorting. Replacing the args object with a list breaks earlier consumers. Always reading the source costs more on large modules and bypasses symbol discovery during failed edits. Opt for the additive array despite the measured cost. Separate the optional library index so simple edits can still use just the short skill.

## Evidence

Independent review reproduced the ordering problem, checked borrowed text returns with separate C callers, and identified ambiguous claims about typed arrays, intrinsic shadowing, hardware queries and schema extensions. Correct the references and document the separate process context. The regression with nonalphabetical imported parameters and a broken caller failed before adding order. The [candidate tests](../../tests/test_candidate.py) check all 73 intrinsic call forms at the front end and run the new C caller on x86-64 and emulated AArch64. They do not execute every intrinsic. Both CLI schema variants for the tuner and the full 124-test suite passed.

The [migration report](../../bench/candidate/README.md) checked 38 historical files and 149 function entries. Header bytes and kernel classifications matched. All 66 assembly comparisons with 5777861 and the prior matrix apart from its version matched. An independent recorder verified both historical revisions, 150 timing samples and token counts. The [ledger](../LEDGER.md) preserves the extra 25 o200k tokens for a three-function symbol query and 0.5% build latency increase. The installed skill matched 5777861 before refresh and 0.9.0 afterward. Validation and three installed project cases passed.

## Consequences

Use the candidate revision as an immutable control. Replay the standalone package and archived examples through real execution with independent reviewers and fresh contexts. Record any new blocker with a reproducer and retest after correction. Do not tag 1.0, expand platform promises or infer total token savings from these checks.

### 2026-12-17 — Freeze the #37 replay input

Confirmed private main at 821bf8d01cb9f3fe5ec1a6f711a3ed24494a40e1 and closure of issue 36. Fix this revision as the independent replay input for issue 37. The [0.9.0 artifact report](../../bench/releases/0.9.0.json) records 66 payload files and two byte-identical builds. Recheck the two archives, relocated files, installed matrix and four altered copies with a [repeatable audit](../../bench/releases/report.py). The same procedure regenerated the preceding 0.5.0 report exactly. Include the new report in offline checks. The installer passed its three project cases, cache invalidation, 54 execution fixtures and three C caller runs. Darwin linked only.

This establishes the archive identity for independent review. Historical example execution, fresh agent checks, broader optimized routes and a final defect audit remain open under issue 37. Keep the candidate separate from any subsequent fixes or stable release.
