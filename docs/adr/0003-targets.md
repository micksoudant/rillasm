# ADR-0003 — Keep instruction selection separate from application semantics

Date 2026-12-17

Status Accepted

## Context

The long-term target is broad processor compatibility. The first host is Linux x86-64 on a Ryzen 9 7940HS.

## Decision

Keep general functions on GCC lowering, independent of the direct AVX2 u32 emitter. Provide portable byte-vector operations with a scalar reference and a VBMI implementation in [vectors.h](../../skills/rillasm/scripts/vectors.h). Use runtime CPU dispatch for supported x86 applications. Keep bounds checks, a C interface, constant vector construction and automatic owner cleanup. Use POSIX I/O for streaming and optional SDL3 for displays.

## Alternatives

Making VBMI mandatory would exclude most older CPUs. Emitting everything by hand would slow application development. Target-specific assembly stays available where measurements support it. A portable lowering is a starting point for ports.

## Evidence

The same Base64 program ran with native, dispatch and portable settings on this machine. A smoke test covered vector loads, stores and arithmetic. Generic emulation of wide operations was slower than a dedicated scalar loop, so the app chooses the scalar algorithm when wide operations are unavailable.

## Consequences

Only Linux x86-64 is tested. Portable means host GCC without x86-specific flags. GCC extensions, libc features and the optional display dependency constrain portability. A new architecture requires real toolchain, ABI, byte-order and execution tests.
