# ADR-0078 — Avoid discarded machine code during application checks

Date 2026-12-18

Status Accepted

## Context

In [alpha 3](0076-applications.md) the compiler checked an application by generating unoptimized assembly and discarding it. The game paid for this before its host compiled the same source. The port also slowed replays. Track costs for #48 and #51.

## Decision

In alpha 4 use GCC slim LTO output solely for native application checking and validated C output, still at O0 with warnings elevated. Discard intermediate output. Fall back on recognized unsupported option diagnostics. Keep Clang WebAssembly, executable, assembly and object generation unchanged. Leave host symbols opaque in the compiler. Permit standard library optimizations in the Linux game's final host build, which uses real libm. Preserve freestanding browser imports and memory helpers.

## Alternatives

GCC syntax-only checking missed an incomplete return in a non-void function. Relaxing external bindings globally could fold a host call that only shares the spelling of a library function. A new math keyword would add a second binding mechanism. No syntax change was necessary.

## Evidence

Run the [check and game experiments](../../bench/application/README.md) and the repository suite. The [ledger](../LEDGER.md) records measured ranges and limitations. Include a missing return even in an unused private function and simulate a compiler without the requested flags.

## Consequences

The fast check relies on GCC diagnostics during intermediate code generation. Check success does not guarantee that optimized compilation and linking succeed. Recheck the Linux host contract when adding imports. The game source and instruction guide stay unchanged.

### Verification and handoff

The full suite passed 89 tests. The two retained agent trials also ran successfully under qemu-aarch64-static with the cross sysroot. No physical ARM timing was measured. Independent review identified a fallback diagnostic for GCC without linker plugin support and a benchmark failure when Python strips assertions. Added fallback coverage, moved timing calls outside assertions and prevented running the parity harness with assertions disabled. Rechecked the timer with Python -OO and both working and missing compilers. The reported samples use normal Python.

The owner is collecting additional Archipolia requirements in a separate session. Keep those drafts and the three private art studies outside the public source tree. Prepare the released compiler and skill independently of the evolving game brief.
