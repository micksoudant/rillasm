"""From RillASM alpha 11 checkout run: taskset -c 10 python3 -B /path/to/compare.py > results.json"""
import sys,os,random,subprocess as sp,tempfile,platform,hashlib,json
from pathlib import Path
from statistics import median
from time import perf_counter_ns as now
root=Path.cwd()
peers=root/"bench/peers"
sys.path.insert(0,str(peers))
from compare import TABLES,RUST,stats
rill=root/"rill"
def out(*cmd):return sp.check_output(cmd,text=True).strip()
def run(*cmd):sp.run(cmd,check=True)
res=dict(revision=out("git","rev-parse","HEAD"),version=out(rill,"--version"),rust=out("rustc","-Vv"),gcc=out("gcc","-dumpfullversion"),cpu=next(s for s in Path("/proc/cpuinfo").read_text().splitlines() if s.startswith("model name")),affinity=sorted(os.sched_getaffinity(0)),python=platform.python_version(),streams={},arrays={})
def stream(d,task,sources,extra=False):
    key=list(sources)
    cmds={}; programs={}; builds={k:[] for k in key}; times={k:[] for k in key}
    for k in key:
        path=d/(k+(".rk" if k=="rill" else ".rs"))
        path.write_text(sources[k])
        exe=d/k
        programs[k]=exe
        if k=="rill": cmds[k]=[rill,"build",path,"--target","avx2" if extra else "x86-64","-o",exe]
        else: cmds[k]=[*RUST,"-C","target-cpu=x86-64"+("-v3" if extra else ""),path,"-o",exe]
    def expected(data):
        if task in TABLES:return data.translate(TABLES[task])
        if task=="distance":fn=lambda x:abs(x-37)
        elif task=="count":fn=lambda x:int(x>127)
        else:fn=lambda x:x*x
        return (str(sum(map(tuple(fn(x) for x in range(256)).__getitem__,data)))+"\n").encode()
    def order(i):
        seq=key[::(-1 if i%2 else 1)]
        j=(i//2)%len(seq)
        return seq[j:]+seq[:j]
    small=bytes(range(256))*257+b"\x00\xff\x25"
    want=expected(small)
    for k in key:
        run(*cmds[k])
        for n in (0,1,15,16,17,255,256,257,65535,65536,65537):
            assert sp.check_output([programs[k]],input=small[:n])==expected(small[:n]),(task,k,n)
    for i in range(6):
        for k in order(i):
            programs[k].unlink()
            start=now();run(*cmds[k]);builds[k].append((now()-start)/1e6)
            assert sp.check_output([programs[k]],input=small)==want
    want=expected(data)
    for i in range(13):
        for k in order(i):
            with (d/"input").open("rb") as f,(d/"output").open("wb") as o:
                start=now();sp.run([programs[k]],stdin=f,stdout=o,check=True);elapsed=(now()-start)/1e6
            assert (d/"output").read_bytes()==want,(task,k)
            if i:times[k].append(elapsed)
    row={k:dict(build_ms=stats(builds[k]),run_ms=stats(times[k]),bytes=programs[k].stat().st_size,source=sources[k]) for k in key}
    res["streams"][task]=row
    print(task,[(k,round(v["build_ms"]["median"],2),round(v["run_ms"]["median"],2),round(v["run_ms"]["mad"],2),v["bytes"]) for k,v in row.items()],file=sys.stderr,flush=True)
def arrays(d):
    src=root/"demos/kernels.rk"; here=peers/"arrays"
    run(rill,"header",src,"-o",d/"api.h")
    for arch,tag in (("x86-64","x86-64"),("avx2","x86-64-v3")):
        run(rill,"asm",src,"--target",arch,"-o",d/"rill.s")
        run("rustc","-O","-C","panic=abort","-C","target-cpu="+tag,"--crate-type=lib","--emit=obj",here/"kernels.rs","-o",d/"rust.o")
        for lang,f in (("rill","rill.s"),("rust","rust.o")):
            run("gcc","-O2","-I",d,here/"bench.c",d/f,"-o",d/lang)
        vals={}
        for i in range(6):
            for lang in (("rill","rust") if i%2==0 else ("rust","rill")):
                rows=out(d/lang).splitlines()
                assert len(rows)==14
                for line in rows:
                    n,reps,*ns=map(int,line.split())
                    for op,t in zip(("dot","clip","gain"),ns):
                        vals.setdefault(f"{arch}-{op}-{n}",{}).setdefault(lang,[]).append(t/reps)
        for k,pair in vals.items():
            res["arrays"][k]={lang:stats(xs) for lang,xs in pair.items()}
            print(k,*[round(median(v),2) for v in pair.values()],file=sys.stderr,flush=True)
with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
    d=Path(tmp)
    data=random.Random(217).randbytes(64*1024*1024+37)
    res["input_bytes"]=len(data);res["input_hash"]=hashlib.sha256(data).hexdigest()
    (d/"input").write_bytes(data)
    rust=(root/"bench/widen/sse2.rs").read_text()
    simd=rust[:rust.index("// SSE2")]+"""fn count(bytes: &[u8]) -> u64 {
    let mut chunks = bytes.chunks_exact(16);
    let whole = unsafe {
        let reference = _mm_set1_epi8(37);
        let mut acc = _mm_setzero_si128();
        for chunk in &mut chunks {
            let v = _mm_loadu_si128(chunk.as_ptr().cast());
            acc = _mm_add_epi64(acc, _mm_sad_epu8(v, reference));
        }
        let mut lanes = [0u64; 2];
        _mm_storeu_si128(lanes.as_mut_ptr().cast(), acc);
        lanes[0] + lanes[1]
    };
    whole + chunks.remainder().iter().map(|x| x.abs_diff(37) as u64).sum::<u64>()
}

"""+rust[rust.index("fn main"):]
    simple=simd[simd.index("use std::io"):simd.index("fn count")]+"""fn count(bytes: &[u8]) -> u64 {
    bytes.iter().map(|x| x.abs_diff(37) as u64).sum()
}

"""+rust[rust.index("fn main"):]
    stream(d,"distance",dict(rill="u64=x>37?x-37:37-x\n",rust=simple,simd=simd))
    for task,path in (("rot13","peers/tuned/rot13.rs"),("posterize","peers/tuned/posterize.rs"),("count","widen/sse2.rs"),("energy","energy/sse2.rs"),("energy_avx","energy/avx/avx.rs")):
        rk=task.split("_")[0]+".rk"
        stream(d,task,dict(rill=(root/"demos"/rk).read_text(),rust=(root/"bench"/path).read_text()),task.endswith("avx"))
    arrays(d)
print(json.dumps(res,indent=2))
