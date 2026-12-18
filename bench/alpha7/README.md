# Alpha 7 evidence

The [results ledger](../../docs/LEDGER.md) reports measurements from one shared Ryzen 9 7940HS Linux x86-64 host with Python 3.14.10, GCC 16.2.1 and Clang 22.1.8. See the [release decision](../../docs/adr/0081-frontend-and-lanes.md) for what the measurements justify.

## Public reproduction

Use a checkout with the preceding commit in Git history. Select an available logical CPU.

```sh
base=$(mktemp -d)
git archive 1dd6d6a7edb9a7357f84fb1ef403f3de531a50bb | tar -x -C "$base"
taskset -c 10 python3 -B bench/alpha7/compare.py "$base/rill"
python3 -B -m unittest discover -s tests -v
python3 -B bench/peers/verify.py
python3 -B bench/alpha6/pilot.py
```

[compare.py](compare.py) emits [raw samples](public.json) as two arrays per case, alpha 6 then alpha 7. Inside each array the rows are in execution order. Each row gives elapsed milliseconds through stdout collection, user plus system CPU milliseconds and Linux `ru_maxrss` in KiB. Only use RSS for the query. A short-lived executable can inherit a peak from its launcher. Each pair alternates which version goes first, starting with alpha 6.

- Query a function reading an adjacent 1 MiB string, in a fresh CLI process, eight pairs. Compare stdout byte for byte with the original packet. This isolates an asset-heavy source pattern.
- Run two 16 MiB byte streams twelve times per version. Include process startup and reading a file containing 65,536 copies of the byte range 0–255. Seek before timing. Check each answer against the exact Python result. Require the candidate binaries for `u64=(x&128)!=0` and `u64=x*x%65536` to equal the previous compiler's binaries for `u64=x>127` and `u64=x*x` respectively. These cases measure the cost of alternative spellings that previously lost direct lowering. Existing optimal spellings gain nothing from the rewrite.

## Private application measurements

Source and art remain outside this repository. Only an owner with matching inputs can replay these measurements. Use disposable copies.

[Snapshot samples](snapshot.txt) cover a 20-unit, 3,593,983-byte Archipolia snapshot, including three large generated asset files. The SHA-256 of the ordered GNU `sha256sum` manifest is `9a405420029ee1467820fa1ab4af902d42c559449b970092f92be75c80a6134a`. Pin to CPUs 10 and 12. Run `app context camera` and then `app --emit c` with every source file in build order, redirecting stdout to a file. Alternate the two versions in order AB BA BA AB AB BA. Columns are version (`base` for alpha 6 and `rillasm` for alpha 7), snapshot, command, status, elapsed seconds, CPU seconds, peak KiB and 16 hex digits of the output SHA-256. The C command includes the host compiler's check. One baseline run took 78 seconds with under one CPU second. Preserve the observation and use medians.

[Full builds](build.txt) use Archipolia 0.9.2, the [alpha 6 workload and artifact checks](../alpha6/README.md) on CPUs 4 and 6. Compare `old` (two parallel alpha 5 processes), `base` (paired alpha 6) and `new` (paired alpha 7 during review). Include asset generation, linking and packaging without build receipts. Each row gives the mode, full elapsed and child CPU seconds, then start and finish offsets for GCC, assembly and Clang, then the start of linking. Offsets in seconds use Bash EPOCHREALTIME immediately before invoking RillASM as zero. Thin wrappers log before and after each driver invocation. Full elapsed uses a monotonic timer. System load varied, with overlapping work and long stalls across all modes. Three samples per mode cannot establish a full-build improvement or attribute the previous regression to one component. The final candidate was checked separately against all six artifact hashes and both replay targets.
