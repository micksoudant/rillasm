# Headless compiler workload

This fixture exercises the [pirate game requirements](../../docs/demos/PIRATE_CREW.md) before the separate graphical build. The seeded C simulation calls [two RillASM maps](tides.rk) through a generated header. Its script covers both spell choices, a rescue, duplicate skills, missed deadlines, hull loss, final battles and restarts. It prints one JSON record per kernel call with `-DTRACE`. The [saved trace](trace.json) stores those rows as an array.

From the repository root on Linux, using a fresh output directory and GCC, run

```sh
mkdir -p bin/berth
./rill header demos/berth/tides.rk -o bin/berth/tides.h
./rill obj demos/berth/tides.rk -o bin/berth/tides.o
gcc -O2 -Ibin/berth demos/berth/voyage.c demos/berth/replay.c bin/berth/tides.o -o bin/berth/check
bin/berth/check
```

Success is silent. On AVX2 hardware add `--target avx2` to the object command for the direct backend. For the WebAssembly check, use a wasm32-capable Clang, wasm-ld and Node.

```sh
./rill wasm demos/berth/tides.rk -o bin/berth/tides.wasm
node demos/berth/verify.js bin/berth/tides.wasm
```
