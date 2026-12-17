"""Supply the compiled 1BRC sources directory and optional row count. Run on a volume with 16 GB free for 1B."""
from portfolio import *
import sys
import shutil
src=Path(sys.argv[1]).resolve()
rows=int(sys.argv[2]) if len(sys.argv)>2 else 1000000
cpus=sorted(os.sched_getaffinity(0))[:int(sys.argv[3]) if len(sys.argv)>3 else 1]
report=setup()
os.sched_setaffinity(0,cpus)
report["cpu_set"]=cpus
os.environ["LC_ALL"]="C.UTF-8"
report.update(rows=rows,java=sp.check_output(["java","--version"],text=True).splitlines()[0],
              sources={p.name:sha(p.read_bytes()) for p in src.glob("*.java") if p.stem in ("CalculateAverage_baseline","CreateMeasurements","CalculateAverage_gonix")})
java=["java","--enable-preview",f"-XX:ActiveProcessorCount={len(cpus)}","-Xmx512m","-cp",src]
def command(cls):
    return java+["dev.morling.onebrc."+cls]
with tempfile.TemporaryDirectory(dir=src) as tmp:
    d=Path(tmp)
    exe=compile_app("portable","weather",d)
    report["linked_text"]["portable"]=text_bytes(exe)
    report["rill_sources"]={"portable":sha((ROOT/"apps/weather.rill").read_bytes())}
    controls={}
    for tag in ("baseline","records"):
        other=compile_app("portable",tag,d,folder="bench/stations")
        controls[tag]=[other,d/"measurements.txt"]
        report["linked_text"][tag]=text_bytes(other)
        report["rill_sources"][tag]=sha((ROOT/f"bench/stations/{tag}.rill").read_bytes())
    inp=d/"measurements.txt"
    if rows>100000000 and shutil.disk_usage(d).free<16000000000: raise ValueError("insufficient space")
    sp.run(command("CreateMeasurements")+[str(rows)],cwd=d,stdout=sp.DEVNULL,check=True)
    print("generated",inp.stat().st_size,file=sys.stderr,flush=True)
    h=hashlib.sha256()
    with inp.open("rb") as f:
        for chunk in iter(lambda:f.read(1048576),b""): h.update(chunk)
    cmds={"portable":[exe,inp],**controls,"gonix":command("CalculateAverage_gonix"),"original":command("CalculateAverage_baseline")}
    samples={k:[] for k in cmds}
    digest=None
    rss={k:[] for k in cmds}
    for i in range(1 if rows>10000000 else 6):
        for key in list(cmds)[::1 if i%2==0 else -1]:
            start=time.perf_counter_ns()
            with tempfile.TemporaryFile() as output:
                with sp.Popen(cmds[key],cwd=d,stdout=output) as child:
                    _,status,usage=os.wait4(child.pid,0)
                    child.returncode=os.waitstatus_to_exitcode(status)
                    if child.returncode: raise ValueError((key,status))
                output.seek(0)
                out=output.read()
                rss[key].append(usage.ru_maxrss)
            ms=(time.perf_counter_ns()-start)/1e6
            print(key,ms,sha(out),file=sys.stderr,flush=True)
            if digest and digest!=sha(out): raise ValueError("disagreement")
            digest=sha(out)
            if i or rows>10000000: samples[key].append(ms)
    report["method"]="Pinned CPU set, named file, fresh processes, output captured, JVM startup included. Alternate order after one warm-up per program for small runs. One run each only above 10M."
    report["results"].append(dict(name="weather",input=h.hexdigest(),bytes=inp.stat().st_size,output=digest,
        peak_kib=rss,samples_ms=samples,median_ms={k:statistics.median(v) for k,v in samples.items()}))
    print(json.dumps(report,indent=2))
