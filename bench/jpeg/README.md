# Checked wire reads and grayscale JPEG

Use `./rill run apps/gray.rill < input.jpg > image.pgm` for a single-component 8-bit baseline Huffman scan with known dimensions, no active restarts and at most 100 million pixels. A zero restart interval is accepted. An optional four-byte DNL segment can confirm the existing height. Zero or redefined frame heights, progressive and color images remain outside this demo. These limits are narrower than [JPEG T.81, sections B.2.4.4 and B.2.5](https://www.w3.org/Graphics/JPEG/itu-t81.pdf). The [tests](../../tests/test_endian.py) also reject a table containing 257 symbols. This is a scoped decoder, with no claim of validating arbitrary JPEG data.

## Reproduction

Run at the repository root with Git history through ed79f14, Linux x86-64, Python 3.10+, GCC, GNU binutils, libjpeg-turbo with cjpeg and djpeg, Node with js-tiktoken 1.0.21, and [the Linux ARM tools](../../docs/PLATFORMS.md). The profile uses Linux x86-64 register and signal interfaces. Use the same compiler versions and libjpeg-turbo 3.2.1 to check frozen hashes. Run timing separately on an idle host.

```sh
python3 -B bench/jpeg/profile.py
python3 -B bench/jpeg/check.py
python3 -B bench/jpeg/sanitize.py
python3 -B bench/jpeg/tokens.py
python3 -B bench/jpeg/run.py
python3 -B tools/check_evidence.py
```

[Profiling](profile.json) used a non-PIE build of the old C lowering with debug lines, SIGPROF requested at 1 ms and 40 decodes per image. Addresses that addr2line could not resolve remain in the denominator. Instruction scheduling, inlining, timer granularity and startup affect attribution. The initial sampling pass suggested testing the AC lookup and output loops. The saved repeat uses lock-free atomic sampling after review. No sampling code appears in timed binaries.

[Checks](check.json) compare 1,400 generated images and all ten timing fixtures byte-for-byte against strict integer djpeg on x86-64 and emulated AArch64. They also cut one JPEG at each byte and truncate its entropy stream before EOI. [Sanitizers](sanitize.py) exercise the valid corpus on native x86-64 through GCC with address, leak and undefined behavior checks. Under a tracer LeakSanitizer can fail before testing. Use ASAN_OPTIONS=detect_leaks=0 only for a separately labeled partial run. Separate [wire tests](../../tests/test_endian.py) check every width on overlapping windows, upper bounds, name shadowing, and the byte-wise fallback. Undefining the byte-order macro forces that fallback on little-endian hardware. It does not emulate a big-endian CPU.

## Interpretation

The [four stages](run.py) are the [pinned original](baseline.rill) with its compiler, a change to the two endian expressions only, the revised decoder with only full-width lookup, and [the shipped decoder](../../apps/gray.rill) with both lookup widths. All revisions export the same header as the old application for the integrated comparison. The [counts](tokens.json) include full authored files and three mechanical spellings. Check equal assembly across spellings within each stage. The isolated peek comparison retains the blank separator before the next function. Its assembly also matches between stages. Whole-program code may change.

For the compact table, a nonzero entry is reused only when the entire coefficient or end-of-block marker is known from the first 13 bits. Otherwise use the original 16-bit table. A 64-bit load at a byte boundary supplies 16 or more lookahead bits through offset 48. Crossing that limit or taking the slow path triggers a refill. The eight zero padding bytes support lookahead only. Logical consumption must stay within the actual scan. Input unstuffing uses checked runs between marker bytes.

[Measurements](timing.json) include 15 shuffled samples after one warm-up per command, median, MAD, nearest-rank p90, megapixels/s, seven uncached CLI builds after one warm-up, linked .text bytes, and three separate peak RSS samples. RSS uses a small Linux launcher, regular file input and piped output. Timings use regular files for both. Each sample checks output and exit status. The [ledger](../../docs/LEDGER.md) reports losses too. The six old fixtures match the original hashes. Ramp, mixed, noise and tiny were added after choosing the implementation. ARM execution verifies correctness only.
