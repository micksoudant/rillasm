# ADR-0052 — Start RillASM 2.0 as a standalone agent language

Date 2026-12-17

Status Accepted

## Context

The project owner chose a clean language design and new demonstrations without compatibility requirements. This supersedes the [1.2 research direction](https://github.com/micksoudant/rillasm/blob/262e0f9f96c831b763e1b1e88ea1d4e4d518809a/docs/adr/0044-research-plan.md) and the [experimental frontend boundary](https://github.com/micksoudant/rillasm/blob/262e0f9f96c831b763e1b1e88ea1d4e4d518809a/docs/adr/0051-kernel-grammar.md). Keep agent efficiency, independent verification, ADRs, attribution and continuous integration on main.

## Decision

Preserve the complete prototype at [262e0f9](https://github.com/micksoudant/rillasm/tree/262e0f9f96c831b763e1b1e88ea1d4e4d518809a) on [archive/prototype](https://github.com/micksoudant/rillasm/tree/archive/prototype), including earlier records and rejected experiments. Leave published releases intact. Start the active checkout at 2.0.0-dev with a single [grammar](../LANGUAGE.md), [skill](../../skills/rillasm/SKILL.md) and launcher. Keep the existing public ownership, Apache-2.0 terms and notice. Retarget milestone 10 and issues #46–51 to the [new roadmap](../ROADMAP.md). No stable release or compatibility commitment follows.

Adapt the compact expression parser to produce typed operations directly. Remove Python syntax, source expansion, language-specific keyword bans and the old project model. Preserve ordered explicit argument roles and optional interface checking for edits. Adapt the direct AVX2 emitter to the new operations. Use a comparison mask directly for unsigned predicate multiplication and choose memory operands consistently for commutative operations. Check both subtrees before simplifying. Separate per-operation C temporaries preserve width and avoid duplicating nested branches. Use GCC for the portable path and a small native driver for one-byte-in, one-byte-out main. The first programs are [ROT13 and posterization](../../demos/README.md).

## Alternatives

Keeping two frontends or translating through the old grammar adds dependencies and splits the instructions an agent must learn. An in-tree copy would leave hundreds of obsolete examples, tools and records in agent searches. A separate branch preserves the historical tree. General loops and a mandatory port of the old apps would constrain the new semantics prematurely.

A single GCC invocation for driver and kernel had a small build benefit in one demo but added a distinct code generation path. Keep assembly output and executable builds consistent. Compile just the driver at -O1. Retain all three measured variants. Discard early subprocess timing probes with timeout polling because their waits distorted the measured intervals.

## Evidence

Independent agents reviewed native lowering, suggested widening before more spelling changes, wrote byte filters and C callers, and checked source counts. The [ledger](../LEDGER.md) records 1,001,904 operator and typed calls, 10,356 CLI caller checks, both demo outputs, backend coverage and timing samples. The test suite also checks diagnostic positions, invalid roles, select structure, ABI edits, output protection, zero and long streams, write failure, skill examples and standalone operation with only the compiler and launcher. The direct tests compare the assembly for swapped operands and equivalent predicate forms. No hardware speedup follows from equivalent instruction sequences alone.

## Consequences

The [new workflow](../../AGENTS.md) has no dependency on a prototype checkout or installed skill. Existing users can pin the archived tree. New programs are limited to pure kernels and byte filters. Stateful streams, widening, calls and broader control flow remain unsolved. The next controlled experiment should separate widths of input and accumulated result. Fresh agent trials and peer measurements are still needed before promoting the development preview to a release.

### 2026-12-17 · Integration check

Verified the remote archive points at 262e0f9 before replacing the tree. Exported the staged files alone into a new temporary directory. All 16 tests passed there with no skips. Both numerical suites reproduced the saved JSON exactly, the two README filter commands returned the expected bytes and text, and GCC assembled the library and direct dot product. The skill measures 147 tokens on both tokenizers. This establishes that the documented examples compile. It does not measure fresh-agent reliability.
