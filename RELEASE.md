# RillASM 1.0.1

Mick Soudant created RillASM. Version 1.0.1 is the first open source distribution under the [Apache License 2.0](LICENSE). It adds [attribution](NOTICE), [citation metadata](CITATION.cff), [contribution guidance](CONTRIBUTING.md) and [naming guidelines](TRADEMARK.md). The standalone skill carries the license and notice. Only the version labels changed in the compiler.

Version 1.0.0 established the [1.x compatibility contract](docs/COMPATIBILITY.md). It retains the behavior of 0.9.0. Keep ordinary UTF-8 source, project manifest 1 and diagnostic schema 1. Regenerate C headers and rebuild binaries with the matching compiler. Install the entire skill directory together.

Try `./rill test examples/projects/rollup --json` on Linux x86-64. The [agent entry point](skills/rillasm/SKILL.md) leads to module and record rules, typed views, lifetime checks, library signatures and the edit loop. Use [the CLI reference](docs/schema/1/README.md) for machine responses. The examples include a separate C caller. The apps include Skylark, which requires SDL3 for interactive play.

Review the [target matrix](docs/PLATFORMS.md) before deploying. General code uses GCC. Direct assembly, dispatch and tuning cover selected x86-64 kernels. Linux AArch64 execution was verified through QEMU. Native ARM host performance and macOS execution remain unverified. Freestanding kernels, concurrency, inline assembly and experimental source adapters are outside the stable contract.

The [evidence ledger](https://github.com/micksoudant/rillasm/blob/main/docs/LEDGER.md) records workload-specific results and regressions. Agent token counts use visible traffic where full telemetry is unavailable. No universal speedup or cost reduction is established.
