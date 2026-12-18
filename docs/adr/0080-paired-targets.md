# ADR-0080 — Build two targets together and preserve direct kernels through identity operations

Date 2026-12-18

Status Accepted

## Context

The [alpha 5 review](0079-application-iteration.md) left duplicated target work, missing inferred bounds and expensive application errors. An adversarial review found that writing `u64=x*x/1` sent an otherwise eligible direct kernel to GCC. The release spans the [standalone milestone](https://github.com/micksoudant/rillasm/milestone/10) evaluation and replication tasks #46 and #51, lowering and composition #47 and #49, agent guidance #48 and edits #50.

## Decision

Release 2.0.0-alpha.6 without a new grammar. After validation, remove unsigned constant shifts whose distance masks to zero at the computation width. This also covers division by one. Prefix ordinary C header parameters as in inline headers, keeping ABI and JSON names stable.

Offer `--also-wasm` on native application object builds. Translate once, run GCC and Clang concurrently, join before staging cleanup and publish only after both succeed. Include both preprocessing results and tool identities in an optional shared receipt. Verify all outputs. Report thread startup failures as a per-job diagnostic. Keep development optimization opt-in.

Check direct nonpositive literal dimensions, infer lengths for unambiguous initializers and report missing names during translation. Keep incomplete sources queryable. Retain the source location for excessive nesting. Limit application message text, suppress backend source echoes and request at most four backend errors. Reduce context work for unrequested bodies, deduplicate plain enum output, preserve constant dependencies and keep elision markers distinct from division. Disambiguate generated count parameters.

Update the application skill, reference, public examples, benchmark evidence and [roadmap](../ROADMAP.md). Preserve earlier results and the isolated game toolchain.

## Alternatives

Separate invocations remain useful for independent invalidation or memory limits. Existing parallel recipes won all four elapsed comparisons against the new command on the private game. Keep them for performance until the result is replicated. A persistent daemon and automatic caching would need additional lifecycle and dependency guarantees. Avoid adding syntax for an identity the compiler already understands. Unconditional folding before validation could hide invalid divisors. Inferring every C aggregate shape or pointer bound would require stronger type and alias information.

## Evidence

The [public probes](../../bench/alpha6/README.md) include all three diagnostic reproducers, byte equality with the direct stream control and an independent two-target replay of a blind agent solution. The [ledger](../LEDGER.md) records ranges, compiler checks, query sizes and paired timings. The private game passed 111 scenarios with six identical artifacts. An independent review caught worker startup failure and lost enum anchors before publication. Differential checks covered 256 byte-string length cases against GCC and 5,000 deterministic query mutations. The latter compared acceptance against alpha 5 on a fixed corpus and does not establish semantic correctness.

## Consequences

The application compiler now rejects some code that relied on zero-length extensions or implicit C header macros. Dynamic indexing still needs explicit application checks. Error text can omit later problems. The paired receipt rebuilds both outputs on either miss. Concurrency may cost CPU time and memory. Preserve serial builds, measure warm latency separately and repeat on independent hardware. No speed claim extends to game rendering, other processors or other languages.
