# Application transfer on RillASM 1.1.0

A deterministic source-size and code generation study on the 11 shipped apps at
`b59cddd`. Each cell sums files encoded separately. The experiment contains
no model generations, repair attempts, prompt tokens or runtime timings.

|Mechanical spelling|o200k_base|cl100k_base|
|---|---:|---:|
|Authored|14,153|14,147|
|Compact|13,330|13,317|
|Inline 1.1|12,611|12,587|
|Dense braces, words and full calls|11,858|11,819|
|Dense braces, symbols and full calls|11,811|11,750|
|Dense braces, words and call aliases|11,693|11,643|
|Dense braces, symbols and call aliases|11,646|11,574|
|Same with short names|11,340|11,271|
|Han with aliases|11,810|11,775|
|Han with aliases and short names|11,503|11,471|

Replacing word heads with punctuation saved only 47 / 69 tokens total
(0.40% / 0.58% of the full-call word form). Punctuation **cost** 6 / 8 tokens
on unlz4. The six call aliases saved 165 / 176 tokens, independent of the
choice of heads in this corpus. Most of the gain from inline to symbolic
dense occurred before either change, with the combined block, loop,
increment, entry point and layout rewrites. This experiment cannot isolate
braces alone. Prefer testing the dense structure with familiar words before
asking agents to memorize symbolic heads. Keep the 1.1 contract in force.

The word ablation is a fixture-only reversible substitution over
`agent/dense.py` segments, with ASCII conditions and iterators unchanged.
A naive substitution with trailing spaces failed for bare returns in
gray, skylark and unlz4. The measured adapter handles bare returns and
checks the reverse transform before expansion. The five overlapping
app spellings match all 55 source hashes and both counts in
`bench/transfer/forms.json`. Results apply only to these programs.

## Verification

* All ten forms of each app yielded the same public header and assembly
  hashes per target after expansion. Skylark uses real SDL on x86-64 and
  the replay display boundary on both targets for the cross-target check.
* The symbolic ASCII alias form then ran on native x86-64 and QEMU
  AArch64. All eleven CLI cases across ten apps passed the independent
  reference checks in `bench/replay/history.py`. Base64 covers both directions.
  Skylark passed native dummy SDL, snapshot and video checks, and on both
  targets matched 672 scripted gameplay frames plus the 160 idle, 160
  live-input and five early-quit frames in `bench/guide/testmode.json`.
  These are scripted inputs with a substituted display, without ARM SDL.
* In a separate two-module heatmap test, manually staged sibling sources
  each passed 34 oracle cases per target in all five forms with identical
  assembly and headers. Summed main and view costs were 102 / 102 authored,
  101 / 101 inline, 96 / 95 word heads, 95 / 94 ASCII and 95 / 94 Han.
  The module result measures hand conversions and explicit staging. A
  general project packer and independent authoring remain untested here.

## Replay

From the checkout root, run `python3 -B bench/syntax/apps/apps.py > /tmp/apps.json`
and compare with the saved JSON. Run on x86-64 Linux with the release
replay prerequisites including SDL, GNU tools, JPEG, Netpbm, LZ4, the
AArch64 cross compiler, static libraries and QEMU on PATH. The run used
Python 3.14.10, GCC 16.2.1 / cross 16.2.0, QEMU 11.1.4 and Node 26.15.0
with js-tiktoken 1.0.21 resolvable by Node. Toolchain changes can move
assembly hashes. Within-run equality is mandatory. The JSON stores one
shared digest per equal group, SHA-256 per input spelling and oracle I/O
hashes for the CLI tests.
