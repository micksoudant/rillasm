# ADR-0072 — Let host compilers specialize small fixed counts

Date 2026-12-17

Status Accepted

## Context

The [independent build](0071-independent-game.md) uses sums with count one for fare, damage and healing. A separate library processes the full dynamic count even when the caller can prove there is a single lane. The builder also had to guess the bitwise operators and their precedence. This informs #47, #48 and #49.

## Decision

Add opt-in `rill header --inline` for C11 hosts. Reuse typed C generation with internal linkage and an include guard via `#pragma once`. Prefix generated locals and parameters with `rillpriv_` and keep unused arguments valid under strict warnings. Require host builds to disable fast math and floating-point contraction. Preserve ordinary header and object output. Expand [LINK](../../skills/rillasm/LINK.md) with precedence, a mask example and how to opt in. Keep the builder on the unmodified alpha 2 kit.

## Alternatives

A new scalar grammar would duplicate the existing count-one operation. Branches in every kernel would grow code and preserve call overhead. Link-time optimization requires coordinated toolchains. Separate objects remain useful for ABI exports, direct assembly and reuse across translation units.

## Evidence

An initial replay of two winning routes and one defeat on an AMD Ryzen 9 7940HS with GCC 16.2.1 took a median 156.86 ns per simulation with objects and 115.18 ns with the first inlining candidate. Twelve samples of 900,000 seeded runs per mode spanned 149.90–164.51 and 109.38–121.52 ns respectively. These preliminary measurements precede review fixes. Repeat on the integrated game before making release claims.

Independent review found a host macro hazard. With `#define v_bias i` the first candidate added the loop index and returned 3 instead of 12. The revised [test](../../tests/test_obj.py) checks this case, multiple translation units, duplicate includes, unused inputs, wrap and widening, rounding-sensitive arithmetic, ABI errors and a wasm32 host. All 71 tests passed. The headless benchmark and the 60-declaration guide replay also verified unchanged default output. The host supplement grew from 134/131 to 178/176 tokens on o200k_base/cl100k_base using js-tiktoken 1.0.21. The core skill stays at 103/102.

## Consequences

The host may duplicate functions and still choose to emit calls. Reserve the private prefix against host macros. The new flag requires the current checkout beyond alpha 2. Performance of the graphics, browser build and independent agent with the revised guide remains unmeasured here.
