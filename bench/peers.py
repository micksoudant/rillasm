"""Warm compiler filesystem and Go dependency cache. Fresh main file per build."""
from portfolio import *
import sys

report=setup()
report.update(go=sp.check_output(["go","version"],text=True).strip(),
              rust=sp.check_output(["rustc","-V"],text=True).strip(),builds={},checks={})
report["build_method"]="Each command has a fresh source path, executable path and comment. Five measured builds after one warm-up per compiler. Private warmed Go dependency cache. No Rust incremental or Cargo."
rng=random.Random(137)
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    os.environ.update(GOCACHE=str(d/"go-cache"),GOTELEMETRY="off",GOTOOLCHAIN="local",GOAMD64="v1",GOPROXY="off")
    matched="--matched" in sys.argv
    for tag in (["grep"] if matched else ["lines","grep","transpose"]):
        peer="fastgrep" if matched else tag
        files={lang:ROOT/f"bench/{peer}.{ext}" for lang,ext in [("rust","rs"),("go","go")]}
        report["peer_"+tag]=peer
        files["rill"]=ROOT/("examples" if tag=="lines" else "apps")/(tag+".rill")
        order=list(files)
        samples={k:[] for k in order}
        bins={}
        for i in range(6):
            rng.shuffle(order)
            for k in order:
                src=d/f"{tag}{i}{files[k].suffix}"
                src.write_text(files[k].read_text()+("\n#" if k=="rill" else "\n//")+str(i)+"\n")
                exe=d/f"{tag}-{k}-{i}"
                cmd={"go":["go","build","-o",exe,src],
                     "rust":["rustc","-O","-C","linker-features=-lld",src,"-o",exe],
                     "rill":[ROOT/"rill","build",src,"-o",exe]}[k]
                start=time.perf_counter_ns()
                sp.run(cmd,cwd=d,check=True)
                ms=(time.perf_counter_ns()-start)/1e6
                if i: samples[k].append(ms)
                bins[k]=exe
        report["builds"][tag]=dict(samples_ms=samples,median_ms={k:statistics.median(v) for k,v in samples.items()})
        report["linked_text"][tag]={k:text_bytes(v) for k,v in bins.items()}
        def test(args,src,expected,status=0):
            for k,exe in bins.items():
                p=sp.run([exe,*args],input=src,capture_output=True,timeout=10)
                if (p.returncode,p.stdout)!=(status,expected): raise ValueError((tag,k,args,p.returncode))
            report["checks"][tag]=report["checks"].get(tag,0)+1
        def case(label,src,original,args=(),status=0):
            cmds={"reference":original,**{k:[v,*args] for k,v in bins.items()}}
            report["results"].append(run_case(d,tag+"/"+label,src,cmds,status=status))
        if tag=="lines":
            for n in (0,1,7,63,64,65,65535,65536,65537,131091):
                data=rng.randbytes(n)
                test([],data,f"{data.count(10)}\n".encode())
            for key,src in [("random",rng.randbytes(16777217)),("dense",b"a\n"*8388608),("none",b"x"*16777216)]:
                case(key,src,["wc","-l"])
        if tag=="grep":
            for needle in ["","a","aa","-x","abc","é"]:
                for data in [b"",b"\n\n",b"a\0\nabc\n-x",b"x"*131071+b"abc\naaaa",b"\xc3\xa9"]:
                    lines=data.split(b"\n")
                    if not lines[-1]: lines.pop()
                    n=sum(needle.encode() in l for l in lines)
                    test([needle],data,f"{n}\n".encode(),int(n==0))
            row=b"OKAY,"+b"a"*58+b","+b"b"*63+b"\n"
            data=((b"ERR!"+row[4:])+row*99)*2000
            for needle in ["ERR","not-found","aa"]:
                case(needle,data,["grep","-aFc","--",needle],[needle],int(needle=="not-found"))
        if tag=="transpose":
            for w,h in [(1,1),(32,7),(33,33),(19,82),(1025,3)]:
                data=rng.randbytes(3*w*h)
                src=f"P6\n# test\n{w} {h}\n255\n".encode()+data
                dst=f"P6\n{h} {w}\n255\n".encode()+b"".join(data[i:i+3] for x in range(w) for i in range(x*3,len(data),3*w))
                test([],src,dst)
            for w,h in [(2049,2047),(4096,256),(257,4095)]:
                case(f"{w}x{h}",f"P6\n{w} {h}\n255\n".encode()+rng.randbytes(w*h*3),["pamflip","-transpose"])
print(json.dumps(report,indent=2))
