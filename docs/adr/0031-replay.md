# ADR-0031 — Independently audit the packaged candidate

Date 2026-12-17

Status Accepted

## Context

The [0.9 freeze](0030-candidate.md) tested an automated installation. [Issue 37](https://github.com/micksoudant/rillasm/issues/37) still needs fresh authors, historical execution, independent optimized paths and a defect audit under [ADR-0010](0010-road-to-1-0.md), [ADR-0011](0011-agent-first.md) and [ADR-0015](0015-syntax-gate.md).

## Decision

Pin the distribution at 821bf8d. Freeze [a new repair task](../../bench/replay/README.md) and scoring before opening three independent sessions. Require actual package signatures, real application output and carry across chunk boundaries. Test all submitted programs with independent expectations. Rebuild applications and callable examples from c52d113 and 232c2d0 with the installed compiler. No earlier tags exist. Exercise the current corpus, optimized routes, invalid inputs and graphical replay separately.

## Alternatives

Header checks alone miss changed results. Public examples alone miss incorrect state across chunks. A scripted reference repair alone never tests an unfamiliar agent. Reuse earlier peer studies for their measured scope and keep this new release usability probe separate.

## Evidence

Independent queue review identified the missing callable examples and live-input replay. The original and both historical Skylark sources retained the expected snapshot and video digests on this host. Independent implementation review exercised overlapping inputs and forwarding under nine compilation routes. The [preflight](../../bench/replay/freeze.json) passed the independent reference under four routes and caught four faulty callers on held-out inputs. A dry run obtained E_ARITY, the nonalphabetical positional order and a passing project test.

## Consequences

Retain failed attempts and regressions. Require a reproducer and retest for every confirmed compiler defect. Do not promote the package until independent checks agree. Retain the exact version and results of any rejected candidate.

### 2026-12-17 — #37 acceptance evidence

Freeze b30e1de preceded the three fresh contexts. All three used the supplied error and symbol query, submitted one correct edit and passed [384 checks](../../bench/replay/scores.json). Reviewed all three callers for correct streaming and equal-pair behavior. All shared an algorithm and produced [identical assembly](../../bench/replay/drafts.json) per tested target. The separate recorder verified transcripts, actual files and [costs](../LEDGER.md), including historical second-stage edit ratios. This evidence does not establish a new cost advantage.

Verified all 65 RillASM files across the two previous source trees and installed package, counting repeated files. Two executions of the [history checks](../../bench/replay/history.json) passed 312 non-graphical process comparisons each, all library checks and three graphical replays. The second report sorts files and explicitly records SDL and ABI coverage. The separate live-input replay matched the retained failure and its manual repair. The [independent probes](../../bench/replay/probes.json) caught all eleven binding and scope violations, matched 424,000 vector bytes and 1,792 record bytes per route and verified 45,056 paired map and reduction calls. Initial conversion of the reviewer's negative fixture indented its multiline string incorrectly. Reject a syntax error as a valid result, restore the original indentation and require the specific lifetime, assignment, name or shadowing outcomes. No compiler defect resulted. Correct the README distinction between shared typed element counts and independent byte views.

All 124 [regression tests](../../bench/replay/suite.txt) passed without skips after overlaying the verified package files onto a clean test tree. The earlier station separator finding has coverage in ADR-0018. ADR-0020 investigated the startup regression. ADR-0022 and ADR-0023 cover input and dependency failures. ADR-0026 and ADR-0028 cover inference, byte handling and CLI repairs. No unresolved wrong code, escaping borrow or failing supported route surfaced in this review. Keep experimental syntax outside the compatibility promise. The checks cannot rule out every compiler defect.

Proceed to final 1.0 packaging under ADR-0010. Close the release candidate milestone only after verifying issue 37 on private main. Rebuild and replay the final bits before publishing. Retain the candidate as the comparison control and keep timing, proxy cost and runtime claims separate.
