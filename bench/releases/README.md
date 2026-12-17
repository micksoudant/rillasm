# Reproduce a source distribution

See [ADR-0029](../../docs/adr/0029-release.md). Start with a reviewed revision and the full commit hash recorded in its report. Use the same revision of the release tool. Use Python 3.10+, Git, GNU tar, sha256sum and the [installation prerequisites](../../INSTALL.md). Set scratch to a fresh absolute directory outside the repository. This procedure never modifies a tag, pushes an artifact or fetches from a hosting service.

```sh
set -eu
mkdir -p "$scratch/relocated package"
git clone --quiet --no-local . "$scratch/source"
git -C "$scratch/source" checkout --quiet --detach "$revision"
python3 -B tools/release.py create "$revision" "$scratch/a" > "$scratch/first.json"
(
    cd "$scratch/source"
    umask 077
    TZ=UTC LC_ALL=C python3 -B tools/release.py create "$revision" "$scratch/b"
) > "$scratch/second.json"
cmp "$scratch/first.json" "$scratch/second.json"
cmp "$scratch/a/SHA256SUMS" "$scratch/b/SHA256SUMS"
cmp "$scratch/a/"*.tar "$scratch/b/"*.tar
python3 -B tools/release.py verify "$revision" "$scratch/b"
(cd "$scratch/a" && sha256sum -c SHA256SUMS)
tar xf "$scratch/a/"*.tar -C "$scratch/relocated package"
cd "$scratch/relocated package"
python3 -E -S -B rillasm-*/tools/install_check.py x86-64 portable aarch64 macos-arm64 > "$scratch/installation.json"
```

The first JSON object identifies the archive. The installation log holds the independent C caller and program results. Testing a different compiler version can change generated assembly. Reproducibility here concerns the source archive, including file modes, metadata and embedded commit ID. A new commit creates a new archive even if the package sources are unchanged. Always use a new directory. A trusted SHA-256 or reviewed commit is required to establish provenance. Never extract or execute an unknown package to check its authenticity.

The [launcher comparison](launcher.json) follows the [startup protocol](../startup/README.md) with 968b434 as the previous compiler and c52d113 as the older control. Keep the timing command separate from installation checks.

[0.5.0](0.5.0.json) uses revision `9fe46659fb93c75a6c09396373ac66927c5d8cea`. Its two build summaries are first and second. Installation holds the execution log, and manifest records the contents of the tar. The rejected list records failures on four disposable extractions. Add an extra file, modify a demo, remove execute permission from rill or omit runtime.h. Each must fail inspection.

[0.9.0](0.9.0.json) uses revision `821bf8d01cb9f3fe5ec1a6f711a3ed24494a40e1`. After running the procedure above, return to the repository root at the evidence revision. Use the same scratch and revision variables. This will compare both tar files against a reconstruction of the pinned tree, verify the extracted files against Git, check the installed matrix, test altered copies and regenerate the report. For 0.5.0 use bench/surface/conformance.json and the corresponding revision and output name.

```sh
python3 -B bench/releases/report.py "$revision" "$scratch" bench/candidate/conformance.json > "$scratch/receipt.json"
cmp "$scratch/receipt.json" bench/releases/0.9.0.json
```

[1.0.0](1.0.0.json) uses revision `097c1862f249a22bdb49019d3481ac073d72ed42`. Repeat the two-build procedure with that revision, use bench/stable/conformance.json as the matrix for report.py and compare with bench/releases/1.0.0.json. The [acceptance guide](../stable/README.md) covers the extra replay and performance runs.

[1.0.1](1.0.1.json) uses revision `edb56d8f18744fa256e0a0113fff9b46c7b309f3`. Run the two-build check in a subshell using that revision. From the repository root, repeat the platform checks and compare the receipt.

```sh
python3 -B tools/conformance.py x86-64 portable aarch64 macos-arm64 > "$scratch/matrix.json"
python3 -B bench/releases/report.py "$revision" "$scratch" "$scratch/matrix.json" > "$scratch/receipt.json"
cmp "$scratch/receipt.json" bench/releases/1.0.1.json
```

## 1.1.0

Use `302f3dc9f9ee5cb8161bd68920822dc109b7922a` for the two-build check and repeat the matrix and report commands above. Compare the receipt against [1.1.0.json](1.1.0.json). Confirm the SHA-256 against the [published release](https://github.com/micksoudant/rillasm/releases/tag/v1.1.0).

To reproduce the [installed results](1.1/replay.json), use the [standalone](../replay/README.md), [surface](../surface/README.md) and [transfer](../transfer/README.md) prerequisites. Include Git history, the documented Rust, Go and cross tools, SDL3 and js-tiktoken. From the repository at the evidence revision, export scratch from the two-build check and OLD_PKG pointing to the verified extracted 1.0.1 package. Run `sh bench/releases/1.1/replay.sh` using a fresh scratch/replay location. This compiles and executes trusted submissions. It substitutes threads for the disposable surface harness. The 78-file overlay compares each file before running the [suite](1.1/suite.txt). Compare outcomes rather than elapsed time. The historical comparison changes only expected version and installed revision. The transfer replay activates SHORT.md in a private copy. Repair uses the ordinary package and explicit reminder. Static methods require the separate research adapter.

Time fixed sources after the machine is idle. Both compilers must produce identical executables and correct output. Use an available CPU and keep the same one across both series. These times vary with machine load. The CLI script also measures a private copy with precompiled Python modules. Check the [ledger](../../docs/LEDGER.md#installed-110) for the medians.

```sh
export D="$scratch/replay" PKG="$OLD_PKG" SHORT="$scratch/relocated package/rillasm-1.1.0"
for round in 1 2; do
    taskset -c 6 python3 -B bench/transfer/startup.py > "$D/startup-$round.json"
    taskset -c 6 python3 -B bench/blueprints/controls.py > "$D/controls-$round.json"
done
```
