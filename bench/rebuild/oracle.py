"""Generate expected frames independently of the compiler and original game."""
import hashlib
import json
from pathlib import Path
import random
import sys
import raster
import screen

def sha(data):
    return hashlib.sha256(data).hexdigest()

def scripts():
    yield screen.SCRIPT
    for a,b,c in [(1,24,59),(4,26,54),(1,35,48),(5,38,41)]:
        yield bytes([2]*a+[0]*b+[2]*c+[1])

def flights(script):
    phase=t=v=score=best=old=0
    y=1920
    lives=3
    for key in script:
        if key&1: return
        thrust, pause = bool(key&2), bool(key&4)
        if pause and not old&4 and phase in (1,3):
            phase=4-phase
        if thrust and not old&2 and phase in (0,2):
            phase,t,y,v,score,lives=1,-120,1920,0,0,3
        old=key
        if phase==0:
            t+=1
            y=(120+raster.wave(t,36))*16
        elif phase==1:
            v=max(-32,min(36,v+(-3 if thrust else 2)))
            pos=y+v
            y=max(672,min(3536,pos))
            if y!=pos: v=0
            t+=2
            gate,offset=divmod(t-48,160)
            if gate>=0 and offset==0:
                if abs(y//16-center(gate))<24:
                    score+=1
                    best=max(score,best)
                else:
                    lives-=1
                    if lives==0: phase=2
        yield [t,y//16,score,best,lives,phase]

def center(i):
    return 74+raster.wave(73*i+29,97)

def autoplay(bench):
    for frame in range(1200 if bench else 360):
        t=frame*2
        i=(t+111)//160
        d=t+112-160*i
        y=(center(i-1)*(160-d)+center(i)*d)//160
        mode=int(bench or frame>75)
        yield [t,y,i*mode,i*mode,3,mode]

def digest(states):
    h=hashlib.sha256()
    for state in states: h.update(raster.frame(*state))
    return h.hexdigest()

def cases():
    rng=random.Random(2749)
    for i,t in enumerate([-120,-118,-3,0,48,161,151864,1000000]+[rng.randint(-120,1000000) for _ in range(56)]):
        yield [t,rng.randint(42,221),10001+i,999999,i%4,(i//4)%4]

def oracle():
    runs=[]
    for script in scripts():
        seq=list(flights(script))
        runs.append(dict(keys=sha(script),frames=len(seq),last=seq[-1],sha256=digest(seq)))
    extra=list(cases())
    info=dict(snapshot=sha(raster.frame(161,134,0,0,3,0)),sky=sha(raster.sky().tobytes()),
              video=digest(autoplay(False)),bench=digest(autoplay(True)),cases=extra,
              scenes=digest(extra),runs=runs)
    if sys.byteorder!="little" or (info["snapshot"],info["video"],info["bench"],runs[0]["sha256"])!=(
        "8d4b34557bcf542c493ce622a9292dd6fd8ecbf3ceeebe645060c796b79cd479",
        "afde50d4ff04b858fdb97b03d64177b74f11a364e545a4a1487811f5353dfc3d",
        "1e6a0e0e1912728c2d81d43dc4e0f97262587124bb02bfbed7850dde97725d6c",screen.DIGEST):
        raise ValueError("fixed references differ")
    return info

if __name__=="__main__":
    print(json.dumps(oracle(),indent=2))
