# Independent known-signature edit pilot

The [initial pilot](../README.md) is closed. Its screening result remains fixed. This is a separate falsification test with fresh work under ADR-0047. Can a tool safely hold the signature fixed? Is postfix still cheapest with terse infix examples, nested selections and partial edits that depend on the old code?

## Protocol locked before collection

Three new authors per model (GPT-6.3 Astra, GPT-6.2 Sol) per form. Default effort. Shuffle the 24 slots with seed 7335, use the same three rotations as the first pilot. Each gets the sole instruction `Read only work/decision/run/NNN/card. Follow it. No other access or delegation.` with the assigned three digits. Fresh contexts, isolation by instruction, no follow-ups or replacement. Read the card and submit to the local tool only. One complete retry allowed after public failure. Seven partial edits per author. Charge all attempts including failures. Missing work fails.

1. Compare full grouped definitions with only their expression bodies, same grouped starters and infix conditional order. A fixed revision and line positions identify the targets. Require v7 plus seven lines. Charge revision and supplied signatures in both conditions. This is an ordered batch, with no live concurrent edits.
2. Compare grouped infix (`T if C else F`), ternary (`C?T:F`) and postfix (`C T F ?`) bodies alone. Give compact existing implementations and one example per arm. Preserve unmentioned behavior including fallback branches, bit packing and unusual argument order. Include a rounding change that can overflow, a now-unused scalar, two thresholds and shift reversal. The operations stay within the checked u32 subset.

Use the [frozen manifest](freeze.json) and [runner](run.py). Reuse the initial caller, 44 lengths and 23 scalar values, with four additional edge pairs substituted at the tail and new independent numerical expectations. Check the original expressions against one shared tree per task. Ensure every unchanged starter fails on all routes, stale revisions fail and reference solutions give identical headers and assembly. Keep native evidence for all attempts. Reference substitution for partial credit and token definitions are the same as the [primary protocol](../README.md).

Report first and final correct kernels and packets plus total visible tokens per correct kernel and whole-author resampling by model. Compare grouped bodies against full definitions and ternary/postfix bodies against grouped bodies. To recommend changing the edit representation, require each model to match or exceed both correctness counts at each attempt stage, save at least 10% o200k, retain positive savings across the central 95% resampling range and show positive cl100k savings. No selection based on combining this with A/B. No general default change. Three contexts per cell can reveal a large effect or falsify a sweeping claim. They cannot resolve a small difference.

## Reproduction

Use the [primary prerequisites](../README.md#reproduction). Run from the repository root.

```sh
p=bench/syntax/edits
for step in freeze replay metrics; do
  dest=$step
  if test "$step" = replay; then dest=answers; fi
  python3 -B "$p/run.py" "$step" | cmp - "$p/$dest.json"
done
```

The original collection used `prepare DIR` and then `collect DIR` into answers.json. Do not recruit on disclosed tasks.

## Closed outcome

See the [ledger](../../../docs/LEDGER.md#known-signature-edits) and [full metrics](metrics.json). Ternary led the sample. No form cleared the full promotion rule. The prompt omitted the existing compiler requirement of a single unsigned comparison for each select. Combined masks and bare variables were rejected as `syntax`. Slot 119 instead compiled a program with a missing guard. The independent oracle caught it. The [guided replication](../guided/README.md) tests different work with the missing instruction.

There were [two side communications](messages.json). Slot 123 reported two failures and closed normally. Slot 124 sent an out-of-tool draft and declined to submit. No reply, no replacements, no credit. Charging the extra messages with `analyze.counts`, subtracting nominal closing for slot 124 only, adds 21 / 22 o200k / cl100k tokens to Sol full and 162 / 158 to Sol grouped. Adjusted o200k costs are 101.68 and 113.54 per correct respectively. Without slot 124 entirely Sol grouped would cost 72.15 and ternary would save just 7.34%. Keep all failures in the frozen comparison.
