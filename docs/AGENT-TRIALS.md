# Testing changes with agents

Apply this protocol to every language change and optimization, including syntax, semantics, code generation, CLI and agent instructions. A compiler-only change still needs agents using the affected operation. Test project tooling and documentation changes with the checks relevant to them. Record the decision in an ADR and measurements in the ledger.

## Before running

1. Name one hypothesis, a pinned baseline, the candidate and the failure conditions. State what should improve and what must stay unchanged. Keep a second task out of tuning.
2. Choose a representative use, a boundary case and an unrelated control. Freeze an independent executable oracle before showing the task to authors. Include target-specific behavior, errors and invalid inputs when relevant.
3. Give multiple fresh authors per variant the same task and access limits. Include GPT-6.3 Astra and GPT-6.2 Sol when available. Start without project history. Supply only the intended guide, relevant source and public interface. Separate authors from reviewers and the recorder. Vary one factor at a time where possible. Label combined changes and missing runs.

## During the trial

- Preserve each draft before validation, exact public tool responses, environment, tool versions, task and guide. Use a fixed retry limit. Keep failures and timeouts in the results. Keep credentials, private assets and unrelated context out of public evidence.
- Ask every author what they relied on, what was confusing and what they would change. Group recurring feedback. Verify each suggestion against a new trial before adoption. Retire briefs after exposure.
- Compare first-pass and eventual correctness, number of repairs, final source and total tokens spent per correct solution. Include failed sessions in the numerator. Track inputs, tool calls, replies, skill and retry costs separately. If telemetry is incomplete, publish the measured subset and exclusions. Count both o200k_base and cl100k_base using the same segmentation.
- Check emitted behavior and artifact sizes. Compare code or disassembly, build latency and runtime on matched inputs, including tails and the relevant architectures. Alternate order, retain raw samples and report variation and regressions. Use independent checks before timing. Byte-identical outputs establish equivalence for the measured case.

## Release decision

Block incorrect results. Investigate increased first-pass failures, token costs, build time, memory, runtime and code size separately. Adopt a change only for demonstrated benefits with explicit tradeoffs. A correctness fix can justify a cost. Record rejected alternatives and unresolved uncertainty. Repeat promising results on unseen tasks and independent hardware before claiming broad superiority.

The [alpha 8 study](../bench/alpha8/README.md) shows how the trial materials, feedback, controls and measurements fit together. Its exact tasks are for regression testing only.
