# Motion detection with three compact kernels

A bright 80×80 square moves 27 pixels to the right over a grayscale gradient. Compare two 640×360 frames. Mark changed pixels in white and dim the rest. The two exposed strips should contain **4,320 changed pixels**. Every pixel occupies one u32 lane.

```text
delta yx:=y>x?y-x:x-y
overlay ykx:=x>k?255:y>>1
changed xk=x>k
```

[Compact input](motion.rk) · [Ordinary 1.1 input](motion.rill) · [C caller and oracle](motion.c)

The first map computes absolute differences. The second takes the current image, threshold and difference image, in that exact order. The reduction counts values strictly greater than the threshold. In the compact interface `o` is implicit for maps and the count argument always comes last.

## Try it on Linux x86-64

Run from the repository root with Python and GCC. Open the generated PGM file to see the motion overlay.

```sh
d=$(mktemp -d)
./rill-k check bench/compact/motion.rk
./rill-k expand bench/compact/motion.rk
./rill-k header bench/compact/motion.rk -o "$d/motion.h"
./rill-k asm bench/compact/motion.rk --target x86-64 -o "$d/motion.s"
gcc -O2 -I"$d" bench/compact/motion.c "$d/motion.s" -o "$d/motion"
"$d/motion"
"$d/motion" --pgm > "$d/overlay.pgm"
```

Expected output is `4320 changed pixels, 793 oracle cases passed`. Repeat with `--target avx2 --backend direct` on an AVX2 host.

## Source and correctness

| Source | Bytes | o200k_base | cl100k_base |
|---|---:|---:|---:|
| Ordinary 1.1 | 138 | 52 | 52 |
| Compact | 63 | 32 | 31 |
| Reduction | 54.3% | 38.5% | 40.4% |

Both files include the final newline. The counts cover the three kernels only. The shared C caller, prompts, teaching, diagnostics and retries are excluded. This hand-written comparison measures source cost.

Both forms produced byte-identical headers and byte-identical assembly within each route. Each shared binary passed the full scene and 792 small edge cases on baseline x86-64, direct AVX2 and QEMU AArch64. The caller checks both maps and the count against scalar arithmetic, including exact threshold ties, the high bit, unsigned extremes, zero length, vector tails, offset starts and output guards. A second oracle renders every expected output byte in Python directly from the geometry.

## Performance

AMD Ryzen 9 7940HS, Linux x86-64, CPU 6, Python 3.14.10, GCC 16.2.1, cross GCC 16.2.0 and QEMU 11.1.4. Two shuffled series of 11 samples each. Cells show median ± median absolute deviation for series 1 / series 2.

| Route | Ordinary build (ms) | Compact build (ms) | Shared runtime (µs/frame) |
|---|---:|---:|---:|
| x86-64 GCC | 71.150 ± 1.595 / 69.966 ± 0.602 | 74.749 ± 3.051 / 71.131 ± 0.266 | 124.566 ± 0.986 / 123.274 ± 0.418 |
| Direct AVX2 | 39.457 ± 0.576 / 36.965 ± 0.206 | 40.634 ± 0.433 / 38.732 ± 0.303 | 63.435 ± 0.379 / 63.102 ± 0.111 |

The [initial CLI prototype](before.json) incurred 23.0% / 23.4% extra build time on x86-64 and 44.7% / 41.5% on direct AVX2 against its paired 1.1 measurements. The prototype loaded argparse and JSON for every run. After streamlining startup, the remaining overhead measured 5.1% / 1.7% and 3.0% / 4.8% respectively. One x86-64 sample series exceeded 5%. The second did not reproduce that magnitude. The prototype timing archive is historical. The current driver tests the current launcher.

Build time covers a fresh CLI process, parsing, assembly generation and stdout collection. It excludes linking. All measurements used warm filesystem caches. Runtime is shared by the two forms because the assembly is identical. The caller times all three kernels over the same pair of frames in memory, excluding initialization, I/O and oracle checks. Each sample averages 128 repetitions after eight warmups. No timing claims for emulated ARM, capture, input conversion or other workloads.

## Reproduce

Use the repository root on Linux x86-64 with AVX2, Python, GNU tools, [ARM cross tools and QEMU](../../docs/PLATFORMS.md), Node and js-tiktoken 1.0.21 available. The [driver](demo.py) accepts an optional permitted CPU number.

```sh
d=$(mktemp -d)
python3 -B bench/compact/demo.py 6 > "$d/observed.json"
```

Compare sources, verdicts and hashes with [the raw archive](result.json). Tool versions can change assembly hashes. The driver requires equality between both source forms on each run. Timings will vary.

## Replay earlier agent work

The [standalone frontend](../../agent/KERNEL.md) also compiles the 18 ternary packets from the [blind notation study](../syntax/RESULTS.md). The [replay script](archive.py) uses the submitted declarations for A. For the two edit studies it reattaches the declarations supplied in the starter, in the same order. No expression is rewritten by the replay script. It checks all 126 definitions against 18 previously recorded headers and 54 route-specific assembly hashes. This is compatibility evidence from existing answers. It does not measure new authors' success or total interaction cost.

```sh
python3 -B bench/compact/archive.py | cmp - bench/compact/archive.json
python3 -B tools/check_evidence.py
```

Exact hashes require matching compiler versions. The offline evidence checker verifies the archived headers, assembly digests, motion source identities, verdicts and sample statistics without running the cross toolchain.
