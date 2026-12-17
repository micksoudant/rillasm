# ADR-0019 — Compare ten blind development and maintenance tasks

Date 2026-12-17

Status Accepted

## Context

The [station study](0018-stations.md) exposed layout drift during shortening. The agent-first decision in [ADR-0011](0011-agent-first.md) needs actual repair evidence and peer comparisons before adoption. [Issue 24](https://github.com/micksoudant/rillasm/issues/24) tests the proposed [1.0 thresholds](0010-road-to-1-0.md) on the current compiler. This is a pre-release pilot, not a syntax freeze.

## Decision

Freeze [the protocol](../../bench/ten/README.md), reference implementations, public prompts, callers, hidden byte expectations, compiler versions, scoring and benchmark scripts before authors start. Use three fresh authors per format, each assigned ten tasks with a shared order per block. Compare ordinary RillASM, dense ASCII, Han, optimized Rust and Go. Add three independent 0.2.1 contexts on the seven supported tasks. Preserve every submitted draft including compilation and public-test failures. Allow up to eight submissions per task. Check all drafts on the host and current RillASM on AArch64. Count absent drafts as misses. Require signature preservation and inspect streaming and record code separately.

Apply a threshold of 27 correct final tasks out of 30 for each current format. Aim for 25% lower all-attempt cost per correct result than each peer at similar success. The packet, all draft texts and all feedback form an incomplete token proxy. Separate source, build, elapsed time, memory and runtime. Show per-task ratios against the owner's 100× goals. Investigate repeatable losses over 5% against 0.2.1. Do not select a new default from source compression alone.

## Alternatives

One fresh author per single task removes carryover but charges language onboarding ten times. Blocked orders expose some practice effects while allowing a realistic shared card. Fixed function callers exercise maintenance and reduce I/O confounds. Two complete streaming programs test the full process. Replaying only final submissions would omit failed attempts and delayed errors.

## Evidence

Independent design review confirmed 210 public, hidden and speed examples, 28 intentionally failing edit starters, and a scoring defect before the freeze. A wrong-width result on task 2 passed every byte test. Require typed assignments in the fixed RillASM caller and function pointers in both peers. Verify the three counterexamples now fail, including the old compiler. A second check requires every sum and count as well as the final aggregation to prevent silently leaving storage unchanged. Compare exact assembly of three equivalent RillASM spellings of every reference on both Linux targets. The old compiler is a separate control.

## Consequences

The [frozen manifest](../../bench/ten/freeze.json) pins measured code and packet hashes. Different toolchains require a separate report. The provision of short task-specific cards, shared host, one model family, incomplete telemetry and three independent authors per group limit generalization. Keep an independent clean-install trial with the full package and a typed storage review in the queue. Do not infer native ARM speed from emulation.

### 2026-12-17 — #24 results and decision

Protocol commit 88cd4d8 preceded all 18 fresh contexts. Preserve the [complete responses](../../bench/ten/answers.json), [cost results](../../bench/ten/metrics.json), [timing](../../bench/ten/timing.json) and [independent summary](../LEDGER.md). The authors saw only their assigned packets by instruction. All 171 submitted programs passed 21 cases each on Linux x86-64. The 90 current RillASM programs passed the same checks on emulated AArch64. A separate reviewer confirmed all 36 streaming loops requested at most 4,096 bytes with bounded storage and all 15 two-layout implementations used the supplied fields. There were 124 distinct source texts. Every first draft passed. This limits conclusions about harder work and recovery.

ASCII used 1,369 source tokens for 30 programs against Rust's 2,012 and Go's 1,819 on o200k_base. The complete recorded proxy per solution was 213.03 versus 212.37 and 199.43. ASCII improved on plain and Han for these tasks. The advantage over plain was small and the peer cost targets were missed on both tokenizers. There is no independent cross-model replication or complete billing telemetry. Keep the existing default. Test a reduced onboarding card and longer maintenance with genuine failures separately. Do not equate packet compression with a new language win.

Plain runtime won six tasks against Rust and ten against Go. The geometric mean of Rust time divided by plain was 1.011 for execution and 0.959 for clean builds. The [historical control](../../bench/ten_repeat.py) rebuilt the same code from all three older authors with both compilers. Each pair had identical linked code bytes. The apparent task 7 runtime loss did not repeat. Task 4 had a second build loss slightly above 5%. An import-time probe showed costs in eager backend imports, dataclass initialization, source parsing and system modules. Investigate shorter startup with no code generation changes before release.

Extend the evidence audit to require every assignment, packet, outcome, fixture, author source, timing sample, historical pair and score arithmetic. Keep raw observed timings and task order. Reproduce the original protocol from the frozen tree when compilers change. No release or performance guarantee follows.
