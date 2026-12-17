"""Explore code generation and I/O chunk size with identical input and destination."""
import hashlib,json,os,random,statistics,subprocess as sp,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    allowed=sorted(os.sched_getaffinity(0))
    os.sched_setaffinity(0,{allowed[min(2,len(allowed)-1)]})
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)
        raw=path/'raw'
        raw.write_bytes(random.Random(97).randbytes(24<<20))
        tasks={}
        for tag,args in [('flat',['-w0']),('wrap',[])]:
            encoded=path/tag
            with encoded.open('wb') as out:
                sp.run(['/usr/bin/base64',*args,raw],stdout=out,check=True)
            tasks['encode_'+tag]=(raw,args,encoded)
            tasks['decode_'+tag]=(encoded,['-d'],raw)
        source=(ROOT/'apps/base64.rill').read_text()
        variants={}
        for n in [57*128,57*256,57*512,57*1024,57*2048,57*4096]:
            for unroll in [False, True]:
                key=f"{n}"+("_unroll" if unroll else "")
                src=path/(key+'.rill')
                import re
                src.write_text(re.sub(r"CHUNK = [0-9]+",f"CHUNK = {n}",source))
                binpath=path/key
                c=sp.check_output([ROOT/'rill','c',src,'--target','dispatch'])
                sp.run(['gcc','-O3','-march=x86-64','-fno-asynchronous-unwind-tables','-fno-semantic-interposition','-ffp-contract=off','-std=c11',*(['-funroll-loops'] if unroll else []),'-x','c','-','-o',binpath],input=c,check=True)
                variants[key]=binpath
        stats={}
        for case,(file,args,ref) in tasks.items():
            digest=hashlib.sha256(ref.read_bytes()).digest()
            stats[case]={k:[] for k in variants}
            for k,exe in variants.items():
                assert hashlib.sha256(sp.check_output([exe,*args,file])).digest()==digest
            order=list(variants)
            rng=random.Random(67)
            for _ in range(7):
                rng.shuffle(order)
                for k in order:
                    t=time.perf_counter_ns()
                    sp.run([variants[k],*args,file],check=True,stdout=sp.DEVNULL)
                    stats[case][k].append((time.perf_counter_ns()-t)/1e6)
        print(json.dumps(stats,indent=2))
if __name__=="__main__":main()
