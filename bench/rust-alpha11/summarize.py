"""Run from the pinned checkout with the captured JSON files beside this script."""
import sys,json
from pathlib import Path
from statistics import median
root=Path.cwd()
here=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'bench/peers'))
from compare import tokens,stats
r=json.loads((here/'results.json').read_text())
u=json.loads((here/'units.json').read_text())
src={f"{t}/{l}":v['source'] for suite in (r["streams"],{'unit-'+k:v for k,v in u.items()}) for t,row in suite.items() for l,v in row.items()}
src.update({'arrays/rill':(root/'demos/kernels.rk').read_text(),'arrays/rust':(root/'bench/peers/arrays/kernels.rs').read_text()})
ct=tokens(src)
(here/'tokens.json').write_text(json.dumps(ct,indent=2)+'\n')
def fmt(s):
    if isinstance(s,list):s=stats(s)
    return f"{s['median']:,.3f} ± {s['mad']:,.3f}"
def table(header, rows):
    print('| '+' | '.join(header)+' |')
    print('|:---|'+'---:|'*(len(header)-1))
    for row in rows:print('| '+' | '.join(map(str,row))+' |')
    print()
print(f"""# RillASM alpha 11 and Rust on Linux x86-64

[{r['version']}](https://github.com/micksoudant/rillasm/tree/{r['revision']}) · {r['rust'].splitlines()[0]} · {r['cpu'].split(':')[1].strip()} · logical CPU {r['affinity'][0]}

Times are medians ± median absolute deviation. Lower times are better. The ratio divides Rust time by RillASM time, so values above 1 favor RillASM. Small differences can be noise. The runs share a single host with variable load.

The [first full run](first/results.md) on CPU 6 showed large swings, especially on arrays. A follow-up one-second sample showed CPU 6 fully occupied after the test. The complete suite was repeated on CPU 10, which had been about 6% busy in the same sample. Only the selected core and the untimed Python reference calculation changed. The repeated run is shown below.

## Standalone byte streams

Whole program time in milliseconds, including launch and I/O on tmpfs, for 64 MiB + 37 bytes. Each pairing uses 12 timed runs after warmup and six fresh builds per implementation after warmup. Each program passed boundary tests and each timed output matched a Python reference. Rust uses optimized single-unit compilation, stripped symbols and abort on panic. Count and energy use explicit Rust SIMD. The two distance rows share one RillASM measurement. The last row uses AVX2 and Rust x86-64-v3. The other rows target baseline x86-64.
""")
rows=[]
for t,p in r['streams'].items():
    for k in list(p)[1:]:
        a,b=p['rill'],p[k]
        rows.append([t+(' SSE2 Rust' if k=='simd' else ''),fmt(a['run_ms']),fmt(b['run_ms']),round(b['run_ms']['median']/a['run_ms']['median'],3),fmt(a['build_ms']),fmt(b['build_ms']),f"{a['bytes']:,} / {b['bytes']:,}"])
table(['Workload','RillASM ms','Rust ms','Ratio','RillASM build ms','Rust build ms','Bytes RillASM / Rust'],rows)
print("""## Native functions

Both languages link to the same C caller. Timings cover 20 in-process batches after warmup. Each row is a different batch, defined in bench/alpha11/native.c. Build times cover six fresh object builds, excluding the common link. The RillASM source comes from the first guide E Astra drafts in bench/alpha11/trials.json. The Rust equivalents were written for this test. Each passed the stated number of reference checks and the timed checksums agreed.
""")
rows=[]
for t,p in u.items():
    a,b=p.values()
    rows.append([t,fmt(a['runtime_ms']),fmt(b['runtime_ms']),round(median(b['runtime_ms'])/median(a['runtime_ms']),3),fmt(a['build_ms']),fmt(b['build_ms']),a['checks']])
table(['Workload','RillASM ms','Rust ms','Ratio','RillASM build ms','Rust build ms','Checks each'],rows)
print("""## Array functions

Time per call in nanoseconds. The common bench/peers/arrays/bench.c harness checks boundary cases and output arrays. Six launches per language and target alternate in order, with one warmup and seven timed batches per size and launch. The 42 samples per cell are grouped within those launches. AVX2 and Rust x86-64-v3 enable somewhat different feature sets.
""")
table(['Target, function, length','RillASM ns','Rust ns','Ratio'],[[t,fmt(p['rill']),fmt(p['rust']),round(p['rust']['median']/p['rill']['median'],3)] for t,p in r['arrays'].items()])
print("""## Source size

Complete submitted files including whitespace, any comments and Rust I/O or C interface code. RillASM supplies a stream driver and kernel loops. These figures exclude prompts, guides, retries and tools. The selections measure these implementations only. They do not measure total agent cost or author success.
""")
rows=[]
for name,keys in [('Two filters',['rot13','posterize']),('Distance, iterator',['distance']),('Distance, SSE2',['distance']),('Three array functions',['arrays']),('Five native units',['unit-'+t for t in u])]:
    vals=[sum(m[t+'/'+k] for t in keys) for m in ct.values() for k in ('rill','simd' if name.endswith('SSE2') else 'rust')]
    rows.append([name,*vals])
table(['Source','RillASM o200k','Rust o200k','RillASM cl100k','Rust cl100k'],rows)
print(f"""## Reproduction

Check out `{r['revision']}` and run the following from the repository root. Set D to the extracted comparison folder. Use a valid single CPU ID in place of 10 if needed. Python {r['python']}, GCC {r['gcc']}, GNU ld.bfd, {r["rust"].splitlines()[0]}, Node and js-tiktoken are required. The CPU must support x86-64-v3. Use a fresh copy of the folder to keep the original measurements.

```sh
taskset -c 10 python3 -B "$D/compare.py" > "$D/results.json"
taskset -c 10 python3 -B "$D/units.py" > "$D/units.json"
python3 -B "$D/summarize.py" > "$D/results.md"
```

The two JSON result files include full stream and unit source, timings and checks. The checkout supplies the array sources and common harnesses. These are small workloads. No full application, incremental build, memory safety or blind cross-language authoring test was performed.""")
