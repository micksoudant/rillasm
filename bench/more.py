"""Workload classes are timed separately. Encoding and verification are outside timings."""
from portfolio import *


def main():
    report=setup()
    report["versions"]={name:sp.check_output([name,flag],stderr=sp.STDOUT,text=True).splitlines()[0]
                        for name,flag in [("djpeg","-version"),("factor","--version"),("lz4","--version")]}
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        rng=random.Random(652)
        for tag,ref,args in [("unlz4","lz4 -q -dc",[]),("gray","djpeg -strict -grayscale -dct int -pnm",[]),("factor","factor -h",["-h"])]:
            app=compile_app("x86-64",tag,d)
            report["linked_text"][tag]=text_bytes(app)
            def case(label,src,units,scale,unit):
                row=run_case(d,tag+"/"+label,src,{"original":ref.split(),"rill":[app,*args]})
                row[unit]={k:units*1000/(ms*scale) for k,ms in row["median_ms"].items()}
                report["results"].append(row)
            if tag=="unlz4":
                for label,data in [("runs",b"x"*16777216),("records",rng.randbytes(1024)*16384),("random",rng.randbytes(16777216))]:
                    frame=sp.check_output("lz4 -q -c -BI -BX -B5".split(),input=data)
                    case(label,frame,len(data),2**30,"decoded_GiB_s")
                    assert report["results"][-1]["output"]==sha(data)
            if tag=="gray":
                w,h=1025,1023
                for label,raw in [("flat",b"\x80"*(w*h)),("texture",rng.randbytes(w*h))]:
                    for q in ["50","90","98"]:
                        data=sp.check_output(["cjpeg","-grayscale","-quality",q],input=f"P5\n{w} {h}\n255\n".encode()+raw)
                        case(label+q,data,w*h,10**6,"MP_s")
            if tag=="factor":
                for label,nums in [("small",list(range(100000,110000))),("prime",[18446744073709551557]*1000),
                                   ("power",[3**40,2**63,5**27]*4000),("semiprime",[18446743979220271189,1000036000099,4294967291**2]*3)]:
                    case(label,"".join(f"{n}\n" for n in nums).encode(),len(nums),1,"integers_s")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
