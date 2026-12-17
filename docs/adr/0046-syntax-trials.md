# ADR-0046 — Freeze the agent syntax pilots before authorship

Date 2026-12-17

Status Accepted

## Context

The [notation screen](0045-notation.md) left declaration savings confounded with ease of writing expressions. A perfectly compressed expression is useless if a new agent cannot preserve an unfamiliar caller.

## Decision

Freeze [the kernel trials](../../bench/syntax/README.md) and [two-file study](../../bench/syntax/modules/README.md) on main before any author sees a card. Record the syntax subset of [#46](https://github.com/micksoudant/rillasm/issues/46) for [#52](https://github.com/micksoudant/rillasm/issues/52). Fix prompts, cases, assignments, selection, cost accounting and stopping rules now. Use independent authors on both models and both targets. Preserve 1.1 and its tools. This decision covers the pilot only.

## Alternatives

Choosing by canonical source length misses teaching, revisions and failure. Asking a single author to translate one solution into every notation leaks both the solution and the other formats. Running every syntax through every app as a blind trial would spend replication effort before identifying promising forms.

## Evidence

Two matching freeze runs checked 98 canonical task spellings, identical trees, interfaces and assembly across three routes per wave. The overflow mutant passes the public examples and fails hidden execution. Module controls catch five compiling mistakes on both architectures. Independent reviewers checked the design, operand order, examples and reference round trips. Public packets remain isolated by instruction only.

## Consequences

Retire all disclosed tasks after use. Report failures, selection effects and the distinction between proxy cost and telemetry. A narrow pilot can guide the next design. General promotion still requires the roadmap gates, including other task families and longer editing sessions. Defer feature development during the decision.
