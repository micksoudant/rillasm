# RillASM 1.x compatibility and migration

RillASM 1.0.0 establishes the 1.x contract for ordinary UTF-8 .rill source. Source and project files from 0.9.0 require no changes. Pin an exact revision for reproducible builds. Inspect the distribution manifest and run `rill --version` before migrating. Use a fresh project copy and preserve the original source and reference outputs.

## Stable boundary

| Surface | A compatible 1.x release preserves |
|---|---|
| Source | Documented grammar, type rules and observable behavior for valid programs with defined results. The [contract](../skills/rillasm/references/contract.md) governs arithmetic, effects, lifetimes, modules, ownership and errors. The [core reference](../skills/rillasm/references/language.md) covers kernels and ordinary functions. |
| Library | [Positional signatures](../skills/rillasm/references/signatures.txt), documented preconditions, effects and results in the [application reference](../skills/rillasm/references/apps.md). Application I/O and window state belong to a single process and thread. |
| Projects | Sibling module resolution and explicit exports, project manifest version 1 and the [schema 1 CLI](schema/1/README.md). Preserve documented commands, flag behavior, status classes and required response fields. |
| Native interface | Generated public C declarations retain source argument order, widths, layout and calling convention on each executed [target](PLATFORMS.md). Regenerate headers for the target. C names of parameters have no ABI significance. |
| Failure | Invalid lifetimes, incompatible access and known alias violations are rejected at check time. Runtime bounds, arithmetic and I/O failures follow the documented failure rules. Keep diagnostic codes and position units for the same error class. An earlier error can change which issue appears first. |

The promise excludes undefined foreign calls, unspecified evaluation order, resource exhaustion, exact error wording and signals, optimizer decisions, generated C or assembly text, instruction selection, internal names, cache format and timing. Direct and dispatched implementations must preserve defined results when selected. Hardware queries such as wide() and fastmask() can vary with the chosen route. The availability of an optimized route depends on hardware and compiler support. Tune results and performance ratios are measurements for a particular workload and machine. A compact or expanded source rewrite may change formatting. Keep the annotated original.

The separate dense ASCII, Han, inferred and grouped source adapters remain experimental. They run only through explicit research tools in the development repository. The distributed compiler never auto-detects them. The macOS cross-link exercise provides no execution guarantee. Freestanding kernels, concurrency and arbitrary inline assembly have no stable interface here.

## Evolution and deprecation

Within 1.x, minor releases may add opt-in features and optional response fields where older schemas allow them. Schema 1 closes the top-level response object. Readers must check schema versions and tolerate extensions in open objects. Existing valid calls retain their meaning. New built-in names must preserve prior user declarations. Patch releases correct defects. A fix for a documented violation can change accidental behavior. Record it with a failing example, regression, migration note and ADR. Stop release on unresolved wrong code, accepted invalid lifetimes or unexplained supported-target failures.

Announce a planned withdrawal in the compatibility guide, release notes and ADR with a tested replacement at least one minor release before removal. Preserve the old interface through 1.x. Incompatible changes require a new major version. Incompatible machine responses and manifests also require new schema numbers. Avoid unsolicited text on machine-readable streams. Deprecating an optimization cannot change defined program results.

## Migrate from 0.2.1 at c52d113

1. Preserve an executable or independent expected output for each supported input class. Begin with the existing single-file source. Imports, records and manifests are optional. Rename identifiers named chunks or records. Use ASCII identifiers and valid UTF-8 with explicit string escapes. Avoid names starting with priv_ for functions.
2. Run `rill check file.rill --json`. Supply full flag names. Positions count Unicode code points from one with an exclusive end. The error object is on stderr. Ordinary source errors exit 1 and CLI misuse exits 2. Check schema and ok before consuming results. Inspect visibility and abi. Internal symbols have null ABI. Only declarations emitted by header are available to C.
3. Give both arms of a conditional one width and use explicit casts at mixed-width boundaries. Split dependent effects into separate statements. Mark a helper that calls void user procedures as void or move the call into main. Preserve live owners, use separate output storage and declare numeric widths before shortening source.
4. Regenerate headers and assembly together. Validate the existing C caller and compare original outputs, including empty input, overflow, tails and invalid data. Use the same target and input format. The 0.2.1 compiler supported Linux x86-64. Do the portable and emulated checks separately.

## Migrate from 0.5.0 at 232c2d0

Keep ordinary sources and project version 1. For a broken caller, use `rill symbols . --name add` and read parameter names from order and types from args. Legacy responses without order need declaration order from the original source or an order-preserving decoder. Never alphabetize arguments. Do not pass the C count parameter to a RillASM function. Use the complete skill folder and the launcher from the same package. A symlink to rill can now live outside the installation. Python environment overrides are ignored by this launcher. Rebuild cached objects with the new toolchain.

## Migrate from 1.0 or 1.0.1

Keep existing source, manifest, ABI, schema and skill settings. Use the complete matching distribution. The new `ref`, `edit` and `-q` interfaces are opt-in. Continue using `--json` for schema 1 machine replies. Short output is intended for agents and its exact wording may change. The min and max lookup topics show conditional expressions. They introduce no reserved names. Static record methods remain a separate experiment.

## Check the migrated interface

Run these commands from a disposable copy of the package on Linux x86-64 with GCC. The [library](../examples/abi/library.rill) and [separate C11 caller](../examples/abi/caller.c) cover a borrowed text result, a mutable byte view, explicit narrowing, signed conversion and a shared element count. A successful caller returns zero.

```sh
./rill symbols examples/projects/rollup --name add
./rill check examples/projects/rollup --json
./rill test examples/projects/rollup --json
./rill header examples/abi/library.rill -o library.h
./rill asm examples/abi/library.rill --target x86-64 -o library.s
gcc -std=c11 -I. examples/abi/caller.c library.s -o verify
./verify
```

For AArch64 substitute aarch64 as the target and use aarch64-linux-gnu-gcc -static followed by qemu-aarch64-static or qemu-aarch64. The verifier expects three project tests. External callers must respect the documented lifetimes and storage restrictions.
