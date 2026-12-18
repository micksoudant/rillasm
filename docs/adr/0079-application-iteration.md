# ADR-0079 — Improve application iteration and test baseline SSE2 extrema

Date 2026-12-18

Status Accepted

## Context

The [independent Archipolia author](0077-archipolia.md) identified avoidable source reading, duplicate native compilation, and inconsistent diagnostics. The active [standalone language milestone](https://github.com/micksoudant/rillasm/milestone/10) tracks evaluation (#46, #51), native lowering (#47), agent guidance (#48), composition (#49) and repeated edits (#50). The owner wants measurable improvement before upgrading the game.

## Decision

Release alpha 5 with parser-level source checks and read-only `app symbols` and `app context`. Share declaration and scope tracking across ordered application files. Accept adjacent pointer return and expression syntax. Reject duplicate global and function names, including repeated host declarations. Check explicit direct array bounds and keep valid one-past addresses. Preserve the existing application ABI and default optimization. Keep [skill changes](../../skills/rillasm/APP.md) separate from the kernel guide.

Allow native object builds to save their assembly, fast preview builds to select O1, and object builds to opt into verified local reuse. Revalidate dependencies on a miss and verify outputs on every hit. Document the trusted workspace, single-writer and stable toolchain assumptions in [Applications](../APPLICATIONS.md).

Offer direct SSE2 for baseline unsigned min/max maps with one array and a scalar when explicitly requested. Flip the sign bit before signed comparison to order all 32-bit unsigned values. Use masked selection, unaligned vector accesses and a scalar tail. Keep automatic library selection unchanged.

## Alternatives

Four alternatives remain useful controls.


- A lexical name search omits globals, scopes and types. Its smaller output remains a useful control. Keep the explicit selection of names and avoid a mandatory server or another grammar.
- Repeating both native compile commands wastes work. The game's own assembly shortcut remains competitive. A receipt avoids storing extra copies of large WebAssembly objects. It cannot accelerate a changed translation unit or protect against an untrusted build directory.
- Switching every build to O1 sacrifices geometry performance. Inferring purity for imported math could change program behavior. Preserve host semantics. Delay automatic vector rewrites and graphics features until real workload evidence supports them.
- Automatic selection of the new clamp risks regression on large arrays. Keep it opt-in until independent targets and input sizes agree.

## Evidence

Run `python3 -B -m unittest discover -s tests -v` and [the benchmarks](../../bench/alpha5/README.md). The [ledger](../LEDGER.md) preserves the two timing series, agent trials and peer results. Archipolia 0.9.2 release outputs matched six baseline hashes. The 0.8.7 camera and grip queries include dependency information missing from the game prototype at a small token premium. A single controlled edit succeeded in both conditions. This does not establish a general agent multiplier.

Independent review found a missed parenthesized subscript, invalid sizeof operands, silent global coalescing, a semicolon in a loop literal being counted as syntax, and changing headers during compilation. Added reproductions and rollback tests. The first full run caught a lost AVX2 diagnostic hint. Restored the hint and reran the suite.

## Consequences

The application layer remains experimental. It lacks general bounds and lifetime enforcement. Some previously accepted duplicate declarations now require cleanup. Use a disposable checkout to evaluate migration. Keep the isolated game on its existing release until its owner chooses the cutover. Retain the old default kernel path and matched controls. Track remaining work in the [revised roadmap](../ROADMAP.md).
