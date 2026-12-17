# ADR-0034 — Introduce RillASM through source and measured comparisons

Date 2026-12-17

Status Accepted

## Context

The request in [issue 40](https://github.com/micksoudant/rillasm/issues/40) calls for a public introduction that demonstrates the language and the measured tradeoffs against Rust and Go. Readers previously had to navigate several historical studies to make that comparison.

## Decision

Lead the [README](../../README.md) with the actual dot product, link its vector loop and C declaration, then show the ten-task results, a runnable quick start, scalar and array functions, a streaming CLI, agent instructions and Skylark. Keep maintenance instructions below the examples. Preserve the creator credit and public license.

Generate the [comparison graphic](../benchmarks.svg) and expandable Markdown tables with [one script](../../tools/readme_bench.py). Bar lengths start at zero and use a separate maximum per row. Include the same figures as text, full task medians, measurement boundaries and links to the studies. Keep the 1.0.0 runtime measurements separate from the earlier authoring trial. No language, compiler, skill or release changes.

## Alternatives

Highlighting a single fast workload would obscure five runtime wins by Rust. Source tokens alone would hide the additional agent context cost. A graphic alone would be hard to read on narrow screens and harder to audit. Keep the complete comparison available as text.

## Evidence

Recomputed task medians from the [raw samples](../../bench/stable/ten.json). RillASM recorded the lowest median build time on ten tasks. Geometric mean build times were 93.36, 107.15 and 121.27 ms for RillASM, Rust and Go. Runtime geometric means were 3.874, 3.881 and 6.875 ms. Treat the first pair as tied. The [token study](../../bench/ten/metrics.json) shows 21.0% and 12.6% fewer authored tokens versus Rust and Go, with higher visible cost per correct solution than both. No new timing run.

The evidence audit and chart freshness checks passed. Verified local links and three rendered Markdown tables, parsed the SVG and inspected a raster preview. Checked the examples against their sources. Ran demo, line counting, project tests and symbol lookup. Direct AVX2 assembly and the C header matched the published files byte for byte. The kernel tokenizer confirmed 12 source tokens on both encodings and identical code for compact and explicit syntax.

## Consequences

Regenerate with `python3 -B tools/readme_bench.py --write` after reviewing any replacement data. Check prose and method separately. Results describe one CPU and selected tasks. Preserve failures and measurement limitations under [ADR-0004](0004-evidence.md).
