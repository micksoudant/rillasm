# ADR-0039 — Offer a tighter checked view and optional short profile

Date 2026-12-17

Status Accepted

## Context

The [two-model study](0038-transfer.md) cut actual visible traffic against 1.0.1 but missed the target against Rust and Go. Authored code already joins statements in some programs. The existing compact command can increase that source cost. Keep [issue 44](https://github.com/micksoudant/rillasm/issues/44) focused on reducing useful agent work.

## Decision

Add optional compact -q. Start from the existing rechecked single-file form, group adjacent simple statements and fold simple suites onto their header, then check structural syntax equality. Fall back to the existing rechecked form if joining fails. Preserve ordinary compact for existing users and the dense adapters. Document changed line positions and lost comments.

Ship the exact short profile separately as SHORT.md and expose it with ref start. Keep the existing default skill. Add ref repair for a brief positional reminder and ref speed for measured branch and I/O techniques with effect caveats. Document the optional private compileall preparation from the startup study. No change to release archive verification or the default launcher.

## Alternatives

Changing default source or identifiers risks external tools and edit stability. Dense ASCII and Han still need an adapter and context. Dense ASCII wins mechanical source cost, while [ADR-0011](0011-agent-first.md) also requires evidence on mistakes, learning, new tasks and editing. Avoid attributing agent savings to these static counts.

## Evidence

The [ledger](../LEDGER.md) and [comparison](../../bench/transfer/README.md#source-representation-follow-up) cover five spellings of 35 programs. Every header and paired target assembly matched. Independent review replayed the CLI against every inline hash and checked idempotence. The new tests cover declarations, nesting, conditional alternatives, quoted punctuation, Unicode, execution, unsupported projects and the short profile example. Review identified incomplete CLI help and an unconditional dependency on the short card. Advertise the compact and edit options and read the card only when requested. All 141 tests and live schema checks with tuning passed.

## Consequences

The optional view saves context for existing source. Do not prescribe it for every submission. A tighter layout can make an exact edit harder. Preserve the slower and longer examples and test the actual maintenance workflow separately.
