"""Recompute the protocol fingerprint and verify controls before collecting answers."""
from study import *
from spec import types,pack

def identity():
    files=[*sorted(here.glob("*.py")),here.parent/"portfolio.py",here.parent/"jpeg/rss.c",
           repo/"agent/dense.py",repo/"rill",*sorted((repo/"skills/rillasm/scripts").glob("*"))]
    prev=Path(os.environ["OLD"])
    sources={str(p.relative_to(repo)):sha(p.read_bytes()) for p in files if p.is_file()}
    old={str(p.relative_to(prev)):sha(p.read_bytes()) for p in [prev/"rill",*sorted((prev/"skills/rillasm/scripts").glob("*"))] if p.is_file()}
    return dict(sources=sources,old=old,tools={k:sp.check_output(v,text=True).splitlines()[0] for k,v in
            {"python":["python3","-V"],"gcc":["gcc","-dumpfullversion"],"rust":["rustc","-V"],
             "go":["go","version"],"arm":["aarch64-linux-gnu-gcc","-dumpfullversion"],
             "qemu":["qemu-aarch64-static","--version"]}.items()},
        packets={key:sha(packet(mode,block).encode()) for key,mode,block in authors()},
        oracles={str(i):{g:[[sha(data),sha(result)] for data,result in cases(i,g)]
                        for g in ("public","hidden","speed")} for i in REFERENCE})

def canonical(i,m):
    src=REFERENCE[i]
    if m not in DENSE: return src
    if i==6: return "@export;"+pack(src.split("\n",1)[1],m)
    text=pack(types(m,i)+src,m)
    return text[text.index("def solve"):] if i in (9,10) else text

def controls():
    checked={}
    for i,src in REFERENCE.items():
        row=checked[str(i)]={}
        for m in ["plain","ascii","han"]+(["old"] if i in OLD else []):
            source=canonical(i,m)
            for target in (["x86-64"] if m=="old" else ["x86-64","aarch64"]):
                with tempfile.TemporaryDirectory() as tmp:
                    d=Path(tmp)
                    arm=target=="aarch64"
                    exe=compile_app(m,i,source,d,arm)
                    for g in ("public","hidden","speed"):
                        error=judge(exe,i,g,arm)
                        if error: raise ValueError((m,i,g,error))
                    root=Path(os.environ["OLD"]) if m=="old" else repo
                    asm=sha(sp.check_output([root/"rill","asm","main.rill","--target",target],cwd=d))
                    tag="old" if m=="old" else target
                    if row.setdefault(tag,asm)!=asm: raise ValueError((m,i,target,"assembly drift"))
        print(i,"ok",file=sys.stderr,flush=True)
    return checked

if __name__=="__main__":
    report=identity()
    report["controls"]=controls()
    print(json.dumps(report,indent=2))
