"""Far-to-near terrain oracle, independent of visible spans."""
from pathlib import Path
import ctypes as c
import random
import subprocess as sp
import sys
import tempfile
W,H=480,270
N=W*H*4

def div(t,n):
    return abs(t)//n if t>=0 else -(abs(t)//n)

def wave(i,n):
    return min(i%(2*n), -i%(2*n))

def shade(t,seed):
    data=bytearray(seed)
    def rect(x,y,w,h,color):
        lo=max(0,x)
        span=min(x+w,W)-lo
        if span<=0:return
        pixels=color.to_bytes(4,"little")*span
        for row in range(max(y,0),min(y+h,H)):
            p=4*(W*row+lo)
            data[p:p+len(pixels)]=pixels
    for k,color in enumerate([0xff91447a,0xff562f68,0xff302252]):
        heights=[]
        for x in range(W+1):
            p=x+div(t,[14,9,4][k])
            heights.append(132+25*k+sum(wave(p+o,n)//scale for o,n,scale in
                           ((73*k,96,2),(28*k,47,3),(30,17,3),(39*k,7,3))))
        for x in range(W):
            y=heights[x]
            rect(x,y,1,H-y,color)
            if k!=2 and heights[x+1]>y:
                rect(x,y,1,3,[0xffbf5d7e,0xff72386e][k])
    ink=0xff191632
    for i in range(65):
        p=i+div(t,16)
        x=8*i-(div(t,2)-8*div(t,16))
        y=238+wave(2*p,16)
        h=8+wave(41*p,17)+wave(17*p,13)
        rect(x-4,y,8,40,ink)
        rect(x-1,y-h,2,h+2,ink)
        for j,r in enumerate((3,5,7)):
            for b in range(r):
                rect(x-b,y-h+j*h//4+2*b,1+2*b,2,ink)
    return data

class Buf(c.Structure):
    _fields_=[('ptr',c.c_void_p),('n',c.c_uint64)]

def run(path):
    code=sp.check_output([Path(__file__).resolve().parents[2]/"rill","c",path])
    with tempfile.TemporaryDirectory() as d:
        exe=Path(d)/'game.so'
        sp.run(["gcc","-O3","-shared","-fPIC","-Dmain=hidden_main","-x","c","-","-o",exe,"-lSDL3"],input=code,check=True)
        lib=c.CDLL(str(exe))
        fn=lib.rill_hills
        fn.argtypes=[Buf,c.c_int64]
        fn.restype=None
        rng=random.Random(6328)
        cases=[-120,-118,-117,-81,-32,-17,-16,-15,-9,-8,-7,-4,-1,0,1,2,3,7,8,9,10,14,15,16,17,27,48,160,161,718,2398,151864,151860,149948]+[rng.randint(0,20000000) for _ in range(17)]
        for t in cases:
            seed=rng.randbytes(N)
            arr=c.create_string_buffer(seed,N)
            fn(Buf(c.addressof(arr),N),t)
            expect=shade(t,seed)
            if arr.raw!=expect:
                i=next(i for i,(a,b) in enumerate(zip(arr.raw,expect)) if a!=b)
                raise ValueError((t,i//4%W,i//4//W))
        return len(cases)
if __name__=='__main__': print(run(sys.argv[1]),'terrain checks passed')
