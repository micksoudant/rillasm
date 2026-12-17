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

### 2026-12-17 — #4 sibling modules and independent review

Added static imports, explicit function exports and file-local scopes, including indirect imports. Reject cycles, symlinks, invalid file names, conflicts and output aliases. Compile each file once with internal linkage for dependencies. The [project examples](../../examples/projects) share pnm.rill. Keep historical apps unchanged so recorded single-file comparisons can be reproduced. The [contract](../../skills/rillasm/references/contract.md) documents restrictions. Cross-file source forms and direct lowering of imported kernels remain unavailable.

The independent reviewer reproduced incorrect ranges on synthesized nodes, warnings before JSON, a C path retained past its borrow, conflicting names, a dispatch redefinition and two rounding bugs. Carry source provenance onto expanded nodes. Treat parser warnings as errors, own the input path, reserve iterator names, reject conflicting constants and rename both dispatch variants. Emit exact hexadecimal float constants after parsing, with no intermediate float conversion for integer literals. All 52 tests passed including [module and correctness tests](../../tests/test_projects.py) with 8 Netpbm comparisons. Whole-pair o200k_base source falls from 1,361 to 1,179 tokens (−13.4%, including 210 shared tokens once). Each application alone costs 14 extra tokens. Runtime, size and allocations will be measured with the second migration.

### 2026-12-17 — #4 records and typed spans

Chose nominal scalar-only layouts and checked typed views over per-record heap objects or untyped offset macros. Layout metadata drives static offset and size assertions. A single block owns each array. No span returns, field borrows, implicit conversions or rebinding. Compound field updates use one indexed address. The [contract](../../skills/rillasm/references/contract.md) and [tests](../../tests/test_records.py) cover aliases, cross-file identity, escape attempts, scope, zero length and overflow. Weather now separates byte keys from signed fixed-layout state. The original CLI controls stay pinned. Exported Netpbm helpers in the controls became internal in the projects, allowing different inlining. The original helper ABI remains in the single-file programs.

All 56 tests passed. Independent review caught import order, host import cycles, name conflicts and a preexisting malformed station case. The reviewer also checked 10,000 early-exit frees, aliases under sanitizers and a 110,000-row valid weather oracle. An independent evidence recorder checked the [migration data](../../bench/migrations.json) and updated the [ledger](../LEDGER.md). On one million valid rows, the weather median declined 6.2% with 35 fewer o200k_base tokens. Five allocation calls versus four were constant across two row counts. The two image runtime differences were below 1%. Both weather versions can scan across a missing separator into a later line, outside the valid-input benchmark. Follow up with a rejection test before release.
