# ADR-0031 — Independently audit the packaged candidate

Date 2026-12-17

Status Proposed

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
