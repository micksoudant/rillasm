# ADR-0049 — Try compact ordered ternaries in an isolated kernel frontend

Date 2026-12-17

Status Accepted

## Context

The owner asked to try the direction selected in [ADR-0048](0048-syntax-decision.md). The [#52](https://github.com/micksoudant/rillasm/issues/52) harness knew each expected signature and the hand-written fixture adapters supported limited inputs. Agents need to author independent libraries without that answer key. The 1.x contract and [base language gate](0015-syntax-gate.md) remain in force.

## Decision

Add the explicit checkout command [rill-k](../../rill-k), its [frontend](../../agent/kernel.py) and [agent guide](../../agent/KERNEL.md). Keep the release and normal command untouched. The experiment covers pure u32 maps and sums. Group single-letter inputs in caller order, reserve k for a scalar anywhere in the list and o for the implicit first output of a map. Preserve every declared argument. Check an edit against a prior compact file with `--against` to catch missing or reordered arguments, changed output kind, additions and removals. Check the names of equal-width arguments as well as types.

Parse a restricted ASCII expression grammar. Keep 1.1 operator precedence. Add a right-associative ternary below comparisons, requiring one comparison per condition. Report the position of an invalid question mark with an actionable example. Feed parenthesized expansion through the existing checker and backends. Provide check, expansion, C source, header and assembly output. Document the experiment in the README and roadmap and preserve all results in the ledger. Keep AVX2 arithmetic transformations outside this syntax comparison.

## Alternatives

Inferring declarations from reads loses unused inputs. Reusing the frozen benchmark adapter would require an expected signature and would not cover unparenthesized nested selects. Automatic syntax detection risks breaking existing programs. A separate library frontend allows a direct comparison with the same compiler. The original CLI prototype loaded argparse and JSON unconditionally and increased startup substantially. Replace it with a small argument path and lazy JSON. Preserve the initial data alongside the final samples.

## Evidence

The [motion detector](../../bench/compact/README.md) compares compact kernels to ordinary 1.1. The source consumed 32 versus 52 o200k tokens and 31 versus 52 cl100k tokens. C headers and per-route assembly matched exactly. An independent C caller passed 793 cases per route on baseline x86-64, direct AVX2 and QEMU AArch64. The generated grayscale overlay matched an independent geometry oracle including 4,320 changed pixels. The [ledger](../LEDGER.md#experimental-compact-kernels) includes paired build times and runtime, processor details and dispersion. The measured CLI overhead fell from 23–45% to 1.7–5.1%. One baseline series exceeded 5%, the other measured 1.7%. Identical assembly gives no runtime improvement from spelling alone.

The [replay](../../bench/compact/archive.py) rebuilt 126 prior ternary definitions. All 18 header and 54 assembly hashes matched. The seven new tests cover generated precedence cases, nested selects, invalid programs, argument order, unused inputs, all CLI outputs, file protection and archive parity. All 154 tests passed. Extend the offline evidence checker for the source, paired routes, archive and sample statistics. Independent reviewers checked the language, queue, implementation and precedence. A separate recorder rechecked the data. Review led to structured usage errors and a kernel-specific entry point diagnostic.

## Consequences

This is a research path in a source checkout. Keep 1.1 for everything outside the tested subset. The scene uses synthetic frames and a shared C caller. Source savings alone cannot establish total author cost. No new blind recruitment, native ARM timing or comparison with Rust or Go took place. Keep [#46](https://github.com/micksoudant/rillasm/issues/46) open for new workloads and matched peers. Test diagnostic and backend changes independently before promoting any default.
