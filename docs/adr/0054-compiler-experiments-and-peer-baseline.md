# ADR-0054 — Check the foundations and measure RillASM against Rust and Go

Date 2026-12-17

Status Accepted

## Context

The owner requested three parallel investigations, a fourth independent review and a comparison with optimized peers. [ADR-0053](0053-basic-efficiency.md) established separate objectives for agent effort, building and running. This work advances #46, #47, #48 and #49, with independent replication still open under #51.

## Decision

Keep the grammar stable for this round. Protect redirected regular-file sources by checking the input descriptor against existing outputs. Compare decimal floating literals exactly when binary64 conversion lands on the upper limit. Validate all unsigned operands and branches before folding constants, eliminating redundant selects and cancelling an addend under modular subtraction. Preserve the divisor grammar, shift masking, signatures and floating operation order.

Publish three isolated experiments, the [independent review](../FOUNDATIONS.md) and a [peer benchmark](../../bench/peers/README.md) pinned to b9347e0. Keep the measurements, source, tests and replays together. Record wins and losses in the [ledger](../LEDGER.md), update the public README and carry unresolved questions into the [roadmap](../ROADMAP.md).

## Alternatives

The [native compiler](../../bench/native-start/README.md) built two byte filters in under 0.5 ms apiece after bootstrap. Its scalar programs ran slower and its VBMI variant requires newer hardware. One stream and a second parser leave substantial coverage gaps. The [edit protocol](../../bench/protocol/README.md) reduces scripted exchange tokens, with small savings over terse prompts that extra errors could erase. The [fusion study](../../bench/fusion/README.md) improved all sampled SSE2 medians, regressed three GCC cases and exhausted registers on a longer chain. Overlapping vector tails helped specific lengths and hurt others. Broad loop unrolling cost build time and code size. Leave those options experimental.

## Evidence

Run `python3 -B -m unittest discover -s tests -v` with the cross toolchain for all 27 tests. Both reported bugs now have regression tests, including hard links and decimal exponents. The guard-page caller exercises folded expressions. The operator and typed check scripts matched archived outputs. The [cancellation benchmark](../../bench/invariant/README.md#cancelling-an-input-that-appears-twice) shows a loop vanishing for a synthetic sum while the load-dependent control still scans the array. Replay with `taskset -c 4 python3 -B bench/invariant/measure.py --cancel`.

The peer suite compares full binaries and repeated library calls separately. Use `python3 -B bench/peers/verify.py` to verify archived statistics and unchanged output on the measurement host. Rust I/O tuning removed the initial large ROT13 gap. Rust had lower medians on most array cases. RillASM built both filters faster and used fewer source tokens. A second agent checked the stored results. See the linked reports for actual commands, sample spread, targets and limitations.

## Consequences

The maintainer can revert the isolated experiments independently of core fixes. Some formerly accepted out-of-range literals now produce diagnostics. Source protection assumes trusted paths without concurrent replacement. The peer timings cover a single host and a small set of programs. They cannot establish general speed or authoring success. Next test explicit widening, conditional fusion, build latency with equivalent code generation and fresh agent handoffs.
