# The same game in two languages

Compare the existing C game with inline .rk kernels and an application port sharing the same kernels, Linux host, renderer threads and scenarios. [Final samples](result-final.json) follow the last alpha 3 review. [Earlier samples](result.json) predate the range and external call fixes. See the [ledger](../../docs/LEDGER.md) for both.

From the checkout root, provide GCC, SDL2 and Cairo development files, pkg-config, GNU size and Python. The token counter needs Node and js-tiktoken 1.0.21. Run the benchmark alone. It replaces the local game outputs.

```sh
node bench/application/tokens.cjs
python3 -B bench/application/measure.py
demos/last-berth/build linux app
demos/last-berth/native-test
demos/last-berth/build web app
node demos/last-berth/verify.cjs
```

The last two commands need Clang with wasm32 support, wasm-ld and Playwright with Chromium. The verifier uses the native log. The source counter excludes platform code, tests, generated output and tool traffic. It compares tokens per file, including the same two kernels. It preserves lexical boundaries when removing whitespace. The compact controls were counted only.

Six paired runs alternate which system builds first. Columns are wall milliseconds for native build, one million scalar rule triples, 1,000 replays with hashes, first battle render, mean of 100 warm renders, then GNU size text bytes. The JSON keys are `inline` and `app`. The first pair compares both native logs and 16 PNGs. Every run checks two fixed results. Rendering excludes presentation. The build comparison includes checking, native optimization and linking, with separate assembly output in application mode. The modes use different compiler flags and lowering. This cannot isolate the cost of syntax or prove speed against Rust or Go.

The [small trials](trials/) retain the accepted programs with the current range braces. Both agents used a draft guide. Only the ship author succeeded on the first attempt.

## Alpha 4 checks

For a checkout of alpha 3 at OLD, use `python3 -B bench/application/check.py OLD/rill ./rill` from the repository root. The counter first asserts identical emitted C, then times 12 pairs of fresh processes alternating order. See [check samples](check.json). This is only the check command. [Repeated game samples](result-4.json) include all build steps and the Linux host's use of standard library semantics. Use the same game procedure as above.

The published samples use standard Python with assertions enabled. After independent review the check timer was hardened to run the commands even with optimized Python, and the full game runner rejects disabled assertions.
