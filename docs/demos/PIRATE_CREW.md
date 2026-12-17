# The Last Berth

**Working title · Original graphical demo · Design only**

Schedule the first playable experiment **after the next RillASM release**. The language release can ship independently. [ADR-0066](../adr/0066-pirate-crew.md) records the scope. Names, rules and numbers below are starting points for playtesting.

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

## A world of crew without a model

Use a seeded local generator and small authored tables. A stable encounter ID and voyage seed determine each candidate. Reopening a card or skipping an animation never changes the draw. Keep the four offers distinct. Sample home ports from several regions around the world, even though the playable chart is small. Pair names with appropriate port-specific pools, varied portrait parts and short personal motives. Choose skills independently of origin. Ensure each seed has a viable route, for example by making the first island → mission → home path possible without a rescue or any discounts.

A sample card might read **Inês · Porto · Rigger** — “I promised my sister I'd bring back the bell from her wreck.” A small rope icon and the affected route make the gameplay effect visible. The final screen shows the ship, its crew, where they came from and how they joined.

## What RillASM must demonstrate

Start with a thin graphical host for windowing, input, drawing, ship position, the random seed, encounter flags and roster storage. Supply route costs and required skill bits as arrays and the crew's combined skill bits as one scalar. Recompute the route times in RillASM whenever the crew changes. Both the chart preview and the actual time debit must use those returned values.

```text
sail(cost,need,$crew,!eta):u32:=cost-((need&crew)!=0)
```

This declaration passes the current compiler's interface check. The host supplies positive base costs of at least two and one required skill bit per route. Keep the destination buffer separate. A reference implementation belongs in tests. Report the division of work between host and language, including host and generated code sizes. The three-route calculation tests integration and correctness. A claim about frame rate or simulation throughput would need separate measurements.

### Acceptance checks for the future build

1. A player can launch offline, sail, inspect a candidate, recruit through each of the three routes across scripted runs, finish a voyage, lose and restart. No model files, inference service or network are needed.
2. With the same seed and action log, the interactive game and headless simulation agree on the roster, encounter results, time and ending. Skipping animations changes none of them.
3. Compare every route and all eight crew skill masks against an independent scalar oracle. Include duplicate skills, a full roster, declining a rescue, a last-watch arrival and a failure one watch short. Check the preview and debit against the same expected result.
4. Verify that every tested seed can win and that offers do not reroll. Record build time, agent effort per correct change and replay failures. Keep rendering and kernel timings separate.

## Later experiments

**Ships.** After the first voyage is fun, add mission pay, a shipyard and at least one purchasable alternative hull. Make the first tradeoff speed versus berths. Then let the player customize hull color, flag, sails and fittings. Check crew capacity before a ship swap and retain recruited characters.

**Local character generation.** After the non-AI game works, evaluate a small model trained or fine-tuned specifically for crew writing using original or appropriately licensed examples. Give it a fixed candidate profile and request a short biography, voice line and personal hook. Keep skills, availability, rewards and outcomes deterministic. Generate off the simulation thread, cache accepted text by character and model version, and fall back to the authored card when unavailable, invalid or late. The base game must remain playable without it.

Compare candidate models and quantization settings on actual target hardware. Record download size, peak memory, cold start, median and tail generation latency, valid cards, contradictions, repetition and variety across home ports. Use a blind preference test against the authored generator before adopting the model.

Leave naval combat, an open ocean, a persistent economy, multiplayer and AI training out of the first voyage.
