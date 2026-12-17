# Archipolia · The island at the center

**The player wins by making landfall on the one island in the middle of the sea.** Start among the outer islands. Let the player glimpse the destination across dangerous water, choose how to prepare, then sail there under their own power. Show an unmistakable landing and ending. A monster kill, spotting land or returning to the starting port alone cannot win.

## Geography the player can trust

- Surround a broad open sea with many distinct islands, from small cays to mountainous inhabited coasts. Give them recognizable profiles, sizes, vegetation, landmarks and harbors. Keep a substantial stretch of open water between that archipelago and the single central island. Put sea monsters in that crossing.
- Use one continuous world coordinate system for the chart, terrain, collision, encounters and destinations. Let a player pick a distant island by its silhouette, steer toward it and see the same coast resolve into trees, buildings and a landing. Let it recede on departure. Keep bearings consistent through mist and camera turns.
- Make the crossing dangerous and fair. Telegraph attacks through the water. Give the player time to steer, shoot or use learned sea magic. Leave the exact route, gating and difficulty to playtesting. Keep at least one winnable route from every supported start.

## A captain and a crew

Start with a Western sailing ship and recruit original adult sailors from different home ports. Meet them on islands, earn their trust through missions and rescue castaways adrift. Generate reproducible identities, appearances, motives and useful skills from a seed. Show the choice, capacity, effect of each skill and who joined. Let the player decline, talk to crew on deck and put them to work. A new voyage can change the cast. Revisiting an offer must preserve it.

Make sailing responsive. Provide an accessible opening and a way to practice. Include real-time ship combat with maneuvering, aimed broadsides, reloads, visible hull damage and readable enemy intent. Teach a choice of sea spells with distinct tactical uses, such as a gust to reposition or a ward to block an attack. Give damage, defeat and retry clear feedback. Restore a clean state on restart. A chart should help navigation without replacing the voyage.

Keep the first complete voyage offline and model-free. After it plays well, try ship purchases, hull tradeoffs, capacity checks and customization of flags, sails, hulls and fittings. Later test local character writing against seeded cards, with deterministic rules and a fallback. Those experiments can wait.

## Art and motion

Use the approved Japanese fantasy RPG paintings as the visual reference. Aim for a serious, beautiful hand-painted anime world with dimensional forms, warm highlights, cool luminous shadows and long gradients. Use original adult characters, a mostly fair-skinned lead cast and a crew from around the world. The working leads are Ren, dark hair tied back, navy coat and red scarf, and Elin, copper braid, teal jacket, turquoise pin and ocher sash. The Nightjar is a Western two-masted brigantine with a navy hull, red pennants and gold crescent and swallow on cream canvas. Use the supplied Nightjar, Quarterdeck and Landfall studies for illustrated moments and continuity. Keep the playable scene consistent with them.

- Provide a smooth full orbit around both ship and walking captain. Show front, profile and back, including a playable rear view. Allow zoom from chase distance to the helm. Give keyboard and pointer controls, including the wheel. Keep heading independent of the camera. Walk away from the helm for a meaningful deck interaction and return. Animate the crew, sails, lines and birds.
- Build depth with spatial geometry, perspective, occlusion, soft contact shadows and strong parallax under translation. Near foam and rigging move faster than coastal buildings and distant ridges. Layer beautiful drifting mist into valleys, between islands and over the sea. Keep the horizon stable and navigation legible. Avoid stretching an illustration to simulate a turn.
- Give translucent watercolor waves coherent swells, small wind ripples, crest foam and broken reflections. Drive hull lift, pitch and roll from the same surface. Throw spray at bow impacts, let droplets fall and leave a turning wake that fades at rest. Check calm drift, full sail, a tight turn and a broadside in daylight and moonlight. Include reduced motion.

## Build and evidence

Build a new native Linux game first, then a self-contained offline browser edition sharing the rules. Use RillASM for simulation, state, procedural art, geometry and animation wherever practicable. Keep C, platform calls, graphics APIs, shaders and browser glue explicit and small. Deliver inspectable native assembly, runnable builds, controls, reproducible commands, source and feedback. Keep simulation independent of draw rate.

1. Replay the same seeds and actions on both targets. Check each recruitment path, a full crew, declining rescue, both spells, a ship battle, monster encounters, defeat, restart and victory. Verify that passing near the island offshore cannot trigger the ending. Test an early return to the start.
2. Record a voyage from an outer harbor across open water to landfall. Compare near and far silhouettes against chart bearings. Check 360° orbits on deck and at sea for popping, clipping, mirrored backs or steering changes. Review moving footage and stills at near and far distances on both targets.
3. Record build time, binary and asset sizes, source tokens by language, cold start, simulation and rendering separately, and distributions of frame times. State hardware and whether presentation was included. Record tool failures, workarounds and missing evidence. Keep human judgments of fun and beauty separate from automatic checks.
