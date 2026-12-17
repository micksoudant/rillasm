# ADR-0040 — Design for agents and human maintainers

Date 2026-12-17

Status Superseded

## Context

The owner now asks for source that agents and humans can read and change, with high performance and low token costs. This supersedes the zero weight given to human readability in [ADR-0011](0011-agent-first.md) and its restatement in [ADR-0028](0028-baseline.md). Preserve prior measurements, the agent trial requirements and [ADR-0015](0015-syntax-gate.md).

## Decision

Require correctness, explicit interfaces, predictable ownership and measured code quality. Within that boundary, evaluate agent success and total tokens per correct solution alongside human comprehension. Use meaningful names and normal indentation in maintained examples. Keep compact source views explicit and preserve original files. Avoid hidden data motion, implicit runtime allocation and unexplained punctuation in new defaults.

For a proposed default, ask maintainers to predict results, trace mutations, find a definition and make a change on unfamiliar equivalent tasks. Counterbalance order. Report mistakes, elapsed time and feedback separately from fresh-agent first attempts, repairs, visible costs, build latency and runtime. A model review cannot establish human comprehension. Until measured, mark it unknown. The project rules, agent guides and README now point to this successor.

## Alternatives

Ranking formats by token count alone rewards compression that can make definition lookup and repairs harder. Forcing all consumers to use expanded text also costs tokens when an agent needs only a signature. Keep one stable semantics with checked presentations and targeted lookup.

## Evidence

The [forms study](0039-inline.md) found dense ASCII shortest on all three sets. The [fresh study](0038-transfer.md) found that even short correct source can cost more to produce than peer code. Neither measured human performance. Research reusable records, compact surface features and performance techniques independently, then rank them by measured benefits and risks. Start with a reversible static record experiment.

## Consequences

The [1.1 target](0035-agent-efficiency.md) and 1.x compatibility contract stand. Separate experimental grammars from ordinary files. Make unsupported cases and losses visible before proposing a default.

### 2026-12-17 — Agent priority clarified

The [current design rule](0042-agent-priority.md) supersedes ADR-0040. Prioritize agent correctness and total token efficiency, with human readability only as a tie-breaker. Retain the original experiments and evidence.
