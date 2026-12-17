# Named kernel arguments and six lane widths

[Compact signatures](lanes.rk) and [ordinary 1.1 declarations](lanes.rill) express the same 13 kernels. The [driver](check.py) requires identical expression trees, C headers, backend selection and assembly bytes within each route. It builds one shared binary per route with the [independent C caller](caller.c).

Each kernel ran with **8 scalar settings × 21 lengths** from zero to 129, including vector tails. Each route passed **2,184 calls**, or **8,736 total**. The [receipt](result.json) records SHA-256 digests of the input files, generated caller, oracle stream, header and assembly. Two complete runs matched.

| Route | Tested lowering |
|---|---|
| x86-64 | GCC |
| portable on x86-64 | GCC |
| AVX2 auto | Direct unroll 4 for gain32, rank32 and paint, GCC for the other ten |
| Linux AArch64 under QEMU | Cross GCC |

Python computes the oracle stream from arithmetic independent of the two source forms. Output buffers have adjacent guard elements. All pointers start one element past the array base. The caller checks every map and reduction byte for byte.

- **u8, u16, u32, u64.** A multiply-add map places the output second, followed by two scalars and an unused array. A conditional reduction exercises threshold ties, high-bit comparisons, shifts modulo width and wrapping sums. An additional u32 map broadcasts a scalar with no input buffer.
- **f32, f64.** An affine map places the output third. A dot product includes cancellation that depends on summation order. The oracle rounds each product and addition separately to the declared width. The finite inputs include signed zeros and a case that distinguishes separate rounding from fused multiply-add. The check does not cover every floating-point special value or rounding mode.

## Reproduce

From the repository root on Linux x86-64 with AVX2, Python, GCC, AArch64 GCC with static libraries, QEMU and an executable temporary directory, run the following. The recorded toolchain used Python 3.14.10, GCC 16.2.1, cross GCC 16.2.0 and QEMU 11.1.4.

```sh
p=bench/basics/typed
d=$(mktemp -d)
./rill-k check "$p/lanes.rk"
python3 -B "$p/check.py" > "$d/result.json"
cmp "$d/result.json" "$p/result.json"
```

Compiler versions can change assembly digests. Equality between the two representations is required within a run. This is a correctness test with hand-authored fixtures. It provides no speed or agent-efficiency measurement.
