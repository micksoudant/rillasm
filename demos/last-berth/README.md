# The Last Berth · First voyage

Captain the *Nightjar*. Find two hands for your ship and reach Lantern Harbor before the eighth watch ends. A stranger waves from the water between the islands. You can save her, but will you still make it home?

## Play

On Linux with SDL2, Cairo, a C11 compiler, pkg-config and the [RillASM build prerequisites](../../README.md#run-it), run these commands from the repository root.

```sh
demos/last-berth/build
bin/last-berth/berth
```

For the browser edition, put Clang with wasm32 support and wasm-ld on PATH, then run `demos/last-berth/build web`. Open `bin/last-berth/The Last Berth.html` in a browser. The entire offline game fits in that file. Neither edition needs Python at play time. Use a landscape window at least 960×540. Liberation Serif and Sans are the reference fonts.

Click choices or chart destinations, or press **1–4**. **Space** skips a crossing or exchange. **M** toggles motion. The browser respects the system reduced-motion setting. **Esc** exits the Linux game. Restart from the ending screen with the same crew draw or try a new seed.

- The chart shows the cost before you commit. A matching skill saves one watch per crossing starting on the next leg. Two of the same skill do not stack.
- At Kite Cay, take the sealed chart to Bell Island to meet the apprentice. Pier volunteers and a castaway can also join. You can rescue a passenger even if both berths are taken.
- Read the enemy's intent. A chain shot can cancel a volley. Bracing primes your next broadside. Your hull damage carries over. Learn Stormcall or Sheltering Tide after the first duel, then charge it in the second. Brace and attack before the sea grows rough after round twelve.
- Plan for the trip home. The harbor accepts a crew arriving on the eighth watch if the final rival is defeated.

## Replay and check

From the repository root, after building both editions, run

```sh
bin/last-berth/berth --test
bin/last-berth/berth --replay 17 11111321111111211211132141
demos/last-berth/native-test
node demos/last-berth/verify.cjs
bin/last-berth/berth --bench
```

The replay ends with 7 hull, two crew and eight watches spent. Its log includes automatic crossings. Canceled previews are removed. A browser URL can end with `?seed=17`. Native UI checks use SDL's dummy driver. Browser checks use Playwright with Chromium at `/usr/bin/chromium` or the `CHROMIUM` environment variable. Both write screenshots under `bin/last-berth`.

## What RillASM does

[Three checked rules](rules.rk) compute fares, remaining hull after attack and defense, and capped healing. The host passes one lane per call. Both preview and resolution use the same formulas. [C](voyage.h) owns the seeded draws and state machine. [Shared art](art.h) and [UI](ui.h) use Cairo on Linux and Canvas in the browser. The browser embeds WebAssembly with both rules and state.

The default build uses `header --inline` from the current checkout. For ordinary objects run `demos/last-berth/build linux object` or `demos/last-berth/build web object`. Each replaces its edition. See the [independent build evaluation](../../bench/agent-game/README.md), [design](../../docs/demos/PIRATE_CREW.md) and [license](../../LICENSE).
