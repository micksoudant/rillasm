# Cold process startup for a single byte stream

Can a fresh process check and build one filter within 9 ms? On this host the
[experimental C compiler](native.c) did so for both demonstrations. It covers
one standalone u8 map, where every intermediate expression can be represented
exactly by 256 bytes. Parsing computes the complete map for each operator,
truncating after each step and validating both arms of every conditional.
There is no cache of source, expressions or previous results.

[Bootstrap](bootstrap.py) uses GNU as and ld once to combine the shared
[stream driver](../../compiler/stream.s) and [lookup loop](lookup.s) into a
static PIE. It embeds that generic executable in the compiler. Each build
fills the lookup table with the newly compiled map and writes an executable.
This separates the cost of preparing a compiler from individual builds. It
also moves expression evaluation entirely out of the program. Scalar lookup
has data-dependent memory access. The optional AVX-512 BW + VBMI variant
uses two 128-entry register lookups and a mask for the high bit, with a
scalar tail. Choose the target at bootstrap. There is no runtime dispatch.

## Paired results

[Raw samples, source digests and tool versions](result.json). Linux x86-64,
Ryzen 9 7940HS, CPU 3. Wall milliseconds, median ± median absolute deviation.

| Work | a0cc8f6 | b9347e0 | Native scalar | Native VBMI |
|---|---:|---:|---:|---:|
| ROT13 check with ABI | 21.474 ± 1.084 | 21.291 ± 0.465 | 0.562 ± 0.058 | 0.540 ± 0.088 |
| ROT13 build | 87.804 ± 2.102 | 36.513 ± 1.261 | 0.389 ± 0.016 | 0.409 ± 0.030 |
| ROT13 run | 4.588 ± 0.254 | 3.883 ± 0.088 | 5.461 ± 0.122 | 3.743 ± 0.227 |
| Posterize check with ABI | 20.725 ± 0.929 | 21.360 ± 0.717 | 0.547 ± 0.051 | 0.564 ± 0.101 |
| Posterize build | 84.075 ± 1.614 | 36.314 ± 1.181 | 0.446 ± 0.042 | 0.405 ± 0.021 |
| Posterize run | 4.612 ± 0.300 | 3.809 ± 0.146 | 5.849 ± 0.246 | 3.835 ± 0.177 |

Both controls come from Git archives. All four commands use identical
explicit named source from a0cc8f6. Each round shuffles the order, warms
file caches in discarded round zero and starts a fresh process per sample.
15 samples per check and build, 21 per run. Checks include capturing stdout
through a pipe. Builds write a new file without fsync. Every ABI reply and
every executable's output on all byte values are checked outside timing.
Runs include startup and regular-file I/O for 8 MiB + 37 bytes with
pre-opened descriptors. Every output is checked against an independent
translation. Bootstrap took 117.7 and 120.5 ms respectively in one observation
each, excluded above. Native files were 4,960 bytes versus 4,888 at b9347e0
and 16,328 at a0cc8f6.

Scalar execution regressed on both streams. VBMI delivered similar run
times to b9347e0 and needs newer hardware. The large startup gains combine
a smaller CLI and parser, native compilation, and prelinking. This trial
does not isolate their individual contributions or predict general kernel
compilation latency.

## Replay

From the checkout root with full history, Linux x86-64, Python 3.10+, GCC,
GNU binutils, tar and executable temporary storage. Replace CPU 3 if needed.
Both scripts skip VBMI when the host lacks the flags.

```sh
taskset -c 3 python3 -B bench/native-start/verify.py
taskset -c 3 python3 -B bench/native-start/measure.py
```

[Verification](verify.py) passed per target on 72 generated and boundary
programs, 648 executions across nine lengths including both vector and
64 KiB boundaries, 28 rejected inputs, a named ABI, overwrite protection
and a write failure. The integer oracle uses Python operators and explicit
per-node masking. Random seed 924.

For manual use in a fresh directory, point the paths below at new files.

```sh
tmp=$(mktemp -d)
python3 -B bench/native-start/bootstrap.py "$tmp/native"
"$tmp/native" check demos/rot13.rk --json
"$tmp/native" build demos/rot13.rk -o "$tmp/app"
printf 'hello\n' | "$tmp/app"
```

The prototype is separate from `./rill`. It accepts a file up to 65,536
bytes with a single leading `:=` stream or named `main` stream. It supports
the u8 expression grammar including variable shifts and literal divisors.
It omits library declarations, stdin source, other commands, ABI comparison
and structured failures. Build requires a new output path and writes directly
to that file in a trusted directory. It lacks atomic replacement. Keeping a
second parser synchronized would require broader differential testing before
integration.
