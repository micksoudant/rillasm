# The Last Berth · Live sailing

Captain the *Nightjar*. Find two hands for your ship and reach Lantern Harbor before the eighth watch ends. A stranger waves from a broken spar between the islands. You can save her, but will you still make it home?

## Play

[Download v0.2.0](https://github.com/micksoudant/rillasm/releases/tag/last-berth-v0.2.0). Extract the Linux x86-64 archive and run `./berth` with SDL2, Cairo and glibc 2.38 or newer. Or save the single HTML file and open it in a desktop browser. Both work offline without Python. Use a landscape window at least 960×540. Liberation Serif and Sans are the reference fonts. The game is silent.

Press **4** to sail freely and **2** to start a practice battle. **5** leaves the drill. Your voyage and hull are restored after practice.

Press **1** on the title screen to begin a voyage. Click a destination, review the fare and confirm. Every matching skill saves one watch per crossing on that route, starting on the next leg. Duplicate skills do not stack.

| Where | Keys and actions |
|---|---|
| At sea | **A/D** turn, **W** full sail, **S** reef. Arrows also work. Click the water to set a bearing. On passage, **2** switches between manual and automatic steering, **1** skips travel. |
| In battle | Bring either flank to bear. Fire with **Space** or **1** when the arcs turn turquoise. **2** braces against incoming shots. **3** fires a chain shot that can interrupt a warning. Steer clear of red targets. **P** pauses. |
| After victory | Learn **Stormcall** or **Sheltering Tide**. Earn three charges by hitting or blocking in the return fight, then cast with **4**. |
| At the islands | Visit a pier or take the sealed chart from Kite Cay to Bell Island to meet the apprentice. A castaway can join you or ride as a passenger if both berths are taken. |
| On deck | Press **3** from the chart or while sailing. Walk with WASD, talk with **E**, or click a sailor to approach. Ask about a memory and respond. Each crewmate can help restore up to two hull once. **3** leaves a conversation or returns from the deck. |
| Throughout | Use the numbered choices or click the controls. **M** reduces decorative motion. **Esc** exits on Linux. Start again with the same draw or try another seed after the ending. |

## Build from the repository root

Use the [compiler prerequisites](../../README.md#run-it), Bash, pkg-config, SDL2 and Cairo development files. The browser build also needs Clang with wasm32 support, wasm-ld and GNU base64.

```sh
demos/last-berth/build
bin/last-berth/berth --seed 17
demos/last-berth/build web
```

Open `bin/last-berth/The Last Berth.html` directly. Append `?seed=17` to the URL for the same draw. The default seed is 7. Both builds use the checkout's inline C11 output. To link the three voyage rules as objects, use `demos/last-berth/build linux object` or `demos/last-berth/build web object`. The paint mixer remains inline.

## Replay and check

```sh
bin/last-berth/berth --replay 17 '11113.90;1.180;12.120;b.30;a.60;1.30;11111121121113.90;1.180;12.30;4.60;3.29;'
bin/last-berth/berth --replay 17 '1111.1226;'
demos/last-berth/native-test
node demos/last-berth/verify.cjs
bin/last-berth/berth --bench
demos/last-berth/record
```

The first log returns with 18 hull, two crew and eight watches spent. The second sinks in the opening engagement. The Linux tests use SDL's dummy driver. The offline browser script reads the native logs and needs Playwright with Chromium at `/usr/bin/chromium` or `CHROMIUM`. The optional recorder uses FFmpeg with libx264 and ffprobe. Screenshots, logs and `voyage.mp4` go to `bin/last-berth`.

Quit on Linux to print the log or use `read(game.historyText())` in the browser console. Numbered commands record choices, weapons, crossings and repairs. A dot and a count terminated by a semicolon advance battle time at 60 ticks per second. Letters a through p encode held steering bits 0 through 15 in left, right, full, reef order. Replays capture the voyage and fights. They omit canceled previews, deck position, free sailing and conversation without a repair. Recording stops near 131,040 bytes. Use the [first voyage](https://github.com/micksoudant/rillasm/releases/tag/last-berth-v0.1.0) for old turn-based logs.

## What RillASM does

An independent builder wrote the [travel, damage and healing rules](rules.rk). Integration added the [watercolor mixer](pigment.rk) that combines four samples twice per pixel. The C host owns [voyage state](voyage.h), [ship physics](live.h), [procedural art](art.h), [dialogue](deck.h) and input. Linux uses SDL2 and Cairo. The browser uses embedded WebAssembly and Canvas. See the [experiment and controls](../../bench/helm/README.md) for what was measured.

On Linux the renderer divides the sky, paper preparation and wash into bands on up to four CPU threads. Run `BERTH_SERIAL=1 bin/last-berth/berth --bench` for the single-thread control. The workers sleep between passes and never call Cairo or change the simulation.

## Application experiment

From the checkout root run `demos/last-berth/build linux app` and `demos/last-berth/build web app`. These replace the local build outputs. The native build leaves inspectable assembly at `bin/last-berth/linux-app/berth.s`. The [application files](app/) share simulation and artwork across targets. SDL2, Cairo, threads, formatting, platform events and Canvas bindings remain host work. Omit `app` to rebuild the original inline control. See the [experiment](../../bench/application/README.md).
