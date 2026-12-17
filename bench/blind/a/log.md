## 1. first.rill

Saved initial streaming prefix search with four-byte failure links and a separate empty literal path.

    python3 rillasm/scripts/rill.py build first.rill -o attempt1

Build succeeded without diagnostics. All 17 samples in samples.py passed. Nine 32 MiB workload checks passed in speed.py. Observed MB/s for ERROR, status, user1, 0, failed, empty, aaaaaaaab, aaa, z respectively were 277, 458, 270, 493, 292, 1868, 239, 1836, 282.

## 2. repair1.rill

Added a Shift-And bitset for patterns up to 64 bytes. Kept prefix links for longer strings.

    python3 rillasm/scripts/rill.py build repair1.rill -o attempt2

Build succeeded without diagnostics. All 17 samples and nine throughput checks passed. MB/s in the same order were 1219, 1712, 1214, 1847, 1400, 1360, 1208, 1930, 1222.

## 3. repair2.rill

Tried a shorter variant based on the original prefix search with explicit skip loops to locate the first byte on unmatched lines and LF on matched lines.

    python3 rillasm/scripts/rill.py build repair2.rill -o attempt3

Build succeeded without diagnostics. All 17 samples and nine throughput checks passed. MB/s were 1656, 1308, 1074, 1965, 1452, 1798, 249, 2351, 1906.

## 4. repair3.rill

Tried 64-lane matching for both skip loops on the default target.

    python3 rillasm/scripts/rill.py build repair3.rill -o attempt4

Build succeeded without diagnostics. All 17 samples and nine throughput checks passed. MB/s were 810, 512, 471, 911, 884, 1835, 243, 1495, 1657. Decided against vector matching on the default target.

## 5. repair4.rill

Combined scalar skip loops with Shift-And for up to 64 bytes and prefix search for longer patterns. Both use a match threshold.

    python3 rillasm/scripts/rill.py build repair4.rill -o attempt5

Build succeeded without diagnostics. All 17 samples and nine throughput checks passed. MB/s were 1529, 1801, 1533, 1812, 1606, 1163, 1196, 2083, 1605.

## 6. repair5.rill

Tried a shared byte search using one extra byte for a sentinel at the end of the read. Moved the zero-state test into the Shift-And loop guard.

    python3 rillasm/scripts/rill.py build repair5.rill -o attempt6

Build succeeded without diagnostics. All 17 samples and nine throughput checks passed. MB/s were 2425, 2310, 2110, 2528, 2497, 1654, 1245, 2732, 2801. The repeated attempt5 workload checks also passed (1725, 1900, 1603, 1906, 1749, 1168, 1235, 2095, 1688 MB/s).

## 7. repair6.rill

Used the sentinel search for LF when the literal is empty, avoided computing the bit threshold for that case, and documented the state and sentinel.

    python3 rillasm/scripts/rill.py build repair6.rill -o attempt7

Build succeeded without diagnostics. All 17 samples and nine throughput checks passed. MB/s were 1454, 1302, 1346, 2084, 2031, 2522, 1175, 2297, 2768. Attempt6 also passed (1098, 1924, 2212, 1985, 2210, 1731, 1203, 2789, 2692 MB/s).

## Final verification and selection

Ran python3 more_samples.py attempt6 attempt7. All 185 additional samples passed on each executable. The set covers read boundaries, 63/64/65-byte literals, repeated prefixes, dense hits, invalid UTF-8 bytes, empty literals and literals through 120000 bytes. Both stdout and exit status were checked.

Ran python3 speed.py attempt6 attempt7 again. All nine cases passed on both. MB/s for attempt6 were 2745, 2479, 2366, 2875, 2665, 1804, 1313, 3047, 3159. For attempt7 they were 2666, 2457, 2179, 2797, 2688, 2920, 1308, 3121, 3301. These measurements include startup and vary with host load. Chose attempt7 for its empty-literal speed and clearer threshold logic. Copied repair6.rill to solution.rill and verified identical contents with cmp. Seven compiler invocations total, all default target, no diagnostics. Files locked.
