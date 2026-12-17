# ADR-0012 — Version the compiler contract before extending it

Date 2026-12-17

Status Accepted

## Context

The [roadmap](0010-road-to-1-0.md) recorded conflicting source offsets, incorrect visibility and an effect check that trusted a built-in spelling even when a user function owned the name. These errors compromise automated repair and native calls.

## Decision

Adopt the [0.3 source contract and schema 1](../../skills/rillasm/references/contract.md) during development. Preserve the existing line and column keys and add an exclusive end. Convert parser byte offsets to Unicode code points using the original source only on error. Keep syntax errors in character units. Report invocation errors in JSON too. Show internal symbols with null ABI. Permit the same family of buffered formatting calls as say in scalar functions and resolve shadowing before granting permissions. Protect implicit and explicit outputs from aliases including hard links. Disable abbreviated flags so scripts get deterministic usage diagnostics.

## Alternatives

Byte offsets simplify parser integration but produced different patch sites for syntax and type failures. Prohibiting existing output primitives breaks existing applications. Treating every user function as pure is unsound.

## Evidence

All 46 tests passed with python3 -B -m unittest discover -s tests -q, including the complete existing app suite. [Contract tests](../../tests/test_contract.py) check accented text plus a supplementary code point, invalid target, a C caller linked against actual assembly, internal signatures, shadowed calls and hard links. The 0.2.1 compiler remains reproducible at c52d113.

## Consequences

Downstream tools may need to convert positions to UTF-16. The scope of stable 1.x features still depends on conformance, migration and independent review. This commit starts 0.3 development and makes no release claim.
