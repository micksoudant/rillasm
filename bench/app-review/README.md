# Explore application source and native code

Run these commands from the root of a trusted checkout. Start with the [questions and gates](PLAN.md) and [decision](../../docs/adr/0095-review-tools.md). The default example is [The Last Berth](../../demos/last-berth). All views work offline. The HTML embeds **complete source files**, including comments. Review contents before sharing.

```sh
python3 -B bench/app-review/explore.py > game.html
python3 -B bench/app-review/explore.py --native --recorded > game-native.html
python3 -B bench/app-review/explore.py --native --measure > new-measurement.html
```

For another application, append relative paths to the .ra units and any .rk kernels in compiler order. Leave off both timing flags. Use `--json` to inspect the data directly. Keep the output separate from all inputs.

## Find a dependency

Choose **paint**. The right column lists referenced functions including **tick** and **render**. Open **tick** and follow **paint** back from the left column. The center box is the selected declaration. Other references include globals, types and constants. Shared lines can contain multiple declarations. This index uses the compiler's declaration and reference tracking. A reference can pass a function as data. It does not imply a call happened. Callback targets, host behavior and indirect effects can remain unknown. The static view alone does not run C type checking.

## Inspect the machine code

With `--native`, select **loadTest** and choose line 48 of app/api.ra. Each disassembly row shows the offset within .text, the containing symbol and the x86-64 instruction. The tool selects the line with the most associated rows initially. It uses GCC line records and can show copies from inlining. A compiler can move, combine or remove work. A missing row is inconclusive.

This mode needs Linux x86-64, GCC and GNU binutils. The [extractor](explore.py) builds a regular object, emits C through the compiler and builds a companion object with the compiler flags plus `-g1`. The two .text sections must match byte for byte. It disassembles the regular object's .text and associates each address with the companion's line record. These are relocatable instructions, before linking. Only matches to supplied .ra lines count. The compiler does not supply these records for .rk expressions. The object and .text hashes identify the build. Input fingerprints use text normalized to LF line endings.

## Read the timing heatmap

The `--recorded` option embeds the [published samples](trial.json) after checking source and harness hashes. The `--measure` option explicitly compiles and runs the [fixed benchmark](rules.c) against the bundled rules. Neither runs the game. The latter requires a trusted checkout. Neither timing option accepts custom input paths.

The three array kernels use repeating inputs in separate arrays. The harness verifies independent scalar expectations at lengths 0–65 and all timed sizes. For each size it warms up once, then rotates the order across nine rounds. Each sample times a batch of calls with a monotonic clock, including loop overhead and storing the result. Divide elapsed nanoseconds by calls and elements per call. Inspect the minimum and maximum by selecting a cell. The process is unpinned and sample variance can be large. The game's scalar helpers and rendering costs are outside this measurement.

## Reproduce the checks

```sh
python3 -B bench/app-review/test.py -v
python3 -B bench/app-review/browser_test.py
```

The latter check uses Chromium with a temporary local profile. The [byte viewer](../byte-review/README.md) provides stepping, logical buffers, simplification and the reader exercise.

## Role-play a release review

```sh
python3 -B bench/app-review/explore.py --roleplay > combat-review.html
```

Open the file offline. You are the game designer reviewing a fictional report of combat stutter. Explore **Used by**, choose the function involved in a duel, predict the hull after a hit and decide what to tell the team. Both decisions lead to a debrief. **Exit to explorer** restores your previous declaration and navigation history. The exercise stores no responses and makes no network requests.

The exercise uses the recorded timings by default. Add `--native` for line mapping or `--measure` to replace the recorded trial with a local benchmark. Matching demo reports with a timing table also offer a **Role-play a combat review** button. The scenario is tied to specific versions of the demo files. If those change, recheck the narrative, graph, answer and tests before updating the expected hashes in [explore.py](explore.py).

See [ADR-0096](../../docs/adr/0096-roleplay.md) for the simulated review that motivated the labels. The fictional player report is part of the exercise. No frame stutter was measured.
