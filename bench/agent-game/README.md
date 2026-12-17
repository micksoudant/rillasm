# Independent game build · The Last Berth

One new session received the [brief](brief.md), a black-box copy of [alpha 2](https://github.com/micksoudant/rillasm/tree/85cadf1) and its skill directory. It could use local tools and system library references. It had no access by instruction to earlier demos, art, the prior conversation or compiler internals. This was an instruction boundary on a shared machine. The builder reported issues as it worked. The parent evaluated the first playable checkpoint separately from later changes to the game brief.

## What worked and what changed

The first logged `check` succeeded. The same 159-byte, 60-token [source](../../demos/last-berth/rules.rk) survived into both editions. The skill and host supplement cost 237/233 tokens combined on o200k_base/cl100k_base. The [ledger](../../docs/LEDGER.md) counts the product brief, skill, rules and C state separately. The game is mostly C. These source and guide counts cannot tell us the total cost per correct game.

The first audit used portable assembly for Linux and a relocatable WebAssembly object. Through the successful direct AVX2 experiment, the log recorded 49 compiler invocations including help, repeated builds and two failed backend probes. Both errors were `E_DIRECT`. Default and baseline x86 targets rejected forced direct library output. Specifying AVX2 worked. This motivated a more precise target diagnostic. The builder inferred mask syntax on its first try and requested a precedence guide. The revised [host supplement](../../skills/rillasm/LINK.md) adds one. A new blind trial would be needed to test transfer.

The builder corrected failed test scripts, unsigned offsets in portrait drawing, a hull-health conversion, a too-long action history, event initialization and scaled click handling. The parent and independent reviewers then tested the game and corrected a stale skip action across screen changes, ordered portrait draws, clarified delivery and rescue prompts and used fixed-count inline definitions. Those changes belong to the integration. They were unavailable in the independent kit.

## Reproduce the comparison

Run on Linux with GCC, GNU size and Python. Pick an available CPU in place of CPU 4 if necessary.

```sh
taskset -c 4 python3 -B bench/agent-game/measure.py
python3 -B -m unittest discover -s tests -p test_voyage.py -v
```

The [harness](measure.py) builds one C11 replay program in alternating order with two forms of the same rules on the same compiler. Each executable runs [900,000 journeys](replay.c), two spell paths and a defeat in equal proportions, with rendering disabled. Timings include the host state transitions. Build time includes generating rules, GCC compilation and linking the replay host. No display, player input, Rust or Go comparison is involved.

| Linux x86-64, GCC 16.2.1, 12 samples | Separate object | Inline definitions |
|---|---:|---:|
| Median ns per simulated journey | 163.04 | 120.48 |
| Range, ns | 157.05–167.54 | 116.98–127.13 |
| Median build, ms | 238.04 | 159.28 |
| Range, ms | 218.92–306.94 | 151.15–176.18 |
| Text bytes | 8,296 | 6,754 |

The [raw results](result.json) record 1.35× faster simulation and 1.49× faster replay builds on one Ryzen 9 7940HS. Each mode passed 263,361 scalar checks and 324 assignments of crew skills, spells and rescue choices. The [sample trace](calls.csv) has three arguments, count and result after each rule name. Seed rows close each example with its story and state hash. The final row gives the totals from 10,000 checked journeys and 24 fare controls.

The local [voyage header](voyage.h) freezes the first simulation for the benchmark and tests. The [live game](../helm/README.md) has its own parity checks.

## Compare the first shipped editions

Use the [v0.1.0 source](https://github.com/micksoudant/rillasm/tree/e0ae0a2/demos/last-berth) for this historical page test. Build both editions in that checkout with the default inline mode, then run

```sh
gcc -O3 -std=c11 -Ibin/last-berth/linux-inline -Idemos/last-berth bench/agent-game/parity.c -o bin/last-berth/parity
node bench/agent-game/parity.js "bin/last-berth/The Last Berth.html" bin/last-berth/parity
```

The [differential test](parity.js) compares action acceptance and 32-bit state hashes after four fixtures and 1,000 seeded input sequences. It found zero differences in 128,105 steps including 53,723 rejections. Both builds share state code, so these checks can miss common logic defects. The arithmetic and route oracles are separate.

At the independent checkpoint, five native measurements of 100,000 replays including the hash took 38.00–40.34 ms. Three Chromium samples took 50.70–53.40 ms. Warm battle rendering alone took 10.58–11.86 ms per frame in Cairo and 8.29–8.46 ms with Canvas readback. The renderer paths differ. These observations exclude real display latency and have no matched machine baseline. They do not predict frame rates or human enjoyment.
