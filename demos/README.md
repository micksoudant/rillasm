# RillASM 2.0 demos

[The Last Berth](last-berth/README.md) is a graphical pirate voyage with Linux and browser editions. Its [three rules](last-berth/rules.rk) cover route discounts, damage and healing. A fourth [pigment rule](last-berth/pigment.rk) mixes the watercolor wash. The earlier [headless prototype](berth/) remains an independent benchmark.

## Stream programs

Run these examples from the checkout root. Each program reads raw bytes from stdin. Filters write one output byte for every input byte. A sum prints a single decimal result.

## Sum squared bytes

```sh
printf '\003\004' | ./rill run demos/energy.rk
```

[Energy](energy.rk) prints `25`. For 255 it contributes 65,025. The total wraps at 64 bits, even when the file is larger than one input buffer. Compare [SSE2, Rust and Go](../bench/energy/README.md) and [opt-in AVX2](../bench/energy/avx/README.md).

## Count bytes with the high bit set

```sh
printf '\000\177\200\377' | ./rill run demos/count.rk
```

[Count](count.rk) prints `2`. The source `u64=x>127` counts 128 and 255 in the sample. The 64-bit total spans every input block. [Benchmarks against Rust and Go](../bench/widen/README.md) include all three implementations and raw timings.

## Rotate ASCII letters

```sh
printf 'Hello, RillASM!\n' | ./rill run demos/rot13.rk
```

[ROT13](rot13.rk) prints `Uryyb, EvyyNFZ!`. Apply it twice to recover the input. Subtracting 65 with u8 wrap and clearing the ASCII case bit maps both alphabets to 0 through 25. The two comparisons select the forward and backward halves of the rotation. All other bytes pass through unchanged.

## Reduce a grayscale image to four tones

```sh
./rill build demos/posterize.rk -o posterize
printf '\000\077\100\177\200\277\300\377' | ./posterize | od -An -tu1
```

[Posterize](posterize.rk) maps the eight sample pixels to `0 0 85 85 170 170 255 255`. Each pixel's top two bits select a brightness level. For a real image, pipe only the raw 8-bit grayscale pixel data through the filter. Keep headers and metadata separate.

The [end-to-end tests](../tests/test_demos.py) cover all 256 byte values, empty input, boundary lengths and a seeded stream larger than 1 MiB.
