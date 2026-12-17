# ADR-0065 — Preserve the base grammar while testing composition and edits

Date 2026-12-17

Status Accepted

## Context

The owner asked independent agents to challenge the next language and compiler priorities. Review #46–51 against the current agent trials, compiler, counterexamples and alternatives. A design review changes the order of experiments. No production grammar or compiler change follows from this record.

## Decision

Keep the base syntax as the working control. Prioritize a verified performance defect in multi-function files and, in parallel, measure actual maintenance of unfamiliar source. Try typed composition using existing declarations before introducing a binding syntax. Treat the current syntax as provisional.

## Alternatives

The syntax reviewer initially advocated a local typed intermediate to express a byte wrap once. After a challenge to count an alternative using two existing declarations, the reviewer narrowed the case to reuse by several consumers. A linear example differs by at most one token once the proposed compiler command is included. The workflow reviewer objected that a square-specific example overstates the need for general bindings. Require other operations as well.

The compiler reviewer initially favored testing a typed pipeline before changing dispatch if mixed files proved rare or the cost came from different executable drivers. The common-caller experiment confirmed a material loss even with explicit targets. Move independent selection of each function's backend ahead of default fusion. Test separate, tiled and fused approaches using the same inputs and caller. A blanket unroll rule, a native compiler rewrite and automatic tuning have no priority over this demonstrated loss. Count compilation and tuning costs against actual reuse.

The workflow reviewer challenged the 50% token target. The [mixed brief](../../bench/edit/mixed/results.json) cost 251 o200k_base tokens in the keyed arm. The 180-token prompt contains 42 protocol, 32 language rules, 52 headers and 54 task tokens. The rest is setup (18), reply (32) and modeled host commands and receipts (21). The task is part of the denominator. The authors did not run tools. Halving reply tokens alone would save 16/251, about 6.4%. One brief with four responses is a small sample. Do not treat the whole non-reply budget as removable or assume an MCP will save it.

## Evidence

The [reproduction](../../bench/review/README.md) shows a 4.00–6.93× increase in median time at 64 KiB for the same reduction alongside a second export. The [ledger](../LEDGER.md) preserves raw-data links and independent checks. Earlier [fusion trials](../../bench/fusion/README.md) include a GCC regression from 400 to 495 ns on 4,096 bytes and a direct-emitter register limit.

On the [transfer fixture](../../bench/edit/transfer/start.rk) a known-name `rg -w distance start.rk` query plus the full declaration costs 18, 23 and 20 tokens at the initial and two subsequent Sol full-answer states, including a final LF per declaration. `./rill sig start.rk --only distance` plus its header costs 20 in all three on both encodings. Search can return unrelated hits. Headers omit the previous behavior. These are isolated retrieval counts.

## Consequences

For #47 and #51 verify all exports, aliases, tail safety and same-caller behavior before claiming a fix. For #46, #48 and #50 compare ordinary source search, full-file access and scoped queries with fresh tasks, ambiguous names, stale edits, original expressions and caller tests. Charge actual tool traces and every retry per correct complete request. Require untouched behavior and no first-pass accuracy loss before promoting a new interface. Defer a persistent service, constrained generation and shorter diagnostics until failures identify a need.

For #49 preserve the width of every stage. With input 255, `:=(x+1)>>1` then `u64=x*x` yields 0. Premature widening yields 16,384. Likewise `:=x<<8` uses a masked shift and the correct sum is 65,025. A final cast alone cannot restore either result. The current C printer uses the root width for operation temporaries. Test stage-local lowering or explicit conversions with independent oracles. Reopen syntax for shared intermediate values only if fresh authors on both models and encodings beat the best existing-syntax control in total cost without losing accuracy or code quality. Include ordinary single-use tasks as a regression check. Keep regular cross-machine replication and stateful workloads on the roadmap.
