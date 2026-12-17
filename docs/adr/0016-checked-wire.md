# ADR-0016 — Use checked big-endian reads and optimize JPEG lookahead

Date 2026-12-17

Status Accepted

## Context

The [JPEG demo](../../apps/gray.rill) lost six comparisons to djpeg. The [syntax gate](0015-syntax-gate.md) requires agent cost and machine code to be evaluated together with correctness. Track [#21](https://github.com/micksoudant/rillasm/issues/21) in the active base-language milestone. Start the JPEG profiling work from [the 0.5 proposal](0010-road-to-1-0.md) without expanding the development stack or freezing the grammar.

## Decision

Add be16, be32 and be64 with a byte buffer and u64 byte offset. Return an unsigned integer of the requested width. Lower to a byte swap of the existing checked little-endian load. This composes with the portable byte-wise implementation and keeps arguments single-use. Preserve existing declarations and imports that use these names. Keep the header and calling convention of the JPEG demo. Refresh the installed skill after checking its previous contents against ed79f14.

Profile the current application, use bulk runs for unstuffing, cache AC lookahead in a 64-bit word and put a 13-bit table before the full-width lookup. Keep all bounds checks. Precompute byte offsets in zigzag order. Use the existing frame dimensions and quantizer validation. Accept a zero restart interval and a matching post-scan height segment. Enforce at most 256 symbols in each Huffman table. The [regressions](../../tests/test_endian.py) address three application findings from independent review. Other JPEG features stay outside scope.

## Alternatives

The byte shuffle already compiled to bswap. A shorter spelling alone made no consistent speed difference. A typed replacement for the transform arrays saved source but changed the C signature. Reject it. Screening several prefix widths showed a quality-dependent cost. In a nine-round random image screen with 1,025 by 1,023 pixels and seed 222, the 11-bit version took 8.13 ms at quality 50 and 12.43 ms at quality 98. The 13-bit version took 8.50 and 11.43 ms. That screening variant used typed buffers. Choose 13 bits and test the final signature-preserving version against the full lookup. Do not select per image using the timed results.

## Evidence

Use the [reproduction guide](../../bench/jpeg/README.md) and [ledger](../LEDGER.md). The measured lookahead function fell from 91 to 52 tokens on both tokenizers with identical assembly on x86-64 and AArch64. The optimized full file grew by 219 tokens. Median time on historical texture inputs fell 8.3–24.2% and on new noise by 26.7%. Flat 90 rose 3.2%. Compilation rose 2.9% and linked .text grew 6.5%. The fastest measured implementation on all ten medians remained djpeg. The independent evidence recorder checked source and assembly hashes, repeated the four decoder builds and reviewed timing summaries. Treat tails as exploratory and source length as distinct from agent cost.

The [tests](../../bench/jpeg/check.json) cover the shipped application on native and emulated Linux. All 82 unit tests passed. Address and undefined behavior sanitizers passed on 1,410 images. LeakSanitizer could not inspect processes in the traced sandbox. The separate default sanitizer run outside it also passed all 1,410 images. The [compatibility harness](../../bench/lanes/compat.py) now uses the exact archived JPEG input for the old compiler. The [evidence audit](../../tools/check_evidence.py) validates its original hash, the optimized app hash, matched fixtures, assembly identity for peek, and timing medians. Repeating the target matrix reproduced the earlier file exactly. macOS remains link-only.

## Consequences

Retain the algorithm for substantial wins on textured images despite the larger file, table and executable. Its extra 32 KiB of stack table storage is within the existing local array limit. The earlier smaller implementation is [archived](../../bench/jpeg/baseline.rill) for comparison only. The new intrinsics apply independently of JPEG. The [agent-first policy](0011-agent-first.md) still requires blind author and repair evidence before switching the default representation. Consider compact ways to express checked table access, address the remaining weather and game performance gaps, and verify any candidate against held-out tasks. No universal speed claim follows from this result.
