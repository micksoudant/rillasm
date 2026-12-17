# Original RillASM benchmark plan

Historical scope from the planning phase. All nine benchmark modes have since been implemented. See the [current progress ledger](LEDGER.md) for measured outcomes and remaining work.

Each milestone starts with an executable reference and a correctness contract. These nine projects are candidates for later work. The initial local probes used the original tools only.

| Order | Application | What it adds |
|---:|---|---|
| 1 | wc | Word boundaries across chunks |
| 2 | pamflip | Cache locality and two-dimensional views |
| 3 | pbmlife | Bit-parallel simulation |
| 4 | cut | Configurable streaming output |
| 5 | grep | Runtime search patterns |
| 6 | LZ4 | Stateful decoding and overlapping matches |
| 7 | factor | Wide arithmetic and variable run times |
| 8 | djpeg | Bit readers and exact fixed-point transforms |
| 9 | One Billion Row Challenge | Records, hash tables, parallel reductions |

## Text processing and search

**Start with GNU wc -lwc.** On this host, counting words alongside lines and bytes took almost eight times as long as counting lines alone on a simple 32 MB fixture. That gap suggests a useful experiment in vector classification and state across blocks. It does not predict a speedup.

| Priority | First compatibility target | What the compiler should make easy | Cases that catch wrong answers |
|---|---|---|---|
| 1 | [GNU wc](https://www.gnu.org/s/coreutils/manual/coreutils.pdf#page=53) 9.12, `LC_ALL=C wc -lwc` on stdin and one file | Compare groups of bytes against whitespace, count word starts with bit masks, and carry the previous byte’s class across reads. Keep 64-bit totals. | Empty input, CRLF, vertical tabs, form feeds, NUL, a word spanning a read, and a final line without LF. Verify the [newline rule](https://www.gnu.org/software/coreutils/manual/coreutils.pdf#page=54). Test UTF-8 separately in a later milestone. |
| 2 | [GNU cut](https://www.gnu.org/software/coreutils/manual/coreutils.pdf#page=86) 9.12, one-byte delimiters, `-f` ranges and `-s` | Find delimiters and record ends together, iterate set bits, then copy selected spans to a buffered writer. Parse field lists once. | Repeated and overlapping ranges must preserve source order. On input `a,,c\nlone\nx,y,`, `cut -d, -f3,1,1` emitted `a,c\nlone\nx,\n`. Adding `-s` removed the middle row. Quoted CSV would be a different task. |
| 3 | [GNU grep](https://www.gnu.org/s/grep/manual/grep.pdf#page=29) 3.12-modified, `grep -aFc PATTERN` with a single literal. Cross-check positive counts against ripgrep 16 with `rg --no-config -j1 -aFc PATTERN`. | Use a runtime needle, precompute candidate filters, and verify across read boundaries. Compare short and long needles to detect cases where skipping beats scanning. | Two hits on a line count once. Include no hits, dense hits, overlapping occurrences, NUL and a last line without LF. Assert [exit codes](https://www.gnu.org/s/grep/manual/grep.pdf#page=15) as well as output. GNU grep prints zero and exits 1 on no hits. |

### Local baseline probe

One 128-byte row consisted of `OKAY,`, 58 lowercase a bytes, a comma, 63 lowercase b bytes and LF. Replace OKAY with ERR! on every 100th row. Repeat to 250,000 rows. Use a warm regular file on CPU 0 with `LC_ALL=C`, a fresh truncated regular output file each trial, one warm-up, then seven interleaved process timings. The values below are wall-clock medians on the Ryzen 9 7940HS. They cover different operations and serve as individual baselines.

| Command with input path appended | Median | Output check |
|---|---:|---|
| `wc -l` | 3.10 ms | 250,000 lines. The local debug mode reported AVX-512. |
| `wc -lwc` | 24.12 ms | 250,000 lines, 250,000 words, 32,000,000 bytes |
| `cut -d, -f1,3` | 24.00 ms | 17,250,000 bytes |
| `grep -aFc ERR` | 3.04 ms | 2,500 selected lines |
| `rg -aF -c -j1 --no-config ERR` | 3.45 ms | 2,500 selected lines |

Before claiming an improvement, compare full output bytes and status on held-out, irregular records and randomized chunk lengths. Add sparse and dense whitespace, very long lines and 63/64/65-byte boundaries. Time pipe and file paths separately. Keep the same output destination for both programs and record dispersion across repeated runs.

## Binary formats, images and compression

These are future benchmarks. The original programs passed the small probes below on this host. No RillASM speedups have been measured for them yet.

### 1. Transpose an RGB image with Netpbm pamflip

**Start here.** A transpose moves every pixel to a new address without changing its value. It exposes poor cache locality even when arithmetic is cheap. Start with one 8-bit RGB [P6 image](https://netpbm.sourceforge.net/doc/ppm.html) and [`pamflip -transpose`](https://netpbm.sourceforge.net/doc/pamflip.html). Add checked two-dimensional views, explicit row strides and tiled loops. Compare 8×8, 16×16, 32×32 and 64×64 tiles. Measure pixels/s and peak memory.

I fed Netpbm 10.86.51 a 3×2 image with raster bytes 0 through 17. The output was 2×3 with pixel order 0, 3, 1, 4, 2, 5. Transposing again restored every byte. Repeat at 1×4097, 4095×4097 and 4096×4096. Compare headers and pixels with Netpbm and an independent coordinate mapping. Include truncated rasters. Compare both programs under the same memory budget.

### 2. Decompress independent LZ4 frames

Target `lz4 -q -dc` on [independent frames](https://github.com/lz4/lz4/blob/dev/doc/lz4_Frame_format.md) with stored and compressed blocks, checksums and concatenation. Defer dictionaries and dependent blocks. Add checked little-endian reads, bounded cursors and a repeating copy operation. An [overlapping match](https://github.com/lz4/lz4/blob/dev/doc/lz4_Block_format.md) may consume bytes just produced, so an ordinary overlapping memory move can give the wrong result.

I compressed `b'abcd' * 32768 + b'z'` with `lz4 -q -c -B4 -BI -BX` using LZ4 1.11.1. Decoding two joined frames recovered 262,146 bytes. Removing the last byte from one frame gave exit 26. Test the same prebuilt frames on each decoder, including seeded random bytes, long runs and repeated records. Keep checksum settings identical and report decoded GiB/s per dataset.

### 3. Decode grayscale JPEG with libjpeg-turbo djpeg

Use [`djpeg -strict -grayscale -dct int -pnm`](https://github.com/libjpeg-turbo/libjpeg-turbo/blob/main/doc/djpeg.1) on 8-bit baseline grayscale JPEG. This tests bit readers, variable-length Huffman decoding, signed widening, rounded shifts and 8×8 inverse transforms. Keep integer precision fixed and demand identical decoded pixels.

I encoded a 17×9 P5 raster containing bytes 0 through 152 with `cjpeg -quality 90 -grayscale`. Version 3.2.1 decoded the 372-byte JPEG to a 165-byte PGM. Removing the last two JPEG bytes gave exit 1 and partial output. Compare the decoder to djpeg on identical files, including flat, textured and odd-size images at quality 50, 90 and 98. Exclude encoding time and report megapixels/s.

For each goal, verify complete outputs before timing, pin both CLIs to the same core, alternate order, and include startup and I/O. Track first-pass correctness, source tokens and repair tokens alongside runtime. Small probes establish behavior only.

## Simulation, integer arithmetic and analytics

**Start with Netpbm pbmlife.** Its complete output fits a simple oracle, and a one-generation simulation tests work that a streaming codec cannot exercise. The following probes were run on the local originals. No RillASM speedup is assumed.

### 1. Advance a cellular automaton with pbmlife

Rebuild [pbmlife](https://netpbm.sourceforge.net/doc/pbmlife.html) for a single [PBM image](https://netpbm.sourceforge.net/doc/pbm.html), including plain P1 input and packed P4 input and output. White cells are alive, so the input bit value for life is zero. Netpbm 10.86.51 turned a horizontal three-cell blinker on a 5×5 board into a vertical one. A 2×2 white block stayed alive.

Add checked row slices, cross-word shifts and bitwise counting of eight neighbors. Compare a three-row scalar implementation with a packed one processing 64 cells at a time. Test border patterns, widths 63, 64 and 65, and random squares of 2,048 and 8,192 pixels per side. Compare every visible pixel and mask padding bits. A 2,048² P4 fixture with raster generated by Python 3.14 `random.Random(42).randbytes(524288)` produced 524,301 output bytes here. Report cells/s and peak memory for exactly one generation including input and output.

### 2. Factor unsigned 64-bit integers with GNU factor

Start with decimal arguments, whitespace-separated stdin and `-h`. GNU 9.12 printed `25: 5^2` and `1000036000099: 1000003 1000033`. Input `0 1 oops 25` produced all three valid lines and exit 1. Larger integers remain outside the first milestone. The [GNU implementation](https://github.com/coreutils/coreutils/blob/master/src/factor.c) already has specialized arithmetic.

Add exact widening multiplication, high-word extraction, checked decimal parsing and portable carry handling. Compare `seq 100000 109999 | factor -h` using a prebuilt input file, then separately measure large primes, repeated powers and products of two similarly sized primes. Verify the sorted factors against GNU and multiply them back for each input above one. Report per-class throughput and tail latency so easy cases cannot conceal pathological inputs.

### 3. Aggregate weather observations with the One Billion Row Challenge

Use the [official generator and tests](https://github.com/gunnarmorling/1brc#running-the-challenge) with the [Java baseline](https://github.com/gunnarmorling/1brc/blob/main/src/main/java/dev/morling/onebrc/CalculateAverage_baseline.java) and an optimized Java entry on the same host. This would be an independent comparison outside the Java-only competition. JDK 21 is installed at `/usr/lib/jvm/java-21-openjdk`, while the default is 17. The challenge itself was not run. A local SQLite probe confirmed exact test targets of 1.05 and −1.05 before rounding for two pairs of temperatures.

Build records, hash tables, UTF-8 keys, signed integer tenths and deterministic parallel reductions. Start at one million rows. Scale to a billion only after matching station ordering, positive and negative rounding ties, long names and skewed key distributions. Use the same input hash and core count for each implementation, separately at one and eight cores. Report rows/s and peak memory, including parsing, sorting and formatting. Separate cold launches from warm runs.

## Later systems test — Linux bitmap operations

The [base-language gate](adr/0015-syntax-gate.md) takes priority. A possible future test is one freestanding integer bitmap scan with empty, all-zero, full, partial-word and adversarially positioned matches. Match Linux word size, result convention, alignment, permitted register use and the existing call boundary. Start outside the kernel and compare with its implementation using matched flags. Check for unwanted compiler helpers and runtime dependencies. Then consider a separate test kernel and [KUnit](https://docs.kernel.org/dev-tools/kunit/index.html) in a disposable virtual machine. Use bare hardware for performance. Report both routine and application speed, throughput, latency tails and code size.

Linux [uses GNU C and supports Rust](https://docs.kernel.org/process/programming-language.html). The [register restrictions](https://docs.kernel.org/core-api/floating-point.html) matter for auto-vectorization. A larger port would require a freestanding profile, architecture constraints, verified layouts and calling conventions, explicit address spaces, atomics, memory ordering, device access and concurrency testing. RillASM has no such support claim. No kernel changes or full rewrite are planned for 1.0.

The [userspace probe](../bench/bitmap/README.md) now establishes identical scalar machine code to a separate dynamic-length C implementation on the tested compilers. A comparison with Linux itself remains open. Prioritize a profiled workload where the current code leaves measurable room for a different algorithm.
