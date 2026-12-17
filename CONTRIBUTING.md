# Contributing to RillASM

Mick Soudant maintains the [upstream repository](https://github.com/micksoudant/rillasm) and decides which changes ship as official releases. You can experiment and publish independent forks under the [Apache License 2.0](LICENSE). See the [naming guidelines](TRADEMARK.md).

## Propose a change

1. Check [existing issues](https://github.com/micksoudant/rillasm/issues). For a bug, include the smallest example, compiler version, target, expected result and observed result. Remove credentials and private data.
2. Work in a branch of your fork. Read the [project rules](https://github.com/micksoudant/rillasm/blob/main/AGENTS.md). Add or update an [architecture decision record](https://github.com/micksoudant/rillasm/tree/main/docs/adr) in each commit. Explain alternatives, affected interfaces and evidence.
3. Run `python3 -B -m unittest discover -s tests -v` in the development checkout and exercise affected demos. Include a regression for each bug. For optimizations, compare identical inputs and report hardware, timings, spread and losses.
4. Stage your changes and run `python3 -B tools/check_adrs.py --staged`. Open a pull request against main. Link the issue, decision and test results. The maintainer verifies integration on upstream main.

## Rights and credit

Submit only contributions you have the right to license. Identify any third-party material, its origin and applicable terms. Under section 5 of the Apache License 2.0, contributions intentionally submitted for inclusion are licensed under those terms unless you explicitly state otherwise. Discuss different terms before submitting. This project does not require copyright assignment.

When redistributing the project, include the [license](LICENSE), keep applicable [attribution notices](NOTICE) and mark changed files as described in section 4. Generated C can contain RillASM runtime code, and binaries can incorporate it too. Account for that code and separately licensed dependencies when distributing builds. Writing your own source in RillASM does not by itself change its license.
