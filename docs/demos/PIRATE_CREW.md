# The Last Berth

**Original graphical demo · Living requirements and acceptance plan · 2026-12-17**

The owner requested this demo after the next language version. [RillASM 2.0.0-alpha.1](https://github.com/micksoudant/rillasm/releases/tag/v2.0.0-alpha.1) shipped first. [ADR-0066](../adr/0066-pirate-crew.md) established the voyage and [ADR-0068](../adr/0068-playable-voyage.md) brings combat, learnable sea magic and game-driven language optimization into the first playable build. This file is the requirements reference across sessions.

## Current delivery and next experiment

The [first playable build](../../demos/last-berth/README.md) uses three single-lane rules for travel, damage and healing. This differs from the original three-lane suggestion below. Preserve it as the [comparison build](../../bench/agent-game/README.md). Keep the seeded offline Linux and browser editions.

The next experiment adds a freely walkable deck with crew conversations, direct helm control on the ocean, smooth sprite animation with painted anime layers and depth, and dynamic ship combat in which positioning affects the fight. Check the effect of steering, broadsides, enemy movement, magic and damage under real input. Test keyboard and pointer access, first-time navigation, talking to recruited crew, completing and losing a voyage, replay consistency and the cost of rendering in both editions. Keep later ship purchasing and AI generation outside this experiment.

## Owner requirements and scope

| When | Deliverable | How to check it |
|---|---|---|
| First playable build | An original graphical pirate game with your own ship and crew | Launch locally, plot a voyage, sail, recruit and return or lose. |
| First playable build | Random recruits from around the world, met on islands, through missions and adrift at sea | Exercise all three routes. Replay a seed and compare identities, origins, portraits and skills. |
| First playable build | Fun, interactive ship combat and learnable sea magic | Make tactical choices, see their effects, learn a spell and use it in another encounter. Run playtests as well as deterministic checks. |
| First playable build | An offline base game without AI | Play with network disabled and no model installed. |
| Throughout development | Improve RillASM performance and stability based on the running game | Capture actual workload inputs, benchmark changes, reproduce defects and check the existing benchmark suite. Publish losses and uncertainty. |
| Later | Buy ships and customize them | Purchase another hull, transfer the crew safely and change ship appearance and fittings. |
| Later | A specialized, efficiently trained and optimized local LLM for random characters | Compare quality, resource use and offline fallback with the first build. |

The title, map, numbers, spells, balance and implementation choices below are proposed defaults. Keep them adjustable after playtests. Preserve both the product goals and the measurement obligations.

## Build order and art direction

[ADR-0069](../adr/0069-native-first.md) records the owner's latest priorities. Improve and release the language version for the demo first. Use the headless voyage prototype to exercise the compiler. Resume the graphics work after this language milestone.

1. **Native Linux first.** Link the actual RillASM assembly into a local executable. No browser, Python interpreter, network or model should be required at play time. Use this edition to judge native code quality.
2. **Shareable browser edition.** Ship the same rules, seed, action log and original artwork as a self-contained offline page. Compile RillASM's checked implementation to WebAssembly. Compare the same replays across both builds, including losing battles. Measure browser overhead separately.
3. **Serious, painterly anime fantasy.** Aim for an emotionally mature, nonsexual adventure with elegant silhouettes and expressive adult faces. The owner cited the colorful horizons of *Blade & Soul 2* as a mood reference. Create original characters, ships, architecture and scenes. Favor luminous atmospheric depth, tranquil gradients from warm peach into violet and deep indigo, light through cloud layers and turquoise reflections. Let the horizon dominate the first encounter and turn to a stormlit moon for the return. Use painterly details and deliberate negative space. Avoid a toy-like or comic caricature style.
4. **Art in code.** Use original layered illustrations, animated rigging, billowing sails, sea spray, wakes and subtle drifting light. Keep ship damage, attack warnings and magical effects readable against both skies. Support reduced motion. Review real screenshots of both editions, including the smallest supported window.

## The player's decision

You captain a small pirate sloop. A sailor on a broken spar is waving a red scarf. You can pick her up, but the tide turns in four watches. Your last berth is also the one you promised yourself you would save for a navigator at the next port.

Who do you want aboard, and can this crew get the ship home?

## First playable voyage

Aim for a five-minute, offline, single-player voyage. Give the player one named ship, two empty crew berths, eight watches until the harbor closes and a chart showing all routes. The captain travels free. Return to Lantern Harbor with two distinct recruits before time runs out. Arriving on the eighth watch counts. Returning early with empty berths lets the player sail again while time remains.

Use one illustrated, top-down chart. Show the sloop, a wake, two islands, the harbor, a drifting survivor and a visible tide clock. Selecting a destination previews its travel time and which crew member can shorten it. The player confirms each leg. Animate the crossing briefly and let the player skip it. The same actions work with keyboard or pointer. Time advances on decisions only.

| Two-way route | Watches | Skill that saves one watch |
|---|---:|---|
| Lantern Harbor ↔ Kite Cay | 2 | Navigator |
| Kite Cay ↔ Bell Island | 3 | Rigger |
| Bell Island ↔ Lantern Harbor | 3 | Helmsman |

A matching skill saves one watch per crossing, regardless of how many crew have it. Lock the cost at departure. A recruit affects the next leg. Show the base cost, discount and any rescue delay separately. If no leg is affordable and the victory condition is unmet, show what went wrong and offer the same seed or a new voyage. At zero time, resolve arrival and victory before defeat.

### Three ways to meet people

- **Island.** Meet a volunteer on each island's pier. Preview their portrait, home port, skill and one sentence in their own voice. Invite or pass.
- **Mission.** At Kite Cay, take a sealed chart to the lighthouse keeper on Bell Island. Delivery unlocks an apprentice who asks to join. Use one pickup and one delivery, with no quest system beyond those flags.
- **Rescue.** On the first crossing between the islands, choose whether to spend one extra watch rescuing the castaway. Show the cost before confirmation. A rescued sailor can join or travel as a passenger until the next landing, even if the crew is full.

Offers are unique per voyage. A declined offer expires. An unresolved mission can still be completed on a later visit. A full roster never silently replaces someone. Free actions cost no watches. Disable an unaffordable rescue and explain why.

**Example replay.** At Kite Cay after two watches, recruit a rigger and collect the chart. The crossing to Bell Island now takes two watches. Spend one on the rescue. At watch five, either invite the survivor or take them ashore and invite the apprentice after delivery. The three-watch return fits exactly. Without the rigger, the rescue would leave only two watches for that return, so a helmsman could make the difference.

## Ship combat and sea magic

Give the player two distinct battles during a normal round trip. A raider teaches the basics on the outward crossing. A tougher rival guards the return to Lantern Harbor. Plan a short tactical exchange with the sloop and enemy visible, readable hull meters, an enemy intent and a forecast of the effect of each move. Combat rounds do not consume additional watches. Defeat at sea ends the voyage. The final gate must be resolved before awarding victory.

- **Make choices matter.** Alternate a damaging broadside with a defensive brace and a precise shot that can disrupt a dangerous enemy attack. Telegraph enemy volleys, defensive turns and openings. Offer a reason to do more than repeatedly fire. Show damage, blocked hits and cooldowns. Include keyboard equivalents for every action.
- **Teach a new power through play.** Win the first fight and choose one of two sea spells. A storm attack deals heavy damage. A protective tide restores hull and wards off a volley. Carry the learned spell into the return battle. Charge it through fighting, show the cost, and prevent casting when unlearned or unaffordable. Keep both paths viable.
- **Give combat feedback.** Animate shots, impacts, defense and magic. Show a short outcome after each exchange. Make animation skippable or respect reduced motion. Sound, if present, must be optional. Preserve deterministic results with or without presentation effects.
- **Test for fun and fairness.** Check offensive, defensive and magic strategies, losing choices, lethal damage, over-healing, repeated input, unavailable moves, both spell paths and restart. In human playtests ask whether the player understood the next threat, changed tactics and wanted another voyage. Passing automated checks cannot establish fun.

## A world of crew without a model

Use a seeded local generator and small authored tables. A stable encounter ID and voyage seed determine each candidate. Reopening a card or skipping an animation never changes the draw. Keep the four offers distinct. Sample home ports from several regions around the world, even though the playable chart is small. Pair names with appropriate port-specific pools, varied portrait parts and short personal motives. Choose skills independently of origin. Ensure each seed has a viable route, for example by making the first island → mission → home path possible without a rescue or any discounts.

A sample card might read **Inês · Porto · Rigger** — “I promised my sister I'd bring back the bell from her wreck.” A small rope icon and the affected route make the gameplay effect visible. The final screen shows the ship, its crew, where they came from and how they joined.

## What RillASM must demonstrate

Start with a thin graphical host for windowing, input, drawing, ship position, the random seed, encounter flags and roster storage. Supply route costs and required skill bits as arrays and the crew's combined skill bits as one scalar. Recompute the route times in RillASM whenever the crew changes. Both the chart preview and the actual time debit must use those returned values.

```text
sail(cost,need,$crew,!eta):u32:=cost-((need&crew)!=0)
```

This declaration passes the current compiler's interface check. The host supplies positive base costs of at least two and one required skill bit per route. Keep the destination buffer separate. A reference implementation belongs in tests. Report the division of work between host and language, including host and generated code sizes. The three-route calculation tests integration and correctness. A claim about frame rate or simulation throughput would need separate measurements.

### Game-driven compiler work

Use the real RillASM source and compiled output for both travel and a meaningful combat computation. Link the Linux game against native assembly first. Deliver an offline browser build with embedded WebAssembly second. Verify both through an independent caller. Keep the host responsible for graphics, input, narrative and state transitions. Document the boundary. Do not silently substitute a handwritten JavaScript calculation when compilation fails.

1. Capture the route and combat arrays, scalar inputs, actual call lengths and expected outputs during scripted play. Include wins, defeats, both spells, full crew and edge values. Keep fixtures free of personal data.
2. Profile the game before changing the language. Identify an actual bottleneck or stability risk. Compare the alpha with the candidate using matched workloads, compiler flags, machine, repeated samples and a correctness oracle. Separate game latency, kernel runtime, binary size, build time, agent effort and replay reliability.
3. Recheck existing demos, code generation, compiler errors, interface preservation and historical benchmarks. Treat a wrong result as a blocker. Keep a regression case for each bug. Document any missing metrics and tradeoffs instead of extrapolating a speedup. Prefer an improvement that helps other programs too.
4. Save the findings, reproducible commands and next questions in the evidence ledger and ADRs. A follow-up session should be able to reproduce the game, confirm the language version and see which optimizations actually shipped.

### Acceptance checks for the first build

1. A player can launch offline, sail, inspect a candidate, recruit through each of the three routes across scripted runs, finish a voyage, lose and restart. No model files, inference service or network are needed.
2. With the same seed and action log, the interactive game and headless simulation agree on the roster, encounter results, time and ending. Skipping animations changes none of them.
3. Compare every route and all eight crew skill masks against an independent scalar oracle. Include duplicate skills, a full roster, declining a rescue, a last-watch arrival and a failure one watch short. Check the preview and debit against the same expected result.
4. Verify that every tested seed can win and that offers do not reroll. Record build time, agent effort per correct change and replay failures. Keep rendering and kernel timings separate.

## Later experiments

**Ships.** After the first voyage is fun, add mission pay, a shipyard and at least one purchasable alternative hull. Make the first tradeoff speed versus berths. Then let the player customize hull color, flag, sails and fittings. Check crew capacity before a ship swap and retain recruited characters.

**Local character generation.** After the non-AI game works, evaluate a small model trained or fine-tuned specifically for crew writing using original or appropriately licensed examples. Give it a fixed candidate profile and request a short biography, voice line and personal hook. Keep skills, availability, rewards and outcomes deterministic. Generate off the simulation thread, cache accepted text by character and model version, and fall back to the authored card when unavailable, invalid or late. The base game must remain playable without it.

Compare candidate models and quantization settings on actual target hardware. Record download size, peak memory, cold start, median and tail generation latency, valid cards, contradictions, repetition and variety across home ports. Use a blind preference test against the authored generator before adopting the model.

Keep open-ocean exploration, a persistent economy, multiplayer and AI training out of the first voyage. Ship combat and learnable sea magic are part of the first voyage.
