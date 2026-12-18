# The RillASM 2.x contract

Starting with 2.0.0, you can pin a program to the documented language on Linux x86-64. A later 2.x compiler must continue accepting valid programs within that contract and preserve their defined results on the same target. This includes source used by agents.

| Stable surface | What stays the same |
|---|---|
| [Kernel syntax and meaning](LANGUAGE.md) | Named and grouped signatures, parameter roles, widths, precedence, lane arithmetic, widening before evaluation, maps, sums, byte input and output |
| [Application syntax and meaning](APPLICATIONS.md) | Declarations, control flow, records, state, conversions, range bounds, specified direct and callback order, kernel calls |
| Native interfaces | Documented C symbol names, argument order, types, record layout under the platform ABI, return values and kernel count convention |
| Basic commands | The documented invocation forms for checking, generating headers, emitting objects and assembly, building and running programs |

**Patch releases** can correct deviations from the specification and improve diagnostics, compile time and generated code. A fix that changes a previously incorrect result needs a regression test and release note. **Minor releases** can add features that keep existing valid programs working. A syntax removal, new reserved word that invalidates a working program, revised precedence, arithmetic semantics or incompatible ABI requires a new major version and migration guidance.

The basic commands are `check`, `header`, `obj`, `asm`, `build`, `run` and `app` for standard check and emission modes. Preserve `check --against` signature checks, zero exit on successful compilation and nonzero on failure. Preserve the boolean `ok` in structured `check --json` results. A program launched by `run` can itself fail. Additional JSON fields, tooling commands such as `sig`, `edit`, `batch` and context queries, and forced backend eligibility can evolve independently.

## Conditions and limits

- Use trusted inputs and toolchains. Start with a Linux x86-64 system, Python 3.10+, a POSIX shell, GNU binutils, GCC and libc development headers. Native binaries do not require Python. Select AVX2 only on capable machines.
- Kernel callers supply valid, aligned arrays of the declared length with disjoint output storage. Use the default floating-point environment, round to nearest with ties to even and gradual underflow. Disable fast math and floating-point contraction. Do not rely on NaN payloads, exception flags or a changed rounding mode.
- Applications use the documented C11 memory and integer rules. Uninitialized data, invalid casts or lifetimes, aliasing violations, arithmetic outside the documented domain and unspecified evaluation order have no portable result. This language does not provide memory safety.
- The promise covers the documented forms. Accidental acceptance of host-language extensions adds no syntax. Existing compiler limits, such as expression depth, still apply. The exact diagnostic wording, private intermediate formats, receipt contents, generated text, object bytes, selected instructions and performance can change. Direct backend coverage depends on the expression. Use automatic selection for general work.
- WebAssembly, AArch64 and other hosts remain available for testing. They are outside the 2.x platform guarantee. The archived 1.x language and pre-release experiments have no compatibility guarantee.

## How to verify

Run `python3 -B tests/test_stable.py -v` in the extracted release. It uses public commands, reference arithmetic and a C caller. It checks ordered calls, widening, wrapping, signature changes, bad operands and streams up to 65,537 bytes. The [full suite](../tests/) adds backend and diagnostic tests.

For every 2.x release, replay these original fixtures unchanged and add new cases. Test fixes with the affected program, a boundary and a control. Record any intentional change in an [architecture decision](adr/README.md) with its evidence. Keep performance claims tied to the measured task, compiler revision, target and inputs. Report unexpected differences with the [smallest reproducer](../CONTRIBUTING.md).
