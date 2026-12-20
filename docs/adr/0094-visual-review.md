# ADR-0094 — Explain byte programs with linked diagrams and exact examples

Date 2026-12-20

Status Accepted

## Context

The [byte review experiment](0093-byte-review.md) showed formulas and values, but a reader still had to decode RillASM to explain a result. The aim of [human review](0091-human-review.md) is to let people follow a program independently of an agent. The existing byte tables give us a complete set of examples for this narrow domain.

## Decision

Keep the experiment offline. [Build](../../bench/byte-review/review.py) one page from a [template](../../bench/byte-review/review.html.in), [styles](../../bench/byte-review/style.css) and [renderer](../../bench/byte-review/review.js). Fingerprint the assembled renderer. Share one byte selection across a flowchart, arithmetic walkthrough, typed operations and input versus result plot. Show the original source separately. Let readers try ASCII text or a list of bytes against the embedded tables.

Derive branch labels from the set of inputs reaching each decision. Check rotation, square and offset descriptions over the entire applicable domain. Avoid guessing intent. Distinguish the selected dependencies from all checked operands. Explain wrapping and retain exact decimal values when plot coordinates round. Keep compiler, language and byte evaluation unchanged.

## Alternatives

An agent-written explanation would require an agent for review and could attribute unsupported intent. A hand-drawn chart would apply to only one demo. A full graph of every operator makes the outer choices difficult to find. Start with the choices and allow readers to inspect the calculations. Keep labeled examples and exact results available when visual differences are too small to see.

## Evidence

The [browser checks](../../bench/byte-review/browser_test.py) cover six programs or comparisons in seven Chromium runs. ROT13 selected the expected leaf, displayed the expected output and kept the leaf visible for all 256 inputs at both tested widths. A one-byte near miss invalidated the rotation summary. The counter comparison isolated byte 127. Other checks exercised nested choices, addition across bytes, u64 wrap, plot selection and retained selection across views. See the [ledger](../LEDGER.md).

Initial inspection found a clipped mobile leaf. Independent review identified unresolved constant references, decisions hidden inside calculations and distinct large values sharing a plotted height. Fit small trees to the panel, reveal the active leaf on wide trees, show chosen values, flag folded-away detail in the chart and warn about precision. The tradeoff is a larger standalone page. With the same evaluator, ROT13 grew from 43,149 to 65,749 bytes and the threshold comparison from 18,604 to 41,204 bytes.

## Consequences

The page requires modern JavaScript and SVG. Text and JSON remain available. Diagram buttons select the first reachable byte for that box. Counts describe possible bytes, independent of how often real workloads take that path. The diagram starts after compiler simplification. Exact source spans, a view before simplification, application control flow and native instruction mapping remain open. No human comprehension benefit has been measured. Revert the renderer and its packaging together to restore the prior view.
