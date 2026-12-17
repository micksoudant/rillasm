# ADR-0075 — Parallelize the native watercolor and sky

Date 2026-12-17

Status Accepted

## Context

The [independent builder](0074-live-helm.md) identified about nine extra milliseconds per native frame after the watercolor pass. The owner wants faster native play and more depth through parallax. Track the workload for #48 and #51.

## Decision

Run the independent sky, paper and wash rows in up to four contiguous bands with three persistent SDL workers and the caller. Keep the RNG, inputs, Cairo and all presentation on the main thread. The wash samples a frozen source. Join all bands before reusing storage. Limit workers by logical CPUs, tolerate partial startup, join before SDL shutdown and offer `BERTH_SERIAL=1`. Abort on a broken synchronization barrier. Keep WebAssembly serial.

## Alternatives

An initial GCC build targeting the local CPU with 512-bit preferred vector width measured 17.97 ms per warm frame, versus 16.99 ms for the release in one probe. It did speed up the small arithmetic loop. That run does not support a renderer win. Reducing the resolution or dropping the wash would change the art. Spawning threads every frame would add allocation and scheduling work.

## Evidence

Compare `bin/last-berth/berth --bench` against the serial control and the [v0.2.0 release](https://github.com/micksoudant/rillasm/releases/tag/last-berth-v0.2.0). The [six balanced rounds](../../bench/helm/rows.json) measured warm medians of 13.38, 18.43 and 18.69 ms respectively. The renderer test excludes SDL presentation. See the [ledger](../LEDGER.md) for spread and correctness. The tuned executable opened on the Linux desktop. The 74 repository tests and 16 native scenarios passed. Following review, added explicit wait and post error handling and rechecked the native suite and a pixel-exact combat image. Timings refer to the prior candidate.

## Consequences

The native application trades additional CPU work for lower latency. Older machines or CPU-constrained environments may benefit from the serial control. Retain the four-way split when porting procedural artwork to the application language. Preserve the published binary as a comparison.

### Owner follow-up · 2026-12-17

Record [visual and motion acceptance criteria](../demos/PIRATE_CREW.md) now. Prioritize language features informed by the independent build before starting another game implementation. Use the existing game as a comparison. The new water, depth and lighting targets are requirements awaiting implementation and review.
