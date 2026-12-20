# How people will review RillASM

## Compiler source is for people

**Human understanding is the primary design requirement for the Rust compiler.** Correctness is mandatory. A performance improvement cannot justify a change that a maintainer cannot understand, check or reverse. Apply this across the compiler, including the build, parser, type checker, optimizer, native backend and generated tables. The current Python implementation remains the reference during migration.

For each stage, require the following before making it the default.

- Use descriptive names, explicit types for distinct concepts, ordinary Rust control flow and small modules with one purpose. Prefer straightforward code over clever expressions. Avoid macros that hide control flow. Include readable expansions and a reproducible generator for generated code.
- Document inputs, outputs, invariants and error paths at each boundary. Carry file and source ranges through each transformation. Keep one small worked example showing what enters and leaves the stage.
- For each optimization, name the rule, list its preconditions, explain why it preserves behavior and include a counterexample where it must stay off. Keep the straightforward implementation as a comparison when practical. Allow reviewers to isolate and disable the transformation in a diagnostic build.
- Default to safe Rust. Isolate any necessary unsafe operation, document the caller obligations and why they hold, and test the boundary. Keep dependencies and build scripts reviewable. Record why new dependencies are needed.
- Have a human reviewer unfamiliar with the change trace an example, explain the key decision, find the relevant test and predict the result of a small change. Record confusion and revise the code. Require an independent correctness check against the written contract and test cases as well as comparison with Python. An automated style check or agent review cannot establish human comprehension.

## RillASM source is for agents

Preserve the compact source as the only editable program. Give people a read-only view they can expand, search, compare and trace back to exact source. The review feature is a design proposal. No new compiler command or syntax ships here.

| View | Question | Required evidence |
|---|---|---|
| Overview | What can this program read, change or call? | Entry points, inputs, outputs, state, external calls and unknown effects. Expand one function at a time. |
| Decisions | How can it reach this result? | Flowchart with labeled conditions, loop edges, early returns, calls and short-circuit paths. Preserve the selected source location when expanding. |
| Typed steps | What exactly does this expression mean? | Expanded pseudocode with parentheses, names, types, implicit conversions, wrapping, data dependencies, reads, writes and order guarantees. Show unspecified order explicitly. |
| Generated code | What did optimization change? | Before and after operations, rule and preconditions, backend and flags, actual assembly and available source mappings. Identify eliminated, fused or unmapped operations. |

Also offer a plain-text equivalent and a **change view**. Given two revisions, lead with changed conditions, effects and type conversions. For example, changing `x>127` to `x>=127` adds exactly byte 127 to the accepted set. Show the two expressions, both results on that input and the source locations. For larger domains label sampled differences as examples. Absence of a sample difference is not proof of equivalence.

## Trust requirements for a future generator

1. Extract a typed graph from the compiler's checked representation before optimization. Share compiler semantics with the generator. Avoid a second parser or a probabilistic explanation step. If type information is incomplete, report what is unknown. A callback with unresolved targets stays visibly unresolved.
2. Emit a versioned, canonical JSON document with stable node identities, source ranges, labeled edges and a source digest. Use deterministic traversal, sorting, escaping and layout. Pin compiler, target, settings, dependencies and renderer. Exclude timestamps, machine paths and random IDs. The same inputs must give identical bytes across clean builds in different directories.
3. Derive plain text and offline HTML from that document. Escape user source as data. Show a stale-source warning when comparing against different source. Basic review must never execute the program. Keep any sample execution opt-in and separate from static analysis.
4. Distinguish source decisions, observed execution and machine branches. A vector select can implement a decision with no conditional jump. Tie the assembly view to an identified build artifact. If exact mapping is unavailable, state that explicitly. Never invent business intent, variable names or missing edges.
5. Keep review generation opt-in. Confirm that enabling review leaves program behavior and emitted code unchanged. Measure build overhead, output size and navigation cost. For large programs show one region at a time with the number of collapsed nodes and any hidden effects.
6. Start with pure byte kernels, then functions, loops and calls. Test against independent inputs, malformed programs, deliberate diagram errors, reordered calls and real changes reviewed by people. Measure whether reviewers can find a planted mistake and identify its source faster and at least as accurately as with source alone.

## Try a compiler-derived byte review

The [Rust experiment](../../bench/byte-review/README.md) links a [flowchart, walkthrough and plot](../adr/0094-visual-review.md) to typed steps for one byte stream entry point. Try an input and compare two versions offline. The current parser supplies simplified operations and whole-line locations. See [ADR-0093](../adr/0093-byte-review.md) for the distinction between those values and the original source decisions.

## Follow an application or replay a byte

The [application explorer](../../bench/app-review/README.md) follows references in both directions. It can show assembly by source line and a separate heatmap of measured rule costs. The [byte replay](../../bench/byte-review/README.md#step-through-the-computation) adds reversible steps, logical buffer contents and a before-and-after check of one simplification pass. See [ADR-0095](../adr/0095-review-tools.md) for what the checks establish.

### Next human review trial

Give readers unfamiliar with RillASM two equivalent sets of short review tasks in counterbalanced order. Supply the source and a language reference in both conditions. Add the page in one condition. Ask each person to predict an output, find a planted boundary mistake and give a counterexample without agent help. Include a correct program to measure false alarms. Record first-answer accuracy, time to a correct answer, incorrect explanations and skipped tasks separately. Require at least equal accuracy and fewer seconds per correct review before claiming a benefit. Use unseen programs to check whether the result transfers.

## Try the hand-authored example

From the repository root on Linux x86-64, run the following command and open the resulting file locally.

```sh
python3 -B docs/review/rot13.py > rot13-review.html
```

This design example builds and runs only the bundled, exact [ROT13 demo](../../demos/rot13.rk). Use a trusted checkout. The chart and arithmetic explanation are hand-authored for this one expression. The [generator](rot13.py) checks all 256 results against an independent alphabet table and checks native output including empty input and a block tail. It obtains a separate assembly listing from the compiler. The offline page makes no network requests.

Choose **R** to follow 82 → 69, **A** to skip the second test, or **!** to see unsigned subtraction wrap. Switch views while keeping the same byte. This example demonstrates the interaction. Exact source-to-instruction mapping remains future work.
