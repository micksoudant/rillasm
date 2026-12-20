# Installing and verifying RillASM on Linux x86-64

This is [2.3 preparation](../../docs/adr/0092-installation.md). The [2.x contract](../../docs/STABILITY.md) and release order stand. The compiler still reports 2.1.0.

## Use a local copy

Start at the root of a trusted source tree containing [tools/install.py](../../tools/install.py). Use Linux x86-64, a POSIX shell at /bin/sh, Python 3.10+ as python3, GCC, GNU binutils (as and ld) and libc development files. The existing `./rill` commands still work directly from source, including on the v2.1.0 tag where there is no installer.

Choose a **new directory** under a writable parent on a filesystem that permits execution. This example uses a temporary directory. For longer use, choose a permanent parent and add the installation directory to your own PATH when needed.

```sh
parent=$(mktemp -d)
python3 -IB tools/install.py "$parent/rillasm" &&
(
    export PATH="$parent/rillasm:$PATH"
    rill --version
    rill check demos/count.rk --json
    rill build demos/count.rk -o "$parent/count"
    printf '\000\177\200\377' | "$parent/count"
)
```

Expect a version banner, a successful check and `2`. Keep the whole directory together when moving it. The launcher finds its compiler and native drivers beside it. The optional Python batch helper is included. Examples, guides, tests and build caches stay in the source tree. No downloads, pip packages, system writes or shell profile edits are needed. To upgrade, use a fresh directory and switch PATH. To uninstall, remove that PATH entry and discard only your dedicated copy.

If Python cannot start, check `python3 --version` and PATH first. The installer checks the launcher's Python version, looks up the native tools and tries a C11 compile and link before copying. Resolve a missing tool or development header with the host's normal toolchain setup. For an existing destination, pick an unused name. A failed copy cleans up its own new directory. A successful version check alone gives no evidence that native code works.

## Platform evidence · 2026-12-20

| OS and CPU | Native installation and execution | Cross-build from Linux x86-64 | Emulation | Evidence or gap |
|---|---|---|---|---|
| GerbOS (Arch Linux) x86-64, Ryzen 9 7940HS | Passed from tag and relocated package | — | — | [First extraction](first.log), [tag repeats](baseline.log), [installed repeats](installed.log), [review replay](review.log) |
| Linux ARM64 (AArch64) | Untested | Passed ELF64 executable, object and C link | Both programs passed QEMU user mode | [Cross GCC 16.2.0 and QEMU 11.1.4](review.log). No physical ARM64 host tested |
| Windows x86-64 / ARM64 | Untested | Untested | Untested | No Windows host or native toolchain exercised |
| macOS x86-64 / ARM64 | Untested | Untested | Untested | No macOS host or native toolchain exercised |

Only Linux x86-64 is guaranteed. The ARM64 tests run the **generated programs** under emulation. The compiler and installer ran on x86-64 throughout. Retest each proposed host natively from the eventual source release before changing coverage.

The host used Linux 7.3.8-arch1-1, Bash 5.3.20 as /bin/sh, Git 2.56.1, GNU tar 1.35, Python 3.14.10, GCC 16.2.1, GNU binutils 2.47 and glibc 2.44. The [ledger](../../docs/LEDGER.md) gives individual step ranges. The three pairs ran during suite activity, in tag then installer order. Times include process startup. Extraction excludes archive creation and transfer. Installation includes prerequisite checks and a version invocation. No cache flush, clean OS provisioning, network installation, memory measurement or performance comparison.

## Replay the archive tests

Run from the root of this revision with the prerequisites above. Use trusted, unprefixed Git tar archives. The [runner](smoke.py) resets HOME and TMPDIR, uses /usr/bin:/bin for native tools and adds only the selected source or installed directory. It relocates the installation and deletes the temporary source copy before running checks. Each invocation gets fresh files. To include ARM64, put aarch64-linux-gnu-gcc and qemu-aarch64-static or qemu-aarch64 on PATH and set ARM_SYSROOT to the target root containing lib/ld-linux-aarch64.so.1. Use the cross compiler's matching libc.

```sh
set -e
tmp=$(mktemp -d)
base=24f30e352ab249df53eeafa299f51aaca4d95492
test "$(git rev-parse 'v2.1.0^{}')" = "$base"
git archive --format=tar "$base" > "$tmp/tag.tar"
git archive --format=tar HEAD > "$tmp/candidate.tar"
python3 -IB bench/install23/smoke.py "$tmp/tag.tar"
python3 -IB bench/install23/smoke.py "$tmp/candidate.tar" --install
# Optional cross-build and emulation
if test -n "${ARM_SYSROOT:-}"; then
    python3 -IB bench/install23/smoke.py "$tmp/candidate.tar" --install --arm-sysroot "$ARM_SYSROOT"
fi
mkdir "$tmp/check"
tar -xf "$tmp/candidate.tar" -C "$tmp/check"
(
    cd "$tmp/check"
    python3 -B tests/test_stable.py -v
    python3 -B -m unittest discover -s tests -v
)
```

The counter must print exactly `2` and a newline for bytes 0, 127, 128 and 255. The [C caller](caller.c) uses the generated header and object, checks the function type and compares results against a scalar count at zero, 1–33 and 65,535–65,537 elements. Expect `counts OK`. The last native object request deliberately exposes only Python on PATH. It must fail with a GCC toolchain error and produce no object. The [installation tests](../../tests/test_install.py) also cover missing tools, partial source, an occupied directory, a missing prototype, relocation, both stream backends and a native application.

### Match the measured source files

The [review replay](review.log) used the tag and staged tree `61bbce98afa83c76c1cc589806431f3a66d0c0e5` before adding the remaining logs and documentation. To reconstruct that tree from this revision, run the following in the same shell and use the resulting candidate archive above.

```sh
(
    export GIT_INDEX_FILE="$tmp/index"
    git read-tree 8c88eaf8177210b74d1878e5458a4da9d25b2360
    git add tools/install.py tests/test_install.py bench/install23/caller.c \
        bench/install23/smoke.py bench/install23/first.log
    tree=$(git write-tree)
    test "$tree" = 61bbce98afa83c76c1cc589806431f3a66d0c0e5
    git archive --format=tar "$tree" > "$tmp/candidate.tar"
)
```

Earlier samples used the same compiler, installer and inputs. The first run preceded archive identification and cross options. In the first seven native runs the C caller redeclared the expected prototype. That could hide a missing declaration. After independent review we replaced it with a C11 type assertion, added a missing-prototype control and repeated both paths, including emulation for the installed copy. Use the review replay for header coverage.
