# ADR-0023 — Select graphics dependencies from resolved calls

Date 2026-12-17

Status Accepted

## Context

The [independent storage review](0021-storage.md) reproduced a portability failure in [issue 28](https://github.com/micksoudant/rillasm/issues/28). A function named foo_rl_window that only returned the length of a buffer pulled in the SDL3 header. The old ARM build failed with E_GCC. A second reproducer named foo_SDL_bar failed with E_TARGET because the linker inferred a dependency from a substring in assembly. Literal data can contain the same bytes.

## Decision

Mark resolved calls to window, present, keys, ticks and waitns while checking each function. Use the same fact for including the display runtime and linking SDL3. Report E_TARGET for an unsupported ARM cross executable before invoking the compiler. Keep raw C and assembly generation separate. Match whole generated identifiers for optional arithmetic, vector, runtime, string, raster and UTF-8 helpers. RillASM uses fixed prefixes for generated symbols and escapes text bytes in the C lowering.

## Alternatives

Renaming affected functions would leave other identifiers exposed. Matching the SDL prefix only at a word boundary in assembly would still mistake string contents for dependencies. A separate linker probe adds a tool invocation without improving the language checker's knowledge of which graphics operations it resolved.

## Evidence

All 107 tests passed, including [identifier collisions, string data and positive calls to every graphics primitive](../../tests/test_dependencies.py). The combined reproducer ran on native x86-64 and emulated AArch64. The SDL dummy driver test passed. Running `python3 -B bench/sky/check.py` reproduced the [complete game report](../../bench/sky/check.json), including 1,200 rendered frames on x86-64 and 672 headless gameplay frames per tested CPU. All 66 current and 59 archived assembly controls matched. The conformance report was unchanged, including 18 cases and C callers on the three executed configurations. macOS ARM64 still has link evidence only.

The [ten-task replay](../../bench/ten/README.md) using the updated compiler matched all stored results for 171 native and 90 emulated submissions. Regenerating the protocol manifest changed only source fingerprints. The original packets, tools, oracles and assembly controls matched. Skill validation and the evidence audit passed. Refresh the installed skill after checking for drift against 9aba5b1.

## Consequences

All checked functions contribute dependencies, including unused declarations. Cross SDL support remains outside the verified matrix. Keep graphics tests for both the SDL executable and headless simulation. The [next blind trial](https://github.com/micksoudant/rillasm/issues/29) will ask fresh agents to recreate Skylark from the skill and specification alone. Freeze the package, tasks, scoring, repair budget and held-out oracle before giving agents access. This work remains under the base syntax and stability milestone.
