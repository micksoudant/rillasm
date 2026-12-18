# Alpha 9 · Can agents skip callback temporaries?

A callback can change while its arguments are being evaluated. The compact expression `active(pull(),pull())` must select the current operation before either read. Ordered callbacks make this spelling safe in alpha 9. The [language guide](../../docs/APPLICATIONS.md#callback-selection-since-alpha-9) gives the boundary. [ADR-0083](../../docs/adr/0083-callback-order.md) records the release decision.

## Design

We asked whether typed capture could remove manual sequencing without introducing syntax, more repairs or different optimized code. Wrong results block adoption. Compare three costs separately, including the guide, the submission and the object code. The comparison pins [alpha 8](https://github.com/micksoudant/rillasm/tree/b2bf1ee65a47cec912426e6a305869cbf38566f4). Both compilers use the same underlying toolchains.

Thirty independent sessions received only a working directory, [the common brief](brief.txt), a guide and one task. Suffix 1 denotes GPT-6.3 Astra, 2 GPT-6.2 Sol. Each opaque submission saved one draft and returned a diagnostic, first mismatch or PASS. The limit was three submissions. The [oracle](verify.py) for each task was fixed before that task was exposed. It links separate supplied and submitted units, checks exact outputs and read counts across 256 seeds on Linux and WebAssembly, and tests independent arithmetic. It samples squares for `area`, including the maximum. This does not exhaust input pairs.

| Arm | Difference | First try | Source | Counted tokens |
|---|---|---:|---:|---:|
| A | Alpha 8 | 4/4 | 220 | 2,340 |
| B | Ordered prototype, same guide | 4/4 | 225 | 2,345 |
| C | Added callee-first rule | 3/4 | 173 | 2,405 |
| D | Showed `if` and named fields and elements | 4/4 | 176 | 2,352 |
| E | Condensed guide and hardened pointer handling | 4/4 | 171 | 2,283 |

The table covers [dispatch](dispatch.txt) and [switch](switch.txt) on o200k_base. A and B authors manually saved values and asked about callback order, syntax or capturing mutable mappings. C made the short spelling discoverable but a Sol author omitted parentheses after `if`. D added the example and clarified coverage. Its 331-token guide offset the source savings. The E guide costs 315 tokens against 317 in A. E includes compiler fixes for pointer expressions uncovered by regression tests and review. All final files were replayed with the final compiler except A, which ran on alpha 8.

[Radio](radio.txt) was first tested with A and D. E authors used a separate index and spent 96 source tokens versus D's 82. The shorter E guide still saved 18 counted tokens across the two radio sessions compared with D. [Ports](ports.txt) was reserved for A and E. Source fell from 144 to 109 and counted tokens from 1,256 to 1,217. Both authors wrote the field call directly. Recurring questions involved integer promotion, changing callbacks, indexed calls and skipped branches. No counting of a session as independent evidence for a new design after its brief was used in tuning.

| Eight matched sessions per endpoint | Alpha 8 | Alpha 9 |
|---|---:|---:|
| First pass and eventual success | 8/8 | 8/8 |
| Final source, o200k / cl100k | 484 / 480 | 376 / 372 |
| Counted tokens, o200k / cl100k | 4,802 / 4,792 | 4,678 / 4,652 |

[Counts](tokens.txt) include the guide, common brief, task, every draft and each reply as separate strings. Directory prefixes, shell wrappers, tool metadata, reasoning and feedback were unavailable or excluded. This partial count cannot establish total billing or general reliability. [All drafts and responses](trials.json) include the single retry. The compiler alone in B did not reduce writing cost. Sample size and changes combined in E limit attribution.

## Code generation and timing

Replaying **the same eight compact E programs** on both compilers isolated the language effect. The [cross check](cross.txt) lists rows, native mismatches and WebAssembly mismatches. Under alpha 8, native GCC disagreed with the desired order on 1,932 of 3,072 rows. That order was previously unspecified. Under alpha 9 both targets matched every row. Rows repeat across authors and are not independent trials.

All 30 final answers passed Linux and WebAssembly at O1 and O3. The [optimized objects](replay.txt) and [AArch64 objects](arm.txt) were identical across 24 matched pairs of manual and compiler sequencing. QEMU ran the AArch64 answers. No runtime speed claim follows. [Record arguments](record.txt) from 8 through 4,096 bytes also yielded identical x86-64 objects at O1 and O3. Columns give record bytes, optimization, then GNU size text bytes and GCC stack usage for each version. The 4,096-byte case used 16,432 bytes at O3 in both versions. Use pointers where copying large values is inappropriate.

[Build samples](build.txt) are milliseconds for one fresh native-plus-Wasm invocation, no receipt, alternating order for eight pairs per radio author on logical CPUs 4 and 6. The median rose from 204.38 to 211.77 ms. Ranges were 163.67–297.70 and 157.03–303.97 ms. A [run overlapping other builds](concurrent.txt) favored the candidate. Treat speed as unresolved. See the [ledger](../../docs/LEDGER.md) for the controls.

## Reproduce

Use the repository root, an alpha 8 checkout at `$BASE`, Python 3.14, GCC 16.2, Clang and wasm-ld 22, Node 26, js-tiktoken, AArch64 GCC and qemu-aarch64-static. Measurements used a Linux x86-64 Ryzen 9 7940HS. Adjust CPU affinity on other hosts.

```sh
node bench/alpha9/count.cjs
python3 -B bench/alpha9/replay.py "$BASE/rill"
python3 -B bench/alpha9/cross.py "$BASE/rill"
python3 -B bench/alpha9/arm.py "$BASE/rill"
python3 -B bench/alpha9/record.py "$BASE/rill"
taskset -c 4,6 python3 -B bench/alpha9/build.py "$BASE/rill"
```

Retire all four tasks from fresh author trials. Keep them as regression inputs.
