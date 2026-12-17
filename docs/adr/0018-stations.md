# ADR-0018 — Checked station aggregation, buffered output and record spelling

Date 2026-12-17

Status Accepted

## Context

The [weather priority](0010-road-to-1-0.md) in [issue 23](https://github.com/micksoudant/rillasm/issues/23) tests whether the [syntax gate](0015-syntax-gate.md) can retain fast paths without losing validation. With 4,096 stations in a million rows the record program made 65,136 writes. Keys of the same length and the same first and last eight bytes always began at the same slot. The application accepted a missing separator in the first of two lines when both landed in one reader block. Neither version validated UTF-8. Using the named record version as the starting point would have removed support for source shortening on this demo.

## Decision

Enable opt-in stdout buffering from main with batch() or batch(nonzero). Preserve direct output by default. Check writes and flush on batch(0) and all normal returns from main, including C callers. Preserve print's existing flush. The stream is process-global and intended for single-threaded programs. Include the helper only for a resolved built-in. Keep user-defined batch and utf8 functions and record constructors working.

Add [utf8(buf)](../../skills/rillasm/scripts/utf8.h) to validate shortest-form Unicode scalar encodings with slice bounds checked before every sequence. In both station implementations reject malformed keys, CR and LF on first insertion. Exact equality with an existing valid key is sufficient on a hit. Keep embedded NUL data and Java ordering. Mix the interior in eight-byte steps, with any final overlap wholly inside the key. Retain the eight-byte short-name equality path for the app. Use a single general comparison for the shorter project example. Both use named totals, checked one- or two-digit tenths and explicit output batching. No target-specific parser or unchecked tail loads.

Allow compact and expand on single-file records without exports. Compare layouts, typed parameter names and order, prototypes and lowered bodies. In the [research formats](../../agent/README.md) accept a class header with typed fields and braces, with all reserved call-name restrictions. Shorten locals only inside the function body, protecting record identifiers. Check nominal span types after packing. Keep the ordinary source default and refresh the installed skill after checking its previous contents against 41d009a. Archive the original two programs for assembly comparisons. Extend the evidence audit and billion-row harness to retain controls.

## Alternatives

An explicit output buffer with manual decimal formatting worked but grew the record program from 1,126 to 1,250 o200k_base tokens in a separate prototype. The batch-only change costs three tokens and works across functions. Default buffering would alter interactive output. Hashing only the first eight bytes for medium lengths took over 850 ms on the historical input in a development run against roughly 13 ms with the suffix included. A wider delimiter scan and speculative temperature loads were inconsistent across input distributions. Keep validated scalar parsing. The batch-only variant remains faster for mixed long names, but retains the shared-endpoint collision and validation problems.

## Evidence

See the [study and commands](../../bench/stations/README.md) and [ledger](../LEDGER.md). The historical fixture now needs 30 writes for the same 120,221 bytes and 68 reads. Two sessions show roughly 3× throughput on that fixture and 17× on the shared-endpoint development input against the previous app. The billion-row trial matched both Java implementations and both prior RillASM implementations on one fresh file. The optimized Java entry remained faster. The first large trial had an earlier wrapper-only flush and a different input. Discard its timing from the final comparison and keep only the rerun with the corrected entry.

Independent review exposed two compiler problems before shipping. The first wrapper flushed only after the C entry returned. Direct callers saw reordered bytes and missed delayed errors. A cleanup attached to the function now flushes after evaluating the return expression. Matching a helper by substring also activated it for similar user identifiers. Check full tokens and retain the [entry and shadowing tests](../../tests/test_stations.py). The archived 59 assembly samples and a separate 56 name comparisons remained identical.

The second issue changed a Span parameter from an eight-byte layout to a sixteen-byte layout when a local shadowed the original type name. A C prototype erases that distinction. The [reproducer](../../tests/test_dense.py) also checks a local called Span. Review verified 42 type and assembly cases and 136 alias and export cases. All 91 unit tests passed. The [matrix](../../bench/lanes/conformance.json) reproduced unchanged, with 18 cases on each of native x86-64, portable and emulated AArch64 and link-only macOS. Check all four spellings of all six benchmark stages for identical assembly within each target.

## Consequences

The application adds 21 authored o200k_base tokens, 1,401 bytes of linked text and 12–14% clean compilation time versus the original. ASCII shortens this version to 912 tokens but does not recover the earlier ASCII count. No agent-cost or Rust or Go win follows. Flush before waiting for interactive input. Traps can discard pending bytes. Very long lines can still grow the reader and malicious key distributions can still collide. The next syntax trial should require an unchanged caller with multiple distinct record layouts and measure edits across peers. Leave the 1.0 freeze open.
