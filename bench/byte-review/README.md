# Review one byte stream

This opt-in experiment accepts a single .rk entry point named main, either a byte map or a widened sum. A comparison requires the same mode on both sides. For a sum the output is **one byte's contribution**. Add contributions modulo 2⁶⁴ to obtain the total. The report compares results over all 256 possible input bytes. It makes no claim about native instruction sequences, execution time, or arbitrary programs.

## Try it

Run from the root of a trusted checkout with Python 3.10+ and Rust 1.63+ using the standard library. The generator runs the executable you supply. Build it yourself. Keep the executable and the reports in a scratch directory.

```sh
work=$(mktemp -d)
rustc --edition 2021 -D warnings bench/byte-review/evaluate.rs -o "$work/evaluate"
python3 -B bench/byte-review/review.py --evaluator "$work/evaluate" demos/rot13.rk > "$work/trace.html"
printf 'u64=x>=127\n' > "$work/after.rk"
python3 -B bench/byte-review/review.py --evaluator "$work/evaluate" demos/count.rk --compare "$work/after.rk" > "$work/change.html"
printf '%s\n' "$work"
```

Open the HTML files offline. In the first, choose 82 to follow R to E. Switch to **Typed steps** to inspect both selected and unselected values. The decision tree expands outer selections. A selection inside an arithmetic operand stays in its formula. In the comparison, only byte 127 changes its contribution, from 0 to 1. Use `--format text` or `--format json` for scriptable output.

Reports contain the full source snapshots. Verify the SHA-256 fingerprints before applying a report to a working file. Rebuild stale reports. There is no live connection to the working tree.

## Walk through the code

1. [review.py](review.py) reads ASCII source and uses the existing [parser](../../compiler/core.py). Its result is already simplified. For example, division by eight can become a right shift. An expression with identical alternatives can lose its condition. Only declaration line numbers survive.
2. The adapter numbers nodes in postorder. These IDs are local to a single graph. Each edge points to an earlier node. The following private input for [evaluate.rs](evaluate.rs) describes the high-byte counter.

```text
u64
load
const 127
> 0 1
```

3. Rust builds a 256-element table per node. A load enumerates every possible byte and a literal repeats one value. Each binary operation wraps to the declared width. A select chooses between already computed alternatives. All operations are pure. The last row holds the results. The review tool never compiles or runs the supplied RillASM program.
4. The adapter stores values as decimal strings to preserve every u64 bit in a browser. The JSON schema is experimental. It includes the source, typed edges, tables, results by root ID, changes, and fingerprints for the parser, renderer, adapter and evaluator binary. Reuse identical tools and input bytes for byte-identical reports. The [offline renderer](review.html.in) derives both views from those tables.

Storage scales with 256 times the number of nodes. Prefer small inputs. This is a local review aid for trusted projects. It does not sandbox the evaluator or authenticate a supplied report.

## Replay the checks

On Linux x86-64 with Git and GCC, use the same scratch directory to compare with the released compiler. The test harness builds and loads native code for four fixed, trusted demos only.

```sh
mkdir "$work/reference"
git archive v2.1.0 compiler rill demos | tar -xf - -C "$work/reference"
RILL_REFERENCE="$work/reference" python3 -B bench/byte-review/test.py -v
```

Without RILL_REFERENCE, tests use the current checkout for the native comparison. See [ADR-0093](../../docs/adr/0093-byte-review.md) for results, limits and follow-up work.
