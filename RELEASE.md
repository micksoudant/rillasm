# RillASM 1.1.0

Agents can now look up one operation, check an argument list and patch a function without rewriting the file. The default skill and the [1.x contract](docs/COMPATIBILITY.md) stay in place. Keep your 1.0 sources, project manifests and schema 1 clients. Install the entire skill and launcher together, regenerate headers and rebuild binaries.

## Try the short workflow

```sh
./rill ref start
./rill ref loops,bytes
./rill symbols examples/projects/rollup --name add -q
./rill test examples/projects/rollup -q
./rill compact examples/lines.rill -q
```

The [optional starter](skills/rillasm/SHORT.md) costs 148 o200k tokens. Use `rill ref repair` for positional calls and record allocation, and `rill ref speed` for tuning ideas. In a trusted working copy, `rill edit FILE` returns the revision and main function. Supply a checked body or exact replacements on stdin with `--apply REV`. Review [edit restrictions and responses](docs/schema/1/README.md) before writing. Retain the original when using compact output.

## What changed for agents

In a [four-task study](https://github.com/micksoudant/rillasm/tree/main/bench/transfer), three fresh contexts per model and workflow wrote or changed CLI programs. Both models using the short profile passed all 12 first drafts. Visible tokens per correct solution fell from 811.42 to 180.75 on GPT-6.3 Astra and 917.25 to 187.33 on GPT-6.2 Sol. All six 1.0.1 authors opened the long application reference. Rust and Go used fewer visible tokens than the new profile. The 30% lead over each remains an open goal.

The [repair follow-up](https://github.com/micksoudant/rillasm/tree/main/bench/blueprints/followup) measured 31.5% fewer visible tokens for ordinary repairs after revising the guidance on one known task. Static record methods remain experimental. The [ledger](https://github.com/micksoudant/rillasm/blob/main/docs/LEDGER.md) includes unsuccessful attempts, timing regressions and uncertainty. Counts include visible instructions, lookups, feedback and submissions. Private reasoning, orchestrator traffic and billing are outside the measurement.

## Deployment

Review the [target matrix](docs/PLATFORMS.md). General programs use GCC. Selected x86-64 kernels can use the direct assembly backend. Linux AArch64 runs under QEMU in the test matrix. Native ARM performance and macOS execution remain unverified. Skylark requires SDL3 for interactive play.

Created by [Mick Soudant](https://github.com/micksoudant). Version 1.0.1 introduced the [Apache License 2.0](LICENSE) distribution with [attribution](NOTICE), [citation metadata](CITATION.cff), [contribution guidance](CONTRIBUTING.md) and [naming guidelines](TRADEMARK.md).
