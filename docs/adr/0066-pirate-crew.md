# ADR-0066 — Schedule a crew recruitment game after the next release

Date 2026-12-17

Status Accepted

## Context

The owner requested a graphical pirate demo after the next language version. Recruiting a varied crew through island visits, missions and rescues gives the [roadmap](../ROADMAP.md) a concrete application for state, data and kernel integration. It also exposes gaps relevant to #49 and #51.

## Decision

Record [The Last Berth](../demos/PIRATE_CREW.md) as a post-release experiment. Start with one ship, a small navigable chart, seeded crew, a delivery and a rescue. Let a checked RillASM routine determine sailing times in a graphical host. Defer ship purchasing and customization and an optional locally trained character model until after the first playable voyage. The title, map, crew capacity, host split and time budget are provisional design choices.

## Alternatives

Waiting for a full native graphics stack would delay testing the game loop. Starting with a model would couple the first playable build to training data, model availability and inference speed. A deterministic generator gives both a replay oracle and a comparison for later character writing.

## Evidence

The proposed `sail` declaration passed `./rill check - --json` on ac549d5 as a u32 map with two arrays, one scalar, a destination and count. The current [language](../LANGUAGE.md) implements this interface. The example voyage and acceptance criteria are design targets. No game, model or performance results exist yet.

## Consequences

The next release has no game dependency. When implementation starts, keep a reproducible action log, independently test routing and disclose how much logic the host owns. Review playtests before adding ship progression. Require measured quality and resource usage before adopting local generation.
