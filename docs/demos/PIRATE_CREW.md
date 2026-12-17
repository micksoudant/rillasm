# The Last Berth

**Next independent build.** [Archipolia](ARCHIPOLIA.md) supersedes the first voyage’s map, finish, art direction and host boundary for the new game. Keep the existing voyage as a reproducible control.

**Original graphical demo · Living requirements and acceptance plan · 2026-12-17**

The owner requested this demo after the next language version. [RillASM 2.0.0-alpha.1](https://github.com/micksoudant/rillasm/releases/tag/v2.0.0-alpha.1) shipped first. [ADR-0066](../adr/0066-pirate-crew.md) established the voyage and [ADR-0068](../adr/0068-playable-voyage.md) brings combat, learnable sea magic and game-driven language optimization into the first playable build. This file is the requirements reference across sessions.

## Next visual requirement · Depth under sail

Use visibly distinct parallax for the far sky, mountain ridges, coastal buildings, passing islands, crew and near foam. Keep the horizon stable and move nearer scenery faster with camera travel. Preserve world bearings when zooming toward the helm. Check continuity during a turn, at layer wrap and while walking the deck. Verify a reduced-motion path and compare both targets. Generate the artwork procedurally in RillASM wherever possible. Keep platform primitives and necessary system libraries explicit.

### Next visual target · after the language milestone

The owner wants a more three-dimensional, higher fidelity world that keeps the serious, hand-painted anime character of the original. Preserve the current live game as a control. Start the next playable experiment from clean application sources once the language can express it. Treat the independent session’s zoom, bird, wave and deck experiments as research.

- **Water and hull interaction.** Give the sea rolling swells, smaller directional ripples, crest foam and broken, moving reflections of the sky and sun. Keep watercolor washes, translucent color and paper grain. Make the same waves lift, pitch and roll the hull. Place spray at bow impacts and leave an expanding wake through turns. Scale spray with speed, let droplets fall back, and let the wake decay at rest. Check a calm drift, full sail, tight turns, a crossing into a swell and a broadside in both lighting conditions.
- **Depth and light.** Use perspective, atmospheric distance, occlusion, soft contact shadows and continuous color gradients to give the hull, deck, sails, faces and clothing volume. Animate wind in fabric, rigging and birds. Keep the horizon luminous. Preserve adult proportions, original seeded identities and readable combat warnings against bright water. Judge stills at the widest and closest views as well as a moving sequence.
- **Camera and crew.** Show small crew members walking on deck while sailing. Allow smooth zoom from chase view to the helm with equivalent keyboard, wheel and pointer controls. Keep the captain at the wheel, allow stepping away to walk a foreshortened deck, and return without losing heading or crew. Keep shoals, targets and indicators aligned through a camera turn. Use a short deck event to give movement a purpose.
- **Motion and cost.** Keep simulation independent of draw rate. Check camera continuity, smooth animation and time between presented frames on the native host, with separate browser measurements. Keep a reduced-motion option. Log cost distributions, cold starts, binary size and regressions. Confirm player impressions of depth and fluidity separately from automated replay checks.
- **Language boundary.** Prefer procedural geometry, animation, lighting and pigment calculations written in RillASM and compiled to inspectable native assembly. Count any remaining host code, external libraries and binary assets explicitly. Keep the game offline. Compare output and performance against a frozen reference before making speed claims.

## Live sailing edition · v0.2.0

The [playable build](../../demos/last-berth/README.md) implements the expanded brief below. The [first voyage](../../bench/agent-game/README.md) preserves the turn-based control. The original targets further down describe that earlier design. Use [ADR-0074](../adr/0074-live-helm.md) and this section for current mechanics. The game uses three scalar rules plus a pixel mixer. Human playtests remain open.

### The loop

1. **Plot a voyage** from Lantern Harbor. Inspect either route and confirm its price. A captain travels free, with two empty berths and eight watches.
2. **Take the helm.** Sail toward the marked port, steer away to explore or let the sloop follow its course. Skip the passage if you want to get to the next encounter immediately.
3. **Run past the raider.** Both ships keep moving while you steer, fire, reload and protect your hull. Win and learn one spell.
4. **Build a crew.** Visit piers, deliver a sealed chart and decide whether to rescue the castaway. Walk the deck between encounters to talk and work with the people you chose.
5. **Come home.** Defeat the Widow under a stormlit moon. The harbor accepts two distinct recruits through the eighth watch. A ship that clears the gate early with fewer hands can leave again if a crossing is affordable. A cleared gate stays open.

The chart and a passage share one voyage. Free sailing is a separate practice space accessible from the title or chart. It lets the player steer among shoals indefinitely and start a live practice fight. On victory, defeat or leaving the drill, the prior voyage and hull are restored. The practice fight uses the current spell and matches the corresponding enemy.

### Navigation and time

The chart shows every island, harbor, route, crew discount, survivor and remaining watch. The first draw uses seed 7 to stage the opening dilemma. New voyage advances to a different seed. Same seed restarts at the chart.

| Crossing in either direction | Base watches | Saves one watch |
|---|---:|---|
| Lantern Harbor and Kite Cay | 2 | Navigator |
| Kite Cay and Bell Island | 3 | Rigger |
| Bell Island and Lantern Harbor | 3 | Helmsman |

Lock the fare on departure. Duplicate skills never stack. A new recruit helps on the next leg. Planning, conversation and fighting spend no watches. The rescue adds one watch only on confirmation. When the clock reaches zero, resolve the crossing and any blockade before judging the arrival. At an island, resolve available free offers before declaring the ship stranded while time remains.

On the water, left and right apply rudder, full sail builds speed, and reefing slows the ship. The northeast wind changes speed with heading. A waypoint arrow shows the course. Click water to steer or hand the course back to the crew. The boat keeps moving without another command. The only hard time pressure comes from weapons in combat. Sailing aimlessly costs no extra watches.

### Life aboard

**Island** — Each pier has a different volunteer. Inspect name, face, home port, skill, route and voice before inviting or passing. A pass closes that offer for this voyage.

**Mission** — At Kite Cay, take the sealed chart to Bell Island. Delivery introduces the keeper's apprentice before the local volunteer. An unfinished delivery remains available on a later visit.

**Rescue** — The first crossing between the two islands reveals the survivor. Compare the extra watch with the current fare home and the skill waiting on the pier. A rescue offers a berth or safe passage ashore. A full roster still permits a passenger. No one can be displaced. An unaffordable rescue is disabled.

**Walking and conversation** — Visit the deck while moored or under way. Sailing pauses while the captain walks. Move in depth among the crew, click a sailor to approach, or walk close and speak. Each sailor can explain their trade or share a personal story. A specific follow-up lets the captain respond to that memory. Working together restores up to two hull once per recruit. Conversation stays available afterward. Return through the wheel or the chart or resume control.

The local generator draws four distinct home ports from twelve across several regions. Names come from the corresponding port. Voyage seed and encounter slot determine appearance and motive. Skill uses a separate draw. The same face appears on the pier, on deck, during dialogue and in the final company record. The ending shows where each person joined and where they came from.

### Real-time ship combat

The simulation advances at 60 steps per second. The camera frames both moving ships. The captain can steer while firing. The opening pass brings the ships alongside one another, then the enemy tries to circle and close the gap. Aiming assistance leads the target at the moment of discharge. A course change during flight can evade an impact. Fire controls show readiness, range restrictions and reloads. Pause freezes ships, ammunition and projectiles.

| Weapon or action | Use and current tuning |
|---|---|
| Broadside | Fire from either flank when the arcs turn turquoise. 6 damage inside 690 m. About 2.7 seconds to reload. |
| Chain shot | A swivel weapon reaches 870 m in any direction. 3 damage. Slows the target for about 3.3 seconds. A hit during the warning interrupts a volley. About 5.6 seconds to reload. |
| Brace | Stop up to 10 damage per impact for about 2.1 seconds. About 6.4 seconds to recover. |
| Stormcall | A lightning strike for 12 damage. |
| Sheltering Tide | Restore up to 8 hull and ward the ship for about 3.8 seconds. |

Nightjar begins with 18 hull. Damage carries between encounters. The 16-hull Reef Raider teaches the first pass with single volleys. The 30-hull Widow fires more often and alternates single and spread fire. Red targets lock ahead of the ship before the enemy fires. Turn, reef or accelerate out of the zone, time a brace, or tangle the rigging before discharge. Enemy hits gain 3 damage after a minute. Zero hull ends the run immediately.

The first victory teaches one spell. Each weapon hit or successful block earns one charge toward a maximum of three in the return fight. Casting spends three and starts a six-second cooldown. Practice lets a player try the learned spell before risking the return.

### Controls and presentation

| Context | Keyboard | Pointer |
|---|---|---|
| Menus and encounters | Number keys | Choose a card or a destination |
| Sailing and combat | A/D turn, W full sail, S reef. Arrows also work | Hold the matching controls. On passage, click the water to steer |
| Passage | 1 skip, 2 switch helm, 3 walk deck | Passage controls |
| Free sail | 1 chart, 2 practice battle, 3 deck | Sailing controls |
| Combat | Space or 1 fire, 2 brace, 3 chain, 4 cast, P pause, 5 leave drill | Weapon controls, pause and exit drill |
| Deck | WASD or arrows, E interact, 1 or 2 approach, 3 return | Click the boards, sailor, wheel or return |
| Motion | M | Motion switch |

Use watercolor anime illustration with an adult crew. Build translucent skin washes, small reserved highlights, dry hair strokes and irregular pigment blooms from each seeded profile. Carry the cold-press paper texture across the islands, sea, canvas sails and deck. Apply pigment diffusion before drawing the controls to preserve their sharpness. Use luminous peach, violet and deep indigo skies, layered peaks, lanterns and broken turquoise reflections. Project animated sails, hull, rigging and sprite-like figures into depth. Let the moving wake show the path of a turn. Keep hit zones, sail silhouettes and weapon feedback legible at 960 × 540 and above. Reduced motion suppresses decorative drift and bobbing. Essential steering, weapon travel and movement remain visible. Pause is always available during a fight.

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
