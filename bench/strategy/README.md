# Planning evidence for 1.2

Use [ADR-0044](../../docs/adr/0044-research-plan.md) and the [research roadmap](../../docs/ROADMAP-1.2.md). These probes test feasibility on known tasks. They make no change to the installed compiler. Start in the repository root at this evidence revision with a fresh absolute scratch directory. The programs are trusted local fixtures. Use [the transfer prerequisites](../transfer/README.md), Python 3.10+, Node with js-tiktoken 1.0.21, GCC 16.2.1, GNU size, aarch64-linux-gnu-gcc 16.2.0 and qemu-aarch64-static on Linux x86-64. No peer compiler is needed here.

## Token budgets

```sh
python3 -B bench/strategy/budget.py > "$scratch/budget.json"
cmp "$scratch/budget.json" bench/strategy/budget.json
```

The [calculation](budget.py) uses the prior study's separate-field counting policy and checks the executable portion of the tiny starter with RillASM. Each model has 12 correct solutions per workflow. Compare 70% of the smaller Rust and Go total rounded down. The cost at parity replaces all non-submitted traffic with the Go amount, leaving the RillASM payload unchanged. The tiny variant retokenizes the whole packet. ASCII substitutes the existing mechanical spelling without charging for learning it. Neither estimate predicts fresh behavior.

The [sketch](budget.json) charges the listed guide plus common task rules three times, three copies of four hypothetical programs, and the original Go traffic outside its starting packet and submitted code. That amounts to 321 + 168 + 594 o200k tokens. These hand-picked strings assume one ideal solution per task. They are invalid in the released language. Library parity would also change peer totals.

## Checked word loads

```sh
for i in 1 2; do
    taskset -c 6 python3 -B bench/strategy/words.py --pilot > "$scratch/pilot-$i.json"
done
for i in 1 2; do
    taskset -c 6 python3 -B bench/strategy/words.py > "$scratch/words-$i.json"
done
python3 -B tools/check_evidence.py
```

Use an available logical CPU. The [program](words.py) pins generated C from [the 1.1 loop](../transfer/tuned/3.rill) by digest. It builds six variants with the same compiler settings per architecture. Each must match the independent [Python oracle](../transfer/tasks.py) on 76 executions per target, including repeated fixtures and additional boundary inputs. Reports store aggregate completion, generated C and assembly hashes, selected instruction counts, [GCC vectorization remarks](https://gcc.gnu.org/onlinedocs/gcc/Developer-Options.html), native linked .text size and native time samples. Times vary. The [first](words-1.json) and [second](words-2.json) reports extend the preliminary [four-way run](pilot-1.json) and [repeat](pilot-2.json) by adding two checked controls. Compare within each report. The shorter pilot left small-input timing inconclusive.

- `current` is the original generated C. `adjacent` rereads consecutive words beginning at word index one. Both retain byte bounds checks.
- `_proven` uses memcpy at proven offsets on this fixed little-endian fixture with no load check. It is an experimental control only. `_checked` checks the **word** index against the number of complete words before doubling the index and using memcpy.
- Given n bytes and 0 ≤ i < floor(n/2), the last accessed byte 2i+1 is less than n. When i ≥ 1 the previous word is valid too. No arithmetic wraps. The first comparison against 65535 is always false and the input cannot change here. A general compiler must establish those facts or preserve the original behavior. Never remove bounds checks based on resemblance to this example.

The [ledger](../../docs/LEDGER.md#adjacent-16-bit-words) includes gains and losses. Native times are for fresh processes, regular files and the entire CLI including I/O. Use the independent [1.1 study](../transfer/README.md) for historical peer measurements. No fresh Rust or Go binaries were timed here.

To reproduce the dispatch coverage observation run the following from the same checkout.

```sh
for f in apps/*.rill; do
    ./rill asm "$f" --target x86-64 > "$scratch/base.s" || exit 1
    ./rill asm "$f" --target dispatch > "$scratch/dispatch.s" || exit 1
    cmp -s "$scratch/base.s" "$scratch/dispatch.s" || echo "$f differs"
done
```

After combining the scripts, one additional [pilot](pilot-verify.json) and [full run](words-verify.json) verified the same target reports, assembly hashes, executable text sizes, case counts and output digests. These reruns check the final reproduction commands. They reuse the same workloads and cannot establish generalization.
