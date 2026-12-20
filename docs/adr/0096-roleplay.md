# ADR-0096 — Role-play a human release review in the application explorer

Date 2026-12-20

Status Accepted

## Context

The owner wanted to role-play a person using the [visualizer](0095-review-tools.md). The design question is whether a reviewer can trace an actual game rule and tell which conclusions the timing table supports. A simulated reader can find confusing labels. Establishing a human comprehension benefit requires human participants.

## Decision

Add an [optional offline exercise](../../bench/app-review/README.md#role-play-a-release-review) for The Last Berth. The reader plays a game designer responding to a fictional request to rewrite combat after reports of stutter. Use the actual reference graph, rule and recorded or local benchmark. Let the reader try another answer, request a hint, choose either verdict and return to the explorer. Explain how each scalar helper and array kernel relates to its rule. Identify array measurements above the table and display their actual entry point names.

Guard the authored scenario with source fingerprints. Keep it separate from custom reports, the timed reader pilot and the compiler. No scoring, storage or live model is required.

## Alternatives

A generated explanation might attribute a stutter to the wrong function. A quiz detached from the explorer would give no practice following references. A scripted simulation gives repeatable feedback while letting the reader explore freely. Keep the hypothetical stutter distinct from measured data.

## Evidence

One independent AI reviewer received selected screenshots from the previous viewer and the scenario, without implementation sources or session context. They identified the rule, predicted 12 remaining hull and recommended measuring actual frames. They flagged the mismatch between the helper name, formula and timing row. The screenshots were selected in advance, so this says little about unaided discovery. See the [ledger](../LEDGER.md).

The [native regression](../../bench/app-review/test.py) builds a caller for the actual scalar helper with hull 18, power 14 and guard 8 and checks for 12. Tests reject stale exercise inputs. The [browser test](../../bench/app-review/browser_test.py) covers a wrong caller, a damage-versus-hull mistake, both verdicts, replay, returning to the previous selection and opening paint. Initial layouts were inspected at 390 and 1280 pixels.

## Consequences

The exercise teaches evidence limits and does not measure comprehension or gameplay performance. A future change to combat or the fixture requires deliberate review of the exercise. The existing byte pilot remains independent. Removing the exercise has no effect on generated machine code.
