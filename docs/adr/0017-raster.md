# ADR-0017 — Check rectangular fills once and reuse ridge heights

Date 2026-12-17

Status Accepted

## Context

Measured [Skylark](0006-skylark.md) frame time had regressed against the earlier game. [Issue 22](https://github.com/micksoudant/rillasm/issues/22) applies the [base language gate](0015-syntax-gate.md) to the graphics priority from [the 1.0 roadmap](0010-road-to-1-0.md). The profile placed hills or ridge in 1,194 of 1,780 CPU samples. Packed color fills repeated bounds checks and index arithmetic in inner loops. Existing snapshots and video skipped input and physics.

## Decision

Keep four-argument fill32 unchanged. Accept the existing word offset, width and color followed by row pitch and height. For an empty rectangle only validate start at or before the whole-word limit. Otherwise require pitch at least width, check the first row fits and require height minus one at most (remaining words minus width) divided by pitch. This proves each row fits before any write, even for maximum u64 inputs. Evaluate operands once. Use byte-safe stores, an explicit single-column path for little endian, and a byte-wise fallback. Include [the helper](../../skills/rillasm/scripts/raster.h) only when needed. Keep the skill references and installed copy synchronized after verifying the previous copy against 643bb2f.

Use the [new operation](../../skills/rillasm/references/apps.md) for clipped rectangles, highlighted edges and vertical ridge spans. Walk near to far, retaining the visible boundary per column and reusing adjacent heights. Validate both frame and background extents before copying only the visible upper rows. Replace hexadecimal integers with decimal and pack glyph rows into five bits while returning the original byte-spaced values. Keep all C signatures, controls, timing modes, original colors and output bytes.

## Alternatives

An initial ordinary inline helper improved the frame median by 47.3% but builds took 29.2% longer and linked text grew 27.3%. Rechecking every row retained inner-loop branches. Disabling inlining globally or lowering optimization reduced some compile times at the expense of runtime. Forced inlining of the small helper plus the column path recovered compilation and code size with smaller frame gains. No global flag changes. A screen with unsigned periodic ridge arithmetic reached 29.6 µs against 31.4 µs for the simpler game on that run. It duplicated terrain logic with different arithmetic and was not validated for arbitrary signed inputs. Keep the simpler algorithm. The chosen variant wins on both measured axes against the previous game.

One candidate initialized each column lazily and skipped a height equal to 252. It passed the replay but failed at t=151864, pixel (0,189). Initialize every column to 252 first and retain this case and two offsets in the [independent oracle](../../bench/sky/hills.py). A separate review also caught that a shortened copy alone would accept a short background. Use checked slices to retain the full extents.

## Evidence

See the [reproduction guide](../../bench/sky/README.md), [results](../LEDGER.md) and [independent gameplay model](../../bench/sky/states.py). Median frame time fell 41.7% and 44.1% on two logical CPUs. Across the same comparisons, authored source fell by 189 o200k_base tokens while compact source fell by three. Agent cost remains unmeasured. An independent evidence recorder checked both sessions, the initial helper, all 1,200 benchmark frames, source identities and token counts.

All 85 unit tests passed. The [memory tests](../../tests/test_raster.py) checked 5,005 layouts per route on native x86-64 and emulated AArch64, each with normal and forced fallback byte order handling. Native invalid calls trapped without partial writes to shared memory. Prior 59 assembly samples were identical on their archived inputs. Pin the snapshot digest and keep the original app for the earlier evidence audit. Correct the benchmark replay harness to pass application flags with --args.

## Consequences

The [revised renderer](../../apps/skylark.rill) uses 3,840 bytes for per-column positions. Its linked code is 352 bytes larger than the previous build. Keep game timing distinct from physical latency and scripted headless ARM execution distinct from SDL on ARM. Keep this release gate open for agent usability and balanced peer trials. No evidence here establishes a universal rendering speedup.
