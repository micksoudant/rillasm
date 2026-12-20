# ADR-0092 — Prepare a relocatable Linux installation and separate host evidence

Date 2026-12-20

Status Accepted

## Context

The [2.3 gate](0088-release-gates.md) and [issue 51](https://github.com/micksoudant/rillasm/issues/51) need repeatable installation evidence. A copied launcher alone loses its Python modules and native drivers. A successful cross-link says little about installing on another OS. This work runs in parallel with unfinished 2.2. It changes no milestone status, version, release order or tag.

## Decision

Offer [an optional installer](../../tools/install.py) for Linux x86-64. Keep the existing source workflow. Check the launcher interpreter, native tools and a C11 link, require a new destination, copy an explicit list of runtime files and notices, and verify the copied launcher. Remove a failed copy only after creating that directory ourselves. Keep the layout relocatable. Trust the source, paths and toolchain as in the [2.x contract](../STABILITY.md).

Use [a local archive replay](../../bench/install23/README.md) with a fresh working directory, a controlled native PATH, a moved installation and an independent C caller. Distinguish native execution, cross-builds, emulation and missing evidence for each host. Preserve the Python compiler and all public commands unchanged under [ADR-0091](0091-human-review.md).

## Alternatives

Running from an extracted tree works and remains the baseline. A symlink back to that tree would break after removal. Copying an entire working checkout risks including caches and unrelated files. In-place upgrades could mix old and new modules. A package registry, privileged prefix and automatic tool downloads introduce dependencies unnecessary for this test.

## Evidence

See the [ledger](../LEDGER.md) and [commands, matrix and raw logs](../../bench/install23/README.md). The first clean v2.1.0 counter returned 2 and the linked C oracle passed. Three more extractions and three relocated installs repeated both checks. Hiding GCC failed with E_TOOLCHAIN and no object. AArch64 GCC built both executables and QEMU ran them successfully. No native ARM64, Windows or macOS run.

Independent review confirmed refusal of occupied paths and successful relocation. Replace a locale-sensitive error check and enable direct test invocation. A separately declared C prototype could mask a missing generated declaration. Require the actual type with C11 _Generic and reject a header missing that declaration. Independent review also verified wrong width and constness controls. The [review replay](../../bench/install23/review.log) passed for both native paths and the installed ARM64 cross-build under emulation.

The first archive suite ran 180 tests with five skips because the selected Clang lacked wasm32. The reviewed tree passed all 181 after adding the header test and selecting Clang and LLD 22.1.8, Node 26.15.0, cross GCC 16.2.0 and QEMU 11.1.4. The five unchanged stable tests passed separately. No language or optimization change, author-cost claim or new platform guarantee.

## Consequences

The maintainer must update the file list when runtime dependencies change. [Tests](../../tests/test_install.py) compare the installed compiler directory with the source files and exercise failure cleanup. Use a fresh directory per revision. Switching back to source or a previous copy requires only changing PATH. Installation adds a preflight and copy step. Retest the eventual release archive, complete the remaining roadmap reviews and collect native evidence before extending host support.
