# The Last Berth · Live sailing evaluation

The [independent builder](../agent-game/README.md) completed a second brief in the same session with the same compiler kit. The new requirements included a helm, moving naval combat, a walkable deck, crew dialogue and watercolor illustration. Its [three rules](../../demos/last-berth/rules.rk) needed no changes. The [ledger](../../docs/LEDGER.md) preserves the submission measurements and its direct AVX2 regression. Results below include review fixes and the integrator's 41-token [paint mixer](../../demos/last-berth/pigment.rk).

## Check the live game

Follow the [build and play instructions](../../demos/last-berth/README.md) for both editions, then run these commands from the repository root with GCC, Node and Python 3.

```sh
gcc -O3 -std=c11 -ffp-contract=off -Ibin/last-berth/linux-inline -Idemos/last-berth bench/helm/compare.c -lm -o bin/last-berth/compare
bin/last-berth/compare > bin/last-berth/fragments.txt
node bench/helm/compare.cjs "bin/last-berth/The Last Berth.html" bin/last-berth/fragments.txt
taskset -c 4 python3 -B bench/helm/measure.py
```

Choose an available CPU in place of CPU 4 if necessary. [Native](compare.c) and [embedded WebAssembly](compare.cjs) agreed on 55,468 checks of voyage hashes and available weapons over 1,848,994 ticks. The 1,536 duels cover 512 opening fights and 512 return fights per spell with seeded helm and weapon inputs. The tick count includes scripted introductions. State hashes include quantized live motion, cooldowns and shots. They can miss collisions, sub-threshold drift and shared bugs. The comparison checks both browser linkage modes.

The integrated [native suite](../../demos/last-berth/checks.h) completed a winning route on 10,000 seeds per spell. The randomized controller won 299 and sank 201 times without a replay mismatch. The same controller on the submission won 278 times before the Brace fix. This measures one strategy. Sixteen SDL scenarios and 35 offline Chromium replay comparisons passed, including a victory at the eighth watch and an idle defeat. Neither browser input nor actual SDL display latency is part of the timing comparison.

## What changed when we moved pigment mixing into RillASM?

The wash samples four pixels with weights 7, 3, 2 and 4. Their sum is 16. The largest weighted channel is 4,080, so 16-bit spacing keeps red and blue independent. One operation handles those two channels and another handles green. A 1280 × 720 wash evaluates 1,843,200 logical one-lane expressions. The compiler can fold the constants and calls. The [oracle](../../demos/last-berth/oracle.h) tests 65,536 inputs per target against three independent channel sums, including all 16 black and white combinations.

[Measure](measure.py) compares three builds in all six orders with the same host and flags. The C control restores only the original mixing expressions. The object control changes the linkage of the three voyage rules and retains the inline mixer. Each produced byte-identical PNGs for four seed 7 snapshots. Rule and replay checksums were 31557651 and 2763998053.

| Linux x86-64, GCC 16.2.1, median [min–max] in ms | C mix, inline rules | Inline all | Inline mix, object rules |
|---|---:|---:|---:|
| 1 million scalar rule triples | 3.016 [2.971–3.054] | 3.019 [2.967–3.036] | 5.041 [4.915–9.962] |
| 1,000 live replays and hashes | 63.28 [62.35–64.28] | 63.12 [62.32–63.66] | 64.59 [62.90–79.30] |
| First battle frame | 177.61 [172.34–181.33] | 176.85 [173.03–179.05] | 176.01 [173.08–265.69] |
| Warm battle frame, 100 per sample | 17.57 [17.28–18.96] | 17.09 [16.86–25.42] | 17.33 [16.91–22.78] |

[Raw samples](result.json) list scalar, replay, cold and warm times in order. One Ryzen 9 7940HS, CPU 4, GCC `-O3 -ffp-contract=off`. The host had concurrent work including video encoding. Warm frame ranges overlap. The results support keeping the mixer in RillASM with equivalent pixels. They do not establish a rendering speedup. Inlining cuts scalar loop time, while motion dominates the replay. The browser's three integrated warm samples were 17.99, 17.85 and 17.96 ms with Canvas readback. The Linux benchmark excludes SDL presentation. Compare the [first voyage](../agent-game/README.md) separately because it used turn-based combat.

## Open questions

The two reviewers caught misleading weapon feedback, timing and input errors. The forgiving first raider can still be defeated without steering. Some seeded portraits look similar. Test whether new players can find the helm, anticipate a shot and meet a crewmate unaided. No human enjoyment, general agent success rate, Rust or Go comparison follows from this trial.
