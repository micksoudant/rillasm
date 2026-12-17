# Independent review of the 2.0 foundations

2026-12-17 · Compiler b9347e0 · Linux x86-64. The repository suite passed 23 tests and skipped AArch64 because the cross setup was unavailable. The two cases below escaped those tests. Run the examples from the checkout root. Findings refer to the reviewed revision.

## Follow-up

[ADR-0054](adr/0054-compiler-experiments-and-peer-baseline.md) addresses both bugs below. The [regression tests](../tests/test_core.py) cover redirected input, hard links and floating limits. Constant folding and [modular cancellation](../bench/invariant/README.md) also landed after this review. The examples below preserve the original findings.

## Findings at b9347e0

1. **Input protection skips stdin.** The following check exited 0 and replaced the source with `ok`. Compare the output inode with the regular file on descriptor 0 when reading `-`. Expect `E_PATH` and unchanged contents for both the original and a hard link. Retain pipe input.

```sh
d=$(mktemp -d)
printf ':=x\n' > "$d/src.rk"
./rill check - -o "$d/src.rk" < "$d/src.rk"
cat "$d/src.rk"
```

2. **Spelling changes floating range checks.** One unit above the maximum finite value, an integer fails while adding `.0` or `e0` succeeds at both widths. The decimal path rounds before comparing the limit. Check exact range at the boundary, then apply the specified rounding. Each row should accept only the maximum.

```sh
python3 -B - <<'PY'
import subprocess
for t,m in [('f32',(2**24-1)*2**104),('f64',(2**53-1)*2**971)]:
    for s in [str(m),str(m+1),str(m+1)+'.0',str(m+1)+'e0']:
        r=subprocess.run(['./rill','check','-'],input=f'f(x):{t}=x*{s}',
                         capture_output=True,text=True)
        print(t,s[-6:],r.returncode)
PY
```

## Next experiments in priority order

1. **Expand correct programs per task.** Keep explicit widening first. Separate element, intermediate and accumulator width in the test oracle. A count alone cannot distinguish widening before multiplication from widening afterwards. Use u8 inputs 255 and 255, whose wide product is 65,025 and wrapped product is 1. Include empty input and runs crossing 255 and 65,536 elements.
2. **Test handoffs before shrinking the guide.** The checkout guide puts three library exports and a stream in one block. Copying all four disables the standalone SSE2 route. A grouped `k` becomes an array in named form unless marked `$k`. Give fresh agents a mixed file, an established header and an unused parameter. Compare the current guide with separate example blocks and one `--against` example. Charge discovery, commands, replies and repairs. Grade ABI and output separately, including threshold equality and masked shifts. Record actual backend selection.
3. **Reduce work per element.** Compare fused, tiled and separate maps first on real pipelines. Then try unsigned constant folding after validation, including masked shifts and equal select arms. At this revision `printf ':=x<<(1+1)\n' | ./rill asm - --target x86-64 --backend direct` fails while `:=x<<2` works. Direct AVX2 still reads the array twice per vector for `f x=x+1-x`. Modular cancellation exposes the existing invariant reduction. Preserve rejected divisors and invalid dead branches. Exclude floating reassociation. Time both builds and execution, with unaffected controls.
4. **Only specialize tails for workloads that benefit.** A pure map over disjoint buffers can redo the final 16 in-bounds bytes on a partial vector. Reductions would double count. The following probe won on 15-byte remainders but regressed on some full vectors. Retain the current default.

## Partial-vector probe

Ryzen 9 7940HS, CPU 10. Median ± median absolute deviation in ns per call, 12 alternating pairs from the [fusion caller](../bench/fusion/caller.c). The probe checked lengths 0–512, all measured lengths and output canaries. It excludes process startup and I/O. It did not repeat guard-page testing on the modified assembly.

| Bytes | ROT13 current → overlap | Posterize current → overlap |
|---:|---:|---:|
| 16 | 1.93 ± 0.00 → 2.36 ± 0.01 | 1.27 ± 0.00 → 2.13 ± 0.00 |
| 31 | 17.16 ± 0.06 → 3.04 ± 0.06 | 7.48 ± 0.02 → 2.14 ± 0.01 |
| 257 | 14.83 ± 0.05 → 14.70 ± 0.01 | 7.52 ± 0.04 → 8.82 ± 0.07 |
| 271 | 29.40 ± 0.06 → 14.75 ± 0.09 | 13.66 ± 0.11 → 8.79 ± 0.02 |
| 65,536 | 3334.44 ± 26.06 → 3309.13 ± 6.34 | 1774.60 ± 11.50 → 1772.98 ± 10.58 |

A second layout with an early return on aligned lengths retained both the 31-byte gains and 16-byte losses. Large aligned blocks showed little difference. Compare a representative mix of lengths before adopting either change.

<details>
<summary>Replay the first layout with GCC and Python</summary>

```sh
taskset -c 10 python3 -B - <<'PY'
from pathlib import Path
import statistics as st, subprocess as sp, tempfile, codecs
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    source=Path('bench/fusion/caller.c').read_text()
    source=source[:source.index('static void separate')]+'extern kernel separate;\n'+source[source.index('static kernel *const'):]
    source=source.replace('7, 32, 257, 4096, 65536, large','7, 16, 17, 31, 32, 257, 271, 4096, 65536').replace('n<=33','n<=512')
    (p/'test.c').write_text(source)
    for name in ['rot13','posterize']:
        asm=sp.check_output(['./rill','asm',f'demos/{name}.rk'],text=True)
        changed=asm.replace('jz .Lbyte_tail','jz .Lbyte_tiny').replace('.Lbyte_tail:', '''cmp rcx, rdx
jae .Lbyte_done
lea rcx, [rdx - 16]
jmp .Lbyte_loop
.Lbyte_tiny:''')
        # Last vector processes n-16..n-1. rcx=n after add so no further iteration.
        for symbol,data in [('separate',asm),('fused',changed)]:
            (p/(symbol+'.s')).write_text(data.replace('rill_main',symbol))
        sp.run(['gcc','-O2','test.c','separate.s','fused.s','-o','test'],cwd=p,check=True)
        lut=bytes(range(256))
        lut=codecs.encode(lut.decode('latin1'),'rot13').encode('latin1') if name=='rot13' else bytes(x//64*85 for x in lut)
        pairs={}
        for line in sp.check_output([p/'test'], input=lut).splitlines():
            n,j,k,t=map(int,line.split())
            pairs.setdefault(n,[[],[]])[j].append(t/k)
        for n,(a,b) in pairs.items():
            def spread(z):
                m=st.median(z)
                return f'{m:.2f} ± {st.median(abs(x-m) for x in z):.2f}'
            print(name,n,spread(a),spread(b),round(st.median(a)/st.median(b),2))
PY
```

</details>
