# RillASM roadmap

[Milestone](https://github.com/micksoudant/rillasm/milestone/10) · [Decision](adr/0052-clean-slate.md) · [Ledger](LEDGER.md)

## Release gates for 2.1–2.4 · 2026-12-20

[ADR-0088](adr/0088-release-gates.md) sets the order for [milestone 10](https://github.com/micksoudant/rillasm/milestone/10). The [2.1 decision](adr/0090-batch-client.md) adds an optional guide and Python batch client. See the [release notes](releases/2.1.0.md), [author study](../bench/matched21/README.md), [profile](../bench/build21/README.md) and [build trial](../bench/batch21/README.md). The current engineering target is 2.2. Continue defect triage throughout.

| Release | Evidence required to ship |
|---|---|
| 2.1 · Agent effort and builds | Run the [matched study](#decision-for-21) against the original tag and optimized Rust. On fresh work and a separate holdout, require lower visible tokens per correct solution on both encodings for a guide change, without fewer first-pass or eventual successes. Report discovery, first use, handoff and cumulative edits separately by model. For build changes demonstrate repeatable clean or edited-build savings against the same source, check unchanged and invalidated outputs, and explain any losses. |
| 2.2 · Correctness and diagnostics | Reproduce and classify bounds, lifetime, width and evaluation-order failures. For each fix require a reduced regression, an independent oracle for defined results, differential replay across optimization levels and a valid near miss. For diagnostic improvements show fresh authors recover without newly rejecting valid code. Document remaining unsafe cases. |
| 2.3 · Installation and portability | From a clean source release verify install, check, native build, link and execution with a C caller and negative cases. Publish a matrix with OS, CPU, toolchain, logs and failures for Linux x86-64, Windows, macOS and ARM64 where available. Require a real native pass for every advertised host. Label cross-build, emulation and untested cells separately. |
| 2.4 · Reuse and application performance | Test a shared module or library in two independent non-game programs. Verify exported ABI, dependency invalidation and results. Profile parsing through linking, runtime, emitted instructions and vector tails before changing a backend. Require a replicated benefit over existing composition on held-out work with matched optimized peers and measured size and memory costs. Prefer existing syntax. |

For each version, preserve the [2.x contract](STABILITY.md) and its unchanged 2.0 fixtures. Run the full suite and affected experiments from the proposed release. Block silent wrong code. Require [fresh author trials](AGENT-TRIALS.md), independent review, a separate recorder’s [ledger](LEDGER.md) entry, indexed decision and release notes. Keep failed attempts, raw samples, missing telemetry and unresolved regressions visible. Verify pushed main and each fresh release tag against the tested commit before proceeding. No performance generalization from a single host.

### 2.2 progress · 2026-12-21

[ADR-0097](adr/0097-interface-repair.md) improves recovery from a changed kernel interface. [Three repairs](../bench/width22/README.md) preserved native output and saved a signature lookup. This covers one diagnostic. Leave 2.2 unreleased pending the following work.

1. Reduce suspected arithmetic or ordering failures to public, standalone inputs. Check expected values independently, including mixed widths, boundary coordinates and state before and after a save round trip. Agreement between two backends alone can miss a shared error in the program.
2. Classify bounds and lifetime failures against the documented guarantees. Keep a passing near miss beside each rejection and document remaining caller obligations.
3. Re-run the compatibility and native tests on the release candidate. Preserve failed attempts and unresolved regressions in the release evidence.

### Compiler migration to Rust

[ADR-0091](adr/0091-human-review.md) makes human understanding and auditability the first design requirement for the Rust compiler. Require a human walkthrough before each stage becomes the default. See the [review checklist and interactive example](review/README.md). RillASM programs stay compact for agents. The migration can span releases. Preserve the Python compiler as a runnable differential reference and keep its default path until a replacement qualifies.

1. In 2.1, measure startup, loading, checking, emission and external tools separately. Pin reference outputs, failures and public interfaces. Distinguish Rust as a peer language from Rust as the compiler implementation.
2. Port one bounded stage behind an opt-in comparison path. Use idiomatic types, descriptive names, small modules and explicit error handling. Document invariants and review for clarity. Prefer safe Rust and justify any unsafe boundary.
3. Compare each increment with Python and independent oracles on valid, malformed and generated cases. Cover source spans, diagnostic codes, ABI, ordering, arithmetic and object behavior. Keep reduced disagreements. Resolve specification conflicts before switching.
4. Repeat clean and incremental builds, peak memory, runtime, emitted code and fresh author tests on representative applications. Include the cost of building and installing the compiler itself. Switch defaults only after parity, measured tradeoffs and a tested rollback. Retain the pinned Python reference for regression testing.

### Human review of compact programs

Investigate deterministic, compiler-derived views of the same program, from an overview to a decision flowchart, explicit typed steps and generated code. Begin with byte kernels. Compare revisions and link each finding to source. Require reproducibility, independent behavior checks and human comprehension trials before adoption. Keep the normal build and agent workflow unchanged. The [ROT13 prototype](review/README.md#try-the-design-today) is a worked example only.

## Engineering and outreach · 2026-12-20

[ADR-0087](adr/0087-outreach.md) ties the first outreach campaign to practical engineering work. The 1.x releases preserve the earlier prototype. **2.0.0 is the first stable release of the redesigned language on Linux x86-64.** The [2.x promise](STABILITY.md) stays in force. A release number does not demonstrate adoption or performance.

| Stage | Engineering | What readers can try or verify |
|---|---|---|
| 2.0.x · now | Reproduce reported defects, protect defined behavior and keep the original fixtures passing. | [Run a four-byte counter](../README.md#run-it), ask an agent to change its boundary, then check the expression independently. |
| 2.1 · first use and repeat edits | Measure guide discovery, multi-file changes, clean builds and incremental builds. Test smaller instructions and targeted context separately. | Reproduce [the first cost study](../bench/author-cost/README.md). Publish matched tasks, failures, sources, tools, versions, raw samples and limitations. |
| Next · safety and distribution | Prioritize recurring diagnostics and memory errors. Validate packaging and native targets independently before extending support. | Turn a reported problem into a tested fix. Document which systems actually ran the release. |
| Later · larger applications | Evaluate module interfaces and reusable libraries on actual programs. Profile vectorization and build bottlenecks before adopting a new backend. | Rebuild a representative application, compare like-for-like work and invite independent replication on different hardware. |

### First field trial

The proposed 14-day pilot starts with the first approved outreach activity. Try the agent exercise first, then a tutorial on widening. Track **5** distinct external first runs with version, command and result, **3** people completing their own independently checked edits, **2** returning for a different task on a later day and **1** distinct external contribution such as a reproducible issue or regression test. These are goals. Exclude our own tests, copied answers and duplicate reports. Keep reports voluntary, exclude personal information and leave unknown counts unknown.

Outreach records which step failed. Engineering reproduces with version, target, command, input and expected versus actual output. Pause an affected demonstration on a confirmed compiler error, add a reproducer and an unaffected control, and prioritize a patch. Prioritize a setup or documentation obstacle after two independent reports. Review on days 7 and 14, recording reproduction status, verified revision, released version and next retest separately. Follow [the contribution guide](../CONTRIBUTING.md).

### Decision for 2.1

The [one-task pilot](../bench/author-cost/README.md) found smaller source and higher first-use token cost. The next test asks when guide discovery or reuse changes the outcome. Keep published exercises and all exposed pilot tasks out of the blind pool.

1. Freeze unseen matched work before recruitment. Cover a new implementation, a multi-file repair, a handoff and a subsequent edit in the same project. Include a width boundary, an unrelated control and hidden negative tests. Record task hashes, tool versions, model assignments, stopping limits, CPU, build flags and permissions.
2. Run fresh Astra and Sol sessions for RillASM 2.0.0 and optimized Rust. Give both languages the same discovery options and count what authors actually request. Evaluate a separate RillASM candidate against 2.0.0, varying one factor at a time. Follow the [agent trial protocol](AGENT-TRIALS.md).
3. Report first-use cost separately from cumulative cost after follow-up edits. Divide all measured tokens, including discovery, tool I/O, failures and repairs, by correct solutions. Report zero successes without a ratio. Publish both tokenizers, missing telemetry, first-pass accuracy, elapsed time, memory, object size, build and execution distributions.
4. Prefer lower cost per correct solution on unseen work with no loss of correctness or first-pass reliability. Investigate runtime and build regressions separately. Keep the existing behavior when evidence is inconclusive. Require independent hardware evidence before generalizing speed claims.

## Stable core · 2.0.0 · 2026-12-18

[ADR-0086](adr/0086-stable-core.md) establishes the [2.x compatibility policy](STABILITY.md). Keep the documented language steady. New work should reduce total agent cost, remove incorrect results and improve builds and execution while preserving defined behavior. The dated alpha decisions below describe earlier experiments.

| Next work | Acceptance test |
|---|---|
| 2.0.x correctness | Replay the frozen public tests, add a reproducer and independent oracle for each fix, and check full builds in a clean source release. |
| Native build time | Separate process startup, parsing and GCC costs on real edit traces. Repeat against Rust object builds and verify identical semantics. |
| Generated code | Investigate why two equally short weighted sums emit different object sizes. Measure runtime across varied data and lengths before selecting a rewrite. Repeat span and clamp comparisons with tuned peers. |
| Agent discovery | Try unfamiliar multi-file repairs with both models. Count guide selection, compiler queries, source, commands and retries per correct solution. Compare a comparison-mask example with the current kernel card on unseen tasks. |
| Independent evidence | Repeat on another physical CPU before generalizing speed claims. Keep open research in #46–51 distinct from the stable language commitment. |

## Historical direction · alpha 11 · 2026-12-18

Continue designing for new native programs. [ADR-0085](adr/0085-native-authoring.md) closes the current experiments on arithmetic guidance and command startup. No stable syntax promise, port, game workload or earlier application limits the next language change.

| Open decision | Evidence needed before building on it |
|---|---|
| Should the compiler choose instructions or supply automatic project context? | Fresh agents complete unfamiliar multi-file edits from a real brief. Compare search and context options while charging selection, flags, retrieval, errors and retries. The supplied-guide trial saved 163.5 o200k tokens per session on average. Measure whether discovery consumes that saving. |
| Should widths or diagnostics change? | Collect silent errors on unfamiliar mixed-sign and conversion tasks with hidden tests. Compare typed diagnostics and explicit width syntax against the short native card with deliberate wrapping and widening controls. |
| Should the compiler move out of Python? | Split source loading, typing, code generation, process startup, native compilation and linking on representative edit traces. Compare checked bytecode and batch operation. Prototype a replacement only for a measured bottleneck. |
| Should code generation specialize by buffer length? | Repeat randomized length and alignment tests on a second CPU. Include single-byte calls, full streams and code size. The current unrolling experiment changes direction across lengths. |

## Alpha 10 decision · 2026-12-18

Keep the native-first criteria from [ADR-0083](adr/0083-callback-order.md). The [byte-distance study](../bench/alpha10/README.md) demonstrated a native speedup for expressions agents already wrote. Test other finite-domain rewrites only against measured misses. Avoid growing the instruction guide to teach optimizer patterns.

1. **Native authoring and arithmetic.** Compare compact application instructions with and without explicit mixed-width examples against the general guide. Test overflow, carry, signed subtraction, wrapping, products and a separate control. Consider a diagnostic or breaking width change if agents still produce silent errors. Include build flags, retries and the cost of choosing a guide.
2. **Build costs.** Measure startup, preparation, parsing and native toolchain costs separately. Do not generalize the savings from bypassing GCC on one reduction to all builds.
3. **Runtime decisions.** Investigate size-dependent loops only with alignment and mixed-size controls. Prioritize programs where the new author trials leave a measurable gap. Re-test on independent hardware before claiming broad transfer.

## Alpha 9 decision · 2026-12-18

[ADR-0083](adr/0083-callback-order.md) supersedes earlier release criteria tied to old syntax, game migration and target parity. Optimize for new agent-written programs on Linux x86-64. Permit breaking changes. Record the intended behavior, measure its cost, and migrate old applications separately only if useful. Keep historical comparisons pinned to their own versions. Earlier entries below are history.

The [callback trial](../bench/alpha9/README.md) removed manual sequencing costs with identical optimized objects. It also exposed an important distinction. A 22.3% reduction in final source tokens saved only 2.6% once the measured instruction and reply costs were included. Prioritize cost per correct answer.

1. **Native code.** Try a direct SSE2 byte absolute-difference reduction on fresh inputs. Require an independent full-domain oracle, guarded tails, fallback checks for near misses, disassembly, repeated runtime and build timings. Check that unaided agents can reach the fast path.
2. **Arithmetic design.** Compare current promotions, focused guidance and a stricter width rule. Include deliberate widening, wrap, full products and signed boundary errors. Permit changes to spelling and semantics. Reject silent truncation and count repair costs.
3. **Authoring cost.** Capture tool call text as well as guides, drafts and replies on unseen tasks. Test compact instructions on queries and multi-file edits before adding a new query or syntax. Require several fresh agents and a reserved task.
4. **Build time.** Profile fresh and prepared native checks and builds. Separate CPU work from elapsed time, linker costs and host load. Prioritize measured bottlenecks before choosing a replacement compiler architecture.

## Alpha 8 decision · 2026-12-18

The [direct-call experiment](../bench/alpha8/README.md) justified specifying left-to-right argument order for named fixed-arity functions. The compiler stays in Python. Use the [agent trial protocol](AGENT-TRIALS.md) for every language change and optimization.

### Next experiments

1. **Portability and feedback.** Compare explicit guidance, diagnostics and typed sequencing for callbacks, variadic imports and other unsequenced expressions. Include an early return, a function imported from another unit and a negative control where reordering must never occur.
2. **Arithmetic.** Compare explicit narrow casts with a diagnostic for likely unintended promotion. Measure correct byte wrap, wider sums and signed boundaries together. Preserve intended widening.
3. **Agent cost.** Test unrelated larger tasks with fresh sessions, full tool transcripts, build flags and incomplete files. Compare baseline and candidate without changing the guide and compiler together. Keep the existing tasks for regression only.
4. **Generated code.** Measure the cost of sequencing on record-heavy calls, optimized assembly and stack usage. Repeat the paired-build and native frontend profiles on another machine before deciding on a rewrite.

## Alpha 7 decision · 2026-12-18

The [results](../bench/alpha7/README.md) support better recognition of existing expressions, fewer allocation costs on asset literals and stronger static checks. [ADR-0081](adr/0081-frontend-and-lanes.md) keeps the current compiler as the reference. The next choices need controlled experiments.

### What would justify another compiler?

RillASM already compiles kernels to assembly and applications through C11. A native implementation of the compiler itself would change build and query costs. Faster generated programs require better code generation, regardless of which language implements the compiler.

| Next decision | Experiment | Adoption evidence |
|---|---|---|
| Replace part of the Python frontend? | Measure reading, lexing, parsing, semantic checks and emission separately on a large asset project and a code-heavy project. Compare prepared, batch and fresh processes. | Prototype one native stage only if it accounts for a large fraction of elapsed time. At 25% of total latency, making that stage 4× faster can save only 18.75% overall. Require replayable source spans, diagnostic codes, ABI and output parity. |
| Change paired builds? | Repeat on an idle second machine with generation, both drivers, assembly, linking and packaging timed separately. Include separate parallel processes, warm receipts and a single source edit. | Show repeatable end-to-end wins, bounded peak memory and correct invalidation. Retain the current option until then. |
| Expand direct assembly? | Freeze one hot application operation, compare current output with a small typed intermediate representation and a direct implementation on two CPUs. Include scalar and vector tails and optimized peer baselines. | Require runtime gains on unseen inputs without weakening ordering, wrapping or floating-point semantics. |
| Change syntax or the skill? | Run unseen multi-file tasks with both requested models. Count source, discovery, instructions, replies and repairs separately. | Require fewer total tokens per correct edit without sacrificing first-pass accuracy. Returning the same context faster gives no token savings. |

## Alpha 6 reassessment · 2026-12-18

The [decision](adr/0080-paired-targets.md) and [measurements](../bench/alpha6/README.md) support shipping paired builds as an option. Outputs stayed identical. The new option lost to two concurrent alpha 5 invocations in all four control pairs. Warm rebuilds remain over the one-second target at the median. On real camera and grip queries, latency improved while the amount of source an agent reads stayed the same.

### Alpha 7 priorities

| Order | Experiment | Decision rule |
|---|---|---|
| 1 · Correctness · #46, #51 | Test record member arrays, aliases, wrapping indices, nested aggregates and one-past addresses against independent native and WebAssembly expectations. Generate valid programs before mutating them. | Keep every reduced failure. Require matching results for defined behavior, no false rejection of valid pointers and no stale output after errors. |
| 2 · Build cost · #47, #50 | Time a changed source, a changed asset and an unchanged build separately. Break down generation, parsing, preprocessing, compilation, linking and packaging. Investigate the parallel control loss with per-target timestamps, a second machine and peak memory measurements. | Only cache a measured bottleneck. Prove invalidation on content, flags and tool changes. Recheck the one-second warm target and publish CPU losses. |
| 3 · Agent cost · #48, #50 | Run new multi-file repairs with incomplete input, ambiguous names and missing callers. Compare query output with search and full files. Count prompts, tool calls, diagnostics and retries. | Require lower median total cost per correct solution without lower first-pass success. Repeat with Astra and Sol when available. |
| 4 · Runtime · #47, #49 | Test missed vector paths on previously unseen expressions and a fused pixel pipeline. Compare direct, GCC, Rust and Go with identical inputs and independent oracles. Profile game geometry, upload and GPU work separately. | Require correct tails, preserved ABI and wins beyond redundant identities. Keep backend defaults until replicated on another CPU. |

Defer syntax expansion, persistent services and embedded asset formats until these trials establish a need. Preserve the existing game kit as a control. The next release can be evaluated on isolated copies before migration.

## Alpha 5 reassessment · 2026-12-18

The [alpha 5 decision](adr/0079-application-iteration.md) and [evidence](../bench/alpha5/README.md) set the priorities below. Older experiments and proposals follow for comparison. Treat 100× as a stretch target for a named workload. Measure task success, total agent cost, builds and runtime independently.

| Order | Work for the next release | What would justify shipping it |
|---|---|---|
| 1 · Correctness and repeatability · #46, #51 | Test inferred extents, array members, unsigned index edge cases and cross-target diagnostics. Add generated valid programs and targeted invalid mutations. Check clean and reused outputs on a second machine. | Preserve all existing replay and ABI checks. Every confirmed wrong result gets a reduced test. Block silent wrong code and stale receipts. |
| 2 · Iteration · #47, #50 | Compare edited-file and no-change rebuilds on the same core. Measure frontend, generation, assembly, linking and packaging separately. Try reusing asset generation and overlapping independent target builds in the build tool. | Beat the current one-pass release recipe in matched trials. Target a sub-second warm full build on a controlled host. Show invalidation for source, header, mesh, shader, flags and tool changes. |
| 3 · Agent handoffs · #48, #50 | Freeze unseen tasks. Compare name search, whole-file and compiler queries. Include discovery, callers, ambiguous names, stale edits, retrieval limits, tool text and retries. Retest the compact guide with fresh agents. | Reduce median tokens per correct edit with no drop in first-pass success. Repeat with the requested Astra and Sol models when independently available. |
| 4 · Runtime · #47, #49 | Repeat unsigned clamps on a second CPU, including max and short tails. Compare fused and tiled pixel pipelines with independent scalar oracles. In the game, profile upload, drawing and presentation separately on hardware. | Promote a default only with stable benefits across unseen inputs and a bounded size cost. Separate geometry speed from displayed frame rate. |
| 5 · Reusable data · #49 | Prototype immutable asset ranges, array length queries and ordinary vector helpers. Compare their total cost against generated source and a small library. | Require a second workload, unchanged decoded data and measurable improvement in author effort, latency or memory. Preserve ordinary host call effects. |

Keep a general syntax redesign, new script runtime, permanent editor service and graphics-specific instructions behind these experiments. Prioritize smaller source queries and measure the cost of each correct change. The game prototype remains a control for narrow queries. Release status, actual switches and limitations are in [Applications](APPLICATIONS.md).

### Earlier baseline and research backlog

The first baseline compiles compact expressions directly to typed operations. It can build two complete byte filters, a streaming counter and a sum of squares. Prioritize a wider range of correct programs per token. The language can change freely. Preserve experiments and failure cases so that each change can be evaluated.

## Agent token budget

[ADR-0060](adr/0060-example-guide.md) selects the 103/102-token example guide after testing [competing syntax and teaching options](../bench/author/width/examples/README.md). Keep the current basic grammar open to revision. Reuse none of the retired authoring tasks. Compare the next alternatives with a fresh control and an independent reviewer.

[ADR-0061](adr/0061-expression-edits.md) adds compiler-checked expression edits after [three blind comparisons](../bench/edit/README.md). [ADR-0062](adr/0062-extrema.md) adopts unsigned extrema. Test sparse changes on unfamiliar modules next. Require discovery of the right target, preservation of untouched behavior, stale-base detection and open-ended error recovery. Include all retrievals and charge any failed batches. Compare the `--only` query with whole-module retrieval and a grouped-only control.

## Priorities after adversarial review

[ADR-0065](adr/0065-adversarial-review.md) keeps the current syntax as the control for new experiments.

1. **Keep fast functions fast when the file grows.** The [mixed export probe](../bench/review/README.md) shows a 4.00–6.93× slowdown on a 64 KiB reduction after adding an unrelated declaration. The [first alpha](adr/0067-alpha-mixed.md) selects each backend independently and checks every export with the same caller. Replicate these timings on another CPU.
2. **Measure real edits in parallel.** Compare search, current source and scoped signatures. Include ambiguous targets, stale files, actual tool messages and retries. Defer persistent services until this identifies a concrete cost.
3. **Test composition before adding syntax.** Compare two existing declarations with a typed intermediate, including cases with several consumers. Require each stage to preserve wrapping and shift semantics.

**Move beyond single expressions.** The [energy demo](../bench/energy/README.md) adds a second widening reduction and [optional AVX2](../bench/energy/avx/README.md). Compare separate, fused and tiled kernels for a pipeline that rescales pixels and accumulates their energy. Require a byte-for-byte reference, timing on another machine and measurements of memory traffic. Test whether sharing the intermediate saves more agent work than introducing a new abstraction costs. Keep the existing editor and [prepared builds](../bench/startup2/README.md) as controls.

| Priority | Investigation | Evidence to collect |
|---|---|---|
| P0 [#46](https://github.com/micksoudant/rillasm/issues/46) | Freeze new evaluation tasks, controls and stop conditions | Separate first drafts, repairs, cross-agent handoffs, repeated edits, compiler timing and code quality. Record all visible context, commands, replies and failures. |
| P1 [#49](https://github.com/micksoudant/rillasm/issues/49) | Widening, stream state and reusable functions | Test reductions across blocks, then compose pure operations. Check fusion against a scalar oracle and inspect memory traffic. |
| P1 [#47](https://github.com/micksoudant/rillasm/issues/47) | Native lowering | Measure mask operations and operand order, then adjacent reads as the language gains bounds and indexing. Compare speed, code size and compiler cost independently. |
| P1 [#48](https://github.com/micksoudant/rillasm/issues/48) | How little must an agent read? | Compare the checkout skill against shorter examples and on-demand diagnostics on fresh tasks with GPT-6.3 Astra and GPT-6.2 Sol. |
| P2 [#50](https://github.com/micksoudant/rillasm/issues/50) | Large edits | Measure discovery, multi-file updates and stale revisions before adding a persistent editor service. |
| P0 [#51](https://github.com/micksoudant/rillasm/issues/51) | Independent replication | Verify untouched workloads, build reproducibility and installations. Publish failures as well as improvements before deciding release scope. |

## Game workload

[The Last Berth](demos/PIRATE_CREW.md) now has [live sailing](../demos/last-berth/README.md), moving combat and deck conversations on Linux and offline WebAssembly. Preserve the [turn-based control](../bench/agent-game/README.md). [ADR-0074](adr/0074-live-helm.md) records independent reviews and the [renderer comparison](../bench/helm/README.md). Next, test discoverability, enjoyment and visual variety with human players, profile paper rendering, and retest the revised skill with fresh agents. Ship purchases, customization and a specialized local character model remain later experiments.

The longer-term scope includes explicit memory lifetimes, general control flow and reusable data definitions. Choose new demos for their operations. There is no requirement to port the prototype portfolio.

## What qualifies

Verify behavior, including error cases, before timing. A wrong-code finding blocks adoption. Require reproducible input and output checks, targets and sample spread. Minimize total tokens per correct agent solution while guarding first-pass success. Evaluate speed against matched implementations, including optimized Rust and Go where practical. Source size, assembly shape, build time and runtime are separate measurements. No prior result transfers automatically to 2.0.

## Basic optimization results

[ADR-0053](adr/0053-basic-efficiency.md) records the first optimizations. The first widening experiment follows in ADR-0055. For the performance track, separate cold start from batched feedback and memory throughput from file I/O. Test a lower-startup implementation before predicting tenfold single-build improvements. Use fresh briefs for broader agent testing. The [first two packets](../bench/author/README.md) are retired.

## After the independent review

[ADR-0054](adr/0054-compiler-experiments-and-peer-baseline.md) records the first [peer comparison](../bench/peers/README.md) and [fourth session review](FOUNDATIONS.md). The language still has substantial gaps. The first widening step is complete. Pursue the remaining work in parallel.

1. For #49, retain the 255 × 255 and long stream tests while expanding coverage. Compare separate, fused and tiled operations. Allow the compiler to decline fusion on register pressure or measured regressions.
2. For #47, preserve direct vector output while reducing compiler startup. The sub-millisecond prototype supports a single stream. Compare generated code size and short and long inputs before selecting unrolling or overlapping tails. Include the baseline x86-64 clamp where Rust led.
3. For #46 and #48, freeze unseen briefs before running fresh agents. Test mixed stream and library files, the `k` scalar convention, interface preservation and expression-only handoffs. Charge the guide, commands, replies, failed edits and any state recovery. The scripted replay saved only 42 o200k_base tokens beyond terser prompts.
4. For #51, replicate the peer results independently on another machine and add a stateful workload. Keep startup, I/O, arithmetic and agent accuracy separate.

## Application milestone and Archipolia

[Alpha 3](adr/0076-applications.md) ports the current game. [Alpha 4](adr/0078-faster-checks.md) speeds up native checking. Keep tracking end-to-end build and replay costs. Give an independent builder the frozen compiler and skill, [Archipolia brief](demos/ARCHIPOLIA.md) and approved art studies. Preserve the existing game. Require independent gameplay, graphics and language review before integrating the new one. Record remaining C, tool failures, verification and timings in the ledger.
