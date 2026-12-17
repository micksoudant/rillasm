# ADR-0026 — Resolve scalar widths before testing truth

Date 2026-12-17

Status Accepted

## Context

Two independent reviewers reproduced [issue 32](https://github.com/micksoudant/rillasm/issues/32). With x:f32 the expression 1.5+x needed an annotation and x+1.5 succeeded. A leading literal supplied an immediate f64 type. This contradicted the documented typed-operand rule. An integer condition such as 1+1 failed until assigned to a temporary. Keep the existing grammar, ABI, checked types and floating-point contract under [ADR-0015](0015-syntax-gate.md).

## Decision

Distinguish a default width from a fixed operand during inference. First apply the expected type, otherwise prefer a fixed type in either operand, then the leftmost available default and finally u64. Check both operands against the chosen type. A floating literal defaults to f64. A logical negation of a typed integer defaults to that width. Explicit casts and variable types stay fixed. Apply the same selection to comparisons and conditional arms. Type-check a conditional value as a whole before testing it for nonzero. Evaluate only the chosen arm.

## Alternatives

Requiring explicit local annotations preserves the extra tokens. Defaulting all negations to u64 changes (not x)+255 for a zero byte from 0 to 256. Preserve its fallback while allowing a wider typed peer to determine the result. Review of the first prototype found that testing each arm separately let 255+1 pass as true in a conditional with a u8 alternative even when a temporary wrapped to zero. Reject this prototype. Keep [regressions](../../tests/test_inference.py) for all three cases.

## Evidence

All 113 tests passed. The [reproduction guide](../../bench/contract/README.md) covers the reviewer's 22,758 statements. Of 4,128 previously accepted, 18 are now rejected and 230 changed C bodies. All 230 gave identical output before and after on native x86-64 and emulated AArch64. The revised compiler accepted 592 additional statements. The grid includes intentionally invalid inputs. Acceptance counts alone cannot measure quality.

The independent recorder reproduced the [tone curve](../../bench/contract/tone.json) with 71 to 63 source tokens on both tokenizers, exactly matching headers and assembly and 65,546 binary32 results per target. The [ledger](../LEDGER.md) preserves latency measurements and limits. Both the 66 current and 59 historical assembly comparisons matched. The target matrix, Skylark replay and blind ten-task results matched with 171 native and 90 emulated submissions. Regenerating the ten-task manifest changed only source fingerprints. The original packets, oracles and fixed assembly comparisons still matched. macOS ARM64 is link-only.

## Consequences

For conditional truth across different widths, cast to a common width or compare each arm with zero as shown in the [migration note](../../skills/rillasm/references/contract.md). This narrows accidental acceptance before 1.0. It changes no supported demo. Keep ordinary grammar as the compatibility control. Refresh the installed skill after checking the previous package. A separate [maintenance study](https://github.com/micksoudant/rillasm/issues/33) will measure actual diagnostic recovery and repeated edit latency across source forms and peers. Keep the syntax gate open until that evidence is reviewed.
