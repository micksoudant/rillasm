"""Supply a 369c7dd git archive directory. rustc, GNU, SDL3 and AVX2 required."""
from portfolio import *
import sys
import base64

sys.path.insert(0,str(ROOT/"skills/rillasm/scripts"))
from language import parse
from tune import measure,tag_symbols

old=Path(sys.argv[1]).resolve()
report=setup()
report.update(rustc=sp.check_output(["rustc","-V"],text=True).strip(),baseline="369c7dd",clean_build_ms={})
rng=random.Random(5992)

def timed_build(d,tag,cmds):
    order=list(cmds)
    samples={k:[] for k in order}
    for i in range(6):
        rng.shuffle(order)
        for k in order:
            target=d/f"{tag}-{i}-{k}"
            start=time.perf_counter_ns()
            sp.run([*cmds[k],"-o",target],check=True)
            dt=(time.perf_counter_ns()-start)/1e6
            if i: samples[k].append(dt)
    report["clean_build_ms"][tag]=dict(samples=samples,median={k:statistics.median(v) for k,v in samples.items()})
    return {k:d/f"{tag}-5-{k}" for k in order}

def kernels(d):
    src=ROOT/"examples/kernels.rill"
    rust=["rustc","-O","-C","target-feature=+avx2","--crate-type=lib","--emit=asm",ROOT/"bench/kernels.rs"]
    cmds={"rust":rust,"rill":[ROOT/"rill","asm",src,"--backend","direct","--target","avx2"],
          "old":[old/"rill","asm",src,"--backend","direct","--target","avx2"]}
    exes=timed_build(d,"assembly",cmds)
    other={}
    for key in ["old","rust"]:
        obj=d/(key+".o")
        asm=exes[key].read_text()
        if key=="old": asm=tag_symbols(asm,key)
        if key=="rust": sp.run([*rust[:5],"--emit=obj",rust[-1],"-o",obj],check=True)
        else: sp.run(["gcc","-c","-x","assembler","-","-o",obj],input=asm,text=True,check=True)
        other[key]=obj
    report["kernels"]=measure(parse(src.read_text()),"31,4096,262144",(ROOT/"bench/baseline.c").read_text(),
                             ("checksum",(ROOT/"bench/factored.c").read_text()),comparison_objects=other)

def game(d,exes):
    digest=None
    samples={k:[] for k in exes}
    for k,exe in exes.items():
        sp.run([exe,"--test"],env={**os.environ,"SDL_VIDEODRIVER":"dummy"},check=True)
        with sp.Popen([exe,"--video"],stdout=sp.PIPE) as p:
            h=hashlib.sha256()
            for chunk in iter(lambda:p.stdout.read(1048576),b""): h.update(chunk)
            assert p.wait()==0
        if digest: assert digest==h.hexdigest()
        digest=h.hexdigest()
    order=list(exes)
    for i in range(8):
        rng.shuffle(order)
        for k in order:
            vals=list(map(int,sp.check_output([exes[k],"--bench"]).split()))
            assert len(vals)==1200
            if i: samples[k].append(statistics.median(vals))
    report["game"]=dict(replay_sha256=digest,median_frame_ns=samples)

with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    data=rng.randbytes(16777217)
    for tag in ["lines","scan","base64","skylark"]:
        folder="examples" if tag in ("lines","scan") else "apps"
        target="dispatch" if tag=="base64" else "x86-64"
        cmds={k:[root/"rill","build",(ROOT if tag=="scan" else root)/folder/(tag+".rill"),"--target",target]
              for k,root in [("old",old),("rill",ROOT)]}
        if tag=="lines":
            cmds["rust"]=["rustc","-O","-C","linker-features=-lld",ROOT/"bench/lines.rs"]
            cmds["rust_native"]=cmds["rust"]+["-C","target-cpu=native"]
            cmds["rill_native"]=cmds["rill"][:-1]+["native"]
        bins=timed_build(d,tag,cmds)
        report["linked_text"][tag]={k:text_bytes(v) for k,v in bins.items()}
        if tag=="skylark":
            game(d,bins)
        elif tag=="base64":
            for task,src,args in [("encode",data,["-w0"]),("decode",base64.b64encode(data),["-d"])]:
                report["results"].append(run_case(d,task,src,{k:[v,*args] for k,v in dict(bins,gnu="base64").items()}))
        else:
            report["results"].append(run_case(d,tag,data,{**{k:[v] for k,v in bins.items()},"gnu":["wc","-l"]}))
    kernels(d)
print(json.dumps(report,indent=2))
