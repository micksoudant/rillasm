# RillASM 2.0 byte filters

Run these examples from the checkout root. Each filter reads raw bytes from stdin and writes one byte per input byte to stdout.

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
