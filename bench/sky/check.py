"""Check linked renderers against 643bb2f, including overlapping background storage."""
import ctypes as C
import hashlib
import json
from run import stages
from pathlib import Path
import random
import subprocess as sp
import tempfile
import hills
import states

here=Path(__file__).resolve().parent
repo=here.parents[1]
old=here/"baseline.rill"
new=repo/"apps/skylark.rill"
size=480*270*4


class Buf(C.Structure):
    _fields_=[("p",C.c_void_p),("n",C.c_uint64)]


def load(src,exe):
    code=sp.check_output([repo/"rill","c",src])
    sp.run(["gcc","-fPIC","-O3","-march=x86-64","-fno-semantic-interposition","-ffp-contract=off",
            "-shared","-x","c","-","-o",exe,"-lSDL3"],input=code,check=True)
    lib=C.CDLL(str(exe))
    lib.rill_scene.argtypes=[Buf,Buf]+[C.c_int64]*2+[C.c_uint64]*4
    lib.rill_hills.argtypes=[Buf,C.c_int64]
    lib.rill_scene.restype=lib.rill_hills.restype=None
    lib.rill_glyph.argtypes=[C.c_uint8]
    lib.rill_glyph.restype=C.c_uint64
    return lib


def compare(d):
    if sp.check_output([repo/"rill","header",old])!=sp.check_output([repo/"rill","header",new]):
        raise ValueError("header mismatch")
    libs=[load(src,d/(str(i)+".so")) for i,src in enumerate((old,new))]
    for x in range(256):
        if libs[0].rill_glyph(x)!=libs[1].rill_glyph(x):
            raise ValueError(("glyph",x))
    rng=random.Random(938)
    initial=rng.randbytes(2*size+64)
    canvas=C.create_string_buffer(initial,len(initial))
    ptr=C.addressof(canvas)
    frame=Buf(ptr+15,size)
    backgrounds=[Buf(ptr+i,size) for i in (size+16,31,15,2)]
    def render(lib,op,args):
        C.memmove(ptr,initial,len(initial))
        C.memset(frame.p,i&255,size)
        getattr(lib,op)(*args)
        if canvas.raw[:15]!=initial[:15] or canvas.raw[size+15:]!=initial[size+15:]:
            raise ValueError(("outside frame",op,i))
        return canvas.raw
    ts=[*range(-120,400),151864,151860,149948,*[rng.randrange(0,2**62) for _ in range(500)]]
    for i,t in enumerate(ts):
        state=[frame,backgrounds[i%4],t,rng.randrange(42,222),rng.randrange(100000),
               rng.randrange(100000),rng.randrange(4),rng.randrange(4)]
        for op,args in [("rill_hills",[frame,t]),("rill_scene",state)]:
            if render(libs[0],op,args)!=render(libs[1],op,args):
                raise ValueError((op,i,t))
    return dict(glyphs=256,hills=len(ts),scene=len(ts))


def rendered(d):
    digest="1e6a0e0e1912728c2d81d43dc4e0f97262587124bb02bfbed7850dde97725d6c"
    for key,s in stages().items():
        if s.count("print(ticks()-start)")!=1:
            raise ValueError("bench instrumentation drift")
        p=d/(key+".rill")
        p.write_text(s.replace("print(ticks()-start)","write(f)"))
        h=hashlib.sha256()
        total=0
        with sp.Popen([repo/"rill","run",p,"--args","--bench"],stdout=sp.PIPE) as app:
            for chunk in iter(lambda:app.stdout.read(1024**2),b""):
                h.update(chunk)
                total+=len(chunk)
            if app.wait() or total!=1200*size or digest!=h.hexdigest():
                raise ValueError((key,total,h.hexdigest()))
    return dict(frames=1200,bytes=1200*size,sha256=digest)


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        report=compare(Path(tmp))
        report["bench"]=rendered(Path(tmp))
    report["terrain"]=hills.run(new)
    report["states"]={key:states.run(src,t) for key,src,t in
                      [("baseline",old,"x86-64"),("x86-64",new,"x86-64"),("aarch64",new,"aarch64")]}
    print(json.dumps(report,indent=2))
