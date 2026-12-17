# ADR-0074 — Ship live sailing and test the watercolor mixer

Date 2026-12-17

Status Accepted

## Context

The owner expanded [the game brief](../demos/PIRATE_CREW.md) during the [independent build](0071-independent-game.md). Real-time combat, steering, deck conversations and a watercolor treatment change the workload for #46, #47, #48, #49 and #51. Preserve the [first voyage](0073-first-voyage.md) as a control.

## Decision

Publish the [live edition](../../demos/last-berth/README.md) as game v0.2.0 for Linux x86-64 and as one offline HTML file. The same agent built both against the frozen alpha 2 kit. Integrate the submission after independent gameplay and implementation reviews. Keep the 60 Hz simulation and procedurally drawn world in the host. Include a scripted native video recorder. Keep generated binaries and media outside Git.

Preserve the three original rules and apply [inline generation](0072-inline.md) to a fourth rule for the per-pixel wash. Keep object mode for the voyage rules. Preserve the earlier state header in the historical benchmark. Document both experiments and their limitations in the roadmap, design, READMEs and [ledger](../LEDGER.md).

Treat input as a choice on the last rendered scene. Filter additional touches, isolate practice, block accidental repairs and handle failed surface allocation. Show reload status, outline firing arcs, clarify offers and repairs, render the last frame in reduced motion and resolve simultaneous impact feedback. Keep Brace active for 127 ticks and preserve an existing longer ward. Include live motion, shots and timers in battle hashes.

## Alternatives

Keeping the submitted 1.7-second guard let a properly timed block expire during flight. Checking only end states missed differences during combat. Replacing the complete shading stage with biased unsigned arithmetic made the initial isolated wash slower in one trial and gave inconsistent timings in another. Limit the change to mixing and independently verify each channel. Keep the simpler automatic backend available because explicitly targeted AVX2 regressed on tiny calls.

## Evidence

Run the [live checks and timed controls](../../bench/helm/README.md) and `python3 -B -m unittest discover -s tests -v`. All 74 repository tests passed. Two reviewers reproduced a loss of five hull at the first warning on seed 7 with `1111.218;2.125;`. The revised game retains 18 hull. A second regression covers overlapping Brace and Sheltering Tide. Both shipped targets passed 65,536 pigment cases and agreed at 55,468 combat checkpoints. The Linux host passed ASan, UBSan and float-cast checks on the native suite and reduced-size win, with leak checks disabled. The offline browser run made no external requests. See [measurements](../../bench/helm/result.json) for all six samples per native mode.

## Consequences

The live replay grammar is specific to this edition. The old release remains available. Playback omits purely visual excursions. These trials support a narrow arithmetic interface and expose substantial host and rendering costs. They leave human playtesting, portrait diversity, further profiling and new blind skill trials open. The shipyard and local character model remain later experiments.
