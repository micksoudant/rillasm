# ADR-0041 — Test static record methods on unfamiliar maintenance

Date 2026-12-17

Status Accepted

## Context

The owner asked whether RillASM can group reusable data and behavior. It already has scalar-field records, local values, owned arrays, borrowed spans, typed functions and explicit exports. The [transfer results](0038-transfer.md) left an important gap in editing unfamiliar code. Apply [ADR-0040](0040-readable-source.md) and [issue 44](https://github.com/micksoudant/rillasm/issues/44).

## Decision

Test a separate [static method adapter](../../agent/blueprint.py). Lower a method to a typed function with a Span of its declaring record as parameter one. Replace the call on a named array or borrowed view with the ordinary function call. Preserve field order, layout checks, aliasing and cleanup. Expand only on explicit request. Keep the 1.x language and release files unchanged. Reject name collisions, typed receiver overrides and complex receivers.

Freeze the [protocol](../../bench/blueprints/README.md) before fresh collection. Test ordinary and method variants with an actual repair reminder. Compare the shipped 1.0.1 workflow, Rust and Go with comparable compact starters. Retain the same scorer and timing functions with explicit study parameters. Rerun the original metrics to verify unchanged totals. Treat the method expansion as experimental even if all repairs succeed.

## Alternatives

The [Nim manual](https://nim-lang.org/docs/manual.html#procedures-method-call-syntax) describes using a receiver for argument one. [Go](https://go.dev/ref/spec#Method_declarations) attaches methods to a receiver type. [Rust](https://doc.rust-lang.org/book/ch05-03-method-syntax.html) associates operations with types through implementation blocks. Start with one unique method name per file. Type-scoped reuse needs exact receiver resolution. Keep virtual calls, inheritance, method overloads and implicit memory allocation outside the prototype.

## Evidence

Independent review identified possible capture of shadowable built-ins and field names, and an error referring to the generated line and counting the hidden receiver. Reject those collisions and report method arity at the authored call, with explicit arguments only. [Tests](../../tests/test_blueprint.py) compare declarations, fields, C lowering, C header and assembly, exercise a borrowed span and reject invalid receivers. The [controls](../../bench/blueprints/freeze.json) check all five arms, each stage and four bad transformations. An early cross-link hit host temporary storage exhaustion. Retried the full control series with a private temporary directory on the project volume. No failed infrastructure run enters agent scoring.

## Consequences

The experiment supports a collection receiver. The type checker rejects ordinary scalar record values in that position. General compiler diagnostics after expansion can still refer to expanded lines. Real gains require measured use, including guidance and repairs. No production grammar change or human readability claim follows from a small controlled study.

### 2026-12-17 — Agent priority clarified

The [current design rule](0042-agent-priority.md) supersedes ADR-0040. Prioritize agent correctness and total token efficiency, with human readability only as a tie-breaker. Retain the original experiments and evidence.

### 2026-12-17 — Results and retained failures

The [results](../../bench/blueprints/README.md#results) and [ledger](../LEDGER.md) cover both models and all 66 submissions. One Astra Go context was paused after opening. Resume the same context and retain its two extra instruction tokens and elapsed time. Apply that accounting by exact record hash and preserve all other scoring. All 60 final stages passed. Four Sol drafts created an empty record array then indexed it. Two failed the named span check. The runtime correctly trapped and the compiler rejected invalid spans. Repaired submissions passed on both targets.

The experimental methods saved visible tokens relative to the short repair arm on Sol and cost slightly more on Astra. Neither beat both peers. Keep static methods experimental. The reduced repair prompt regressed on Sol relative to the release. Test a targeted reminder about record allocation and minimize unrelated rewrites. Teach the conditional expression for min and max because three authors repeated a whole lookup after asking for min. Require a fresh check before recommending a smaller prompt.

Independent review verified raw records, declaration and call requirements, failure counts, both tokenizers, uncertainty and timing summaries. The [fixed repeat](../../bench/blueprints/controls.json) did not reproduce a regression above 5%. Reject unsupported keyword and starred method calls at the authored line and reject variadic methods and defaults before constructing signatures. Replayed both groups and the manifest unchanged after that correction. Added offline checks of controls, draft and finalist identities, timing inputs and outcome totals.

### 2026-12-17 — Freeze a targeted follow-up

Use [the repeat protocol](../../bench/blueprints/README.md#preregistered-repair-guidance-follow-up) before any new collection. The last session results suggest two specific problems. First, changing a working array constructor can introduce a runtime bounds failure. Tell the agent to focus the patch and clarify that R(1) allocates one zeroed record. Second, min and max lookup can fail an entire bundle. Resolve both names to the conditional idiom and remind the reader to evaluate effects once. Both topics remain examples, never new reserved names. Preserve the original benchmark, packets and failure records. Recheck the two key arms independently on both models and retain misses.

The 146-test suite passed, along with exact original manifest and cost reproduction. Both sets of controls have identical fixture, assembly, mutant and instruction entries.

### 2026-12-17 — Retain targeted guidance

All 24 [follow-up stages](../../bench/blueprints/README.md#follow-up-results) passed on the first attempt and replayed on both Linux targets. Ordinary repair met both criteria. Keep the optional reminder and min/max lookup. The independent recorder verified transcript identities, first and last results, both token counts and timing medians. Share the offline scorer checks across both experiments. Preserve the earlier failures. Ordinary repairs still cost more than historical Rust and Go. Method source shrank but increased total traffic on both models. Keep methods experimental and the standard skill unchanged.
