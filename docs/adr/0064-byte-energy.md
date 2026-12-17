# ADR-0064 — Reduce byte squares directly on SSE2 and opt-in AVX2

Date 2026-12-17

Status Accepted

## Context

The [energy workload](../../demos/energy.rk) tests widening multiplication, partial reads and accumulation beyond a 32-bit block. The previous compiler used GCC for it. Issues #47, #49 and #51 require efficient assembly, correct streams and reproducible comparisons.

## Decision

Recognize one widening byte stream whose term is the product of its input with itself. Split packed bytes into unsigned words, square and add pairs with `pmaddwd` or `vpmaddwd` and accumulate independently. Sum at most 65,536 bytes before zero extending the result into the 64-bit total. The worst block is 4,261,478,400. Split larger public ABI calls as well. Use bounded reads down to a single byte. Keep SSE2 as the baseline and AVX2 explicit, with four groups of 16 bytes by default. Retain the GCC path and other expression routing.

## Alternatives

The [SSE2 experiments](../../bench/energy/README.md) measured seven variants. A larger loop's small 64 KiB advantage cost another 152 text bytes and regressed on shorter inputs. The compact scalar tail lost on seven bytes. [AVX2 trials](../../bench/energy/avx/README.md) tested separate widening loads, unpacking, masks and four group counts. Eight groups remain available for tuning. Their sub-1% gain at 64 KiB did not justify the default size increase or 257-byte and 4 KiB losses.

## Evidence

Two trials each measured a 4.75–4.76× kernel gain over the old default at 64 KiB, then 1.83× over SSE2 with AVX2 in separate trials. The 64 MiB + 37 byte executable ran 2.06–2.07× as fast as the old default. In matched AVX2 trials it ran 1.10× as fast as the hand-vectorized Rust program. The [ledger](../LEDGER.md) records Go, Rust, build, source, short-input losses, variation and hardware. Recompute the raw evidence using both benchmark verifiers. The [guard tests](../../tests/test_energy.py) test all five direct loop configurations, including tails and long all-255 calls. The old launcher and selected backend files isolate these comparisons from [ADR-0063](0063-build-startup.md).

## Consequences

Input, process and driver overhead limit whole-program gains. Source token counts include explicit peer I/O. This is one program on one CPU. The opt-in target requires matching hardware. The [roadmap](../ROADMAP.md) calls for independent replication and compound programs before extrapolating.
