"""Feed script into the game's unmodified input branch. Run from repo root."""
from pathlib import Path
import subprocess as sp
import tempfile
import hashlib
import sys

ROOT=Path(__file__).resolve().parents[2]

def keys():
    yield from [0]*76 + [4,4,0]   # title and ignored pause
    for i in range(84):
        if i==10:
            yield from [4,4,0,2,2,0]  # held pause, release, masked thrust
            yield 4|(2 if i%5<2 else 0)
        else:
            yield 2 if i%5<2 else 0  # one hit
    yield from [0]*245   # three misses then frozen game over
    yield from [2]*251   # restart, hold thrust through next loss
    yield from [0,2,0,4,0,4,0]
    yield 1

def wave(x,half):
    return half-abs(x%(2*half)-half)

def states():
    phase=t=v=points=best=old=0
    y=1920
    lives=3
    for k in keys():
        if k&1: return
        thrust, pause = bool(k&2), bool(k&4)
        if pause and not old&4 and phase in (1,3):
            phase=4-phase
        if thrust and not old&2 and phase in (0,2):
            phase,t,y,v,points,lives=1,-120,1920,0,0,3
        old=k
        if phase==0:
            t+=1
            y=(120+wave(t,36))*16
        elif phase==1:
            v=max(-32,min(36,v+(-3 if thrust else 2)))
            pos=y+v
            y=max(672,min(3536,pos))
            if y!=pos: v=0
            t+=2
            gate,offset=divmod(t-48,160)
            if gate>=0 and offset==0:
                target=74+wave(73*gate+29,97)
                if abs(y//16-target)<24:
                    points+=1
                    best=max(points,best)
                else:
                    lives-=1
                    if lives==0: phase=2
        yield phase,t,y,v,points,best,lives

def patch(s):
    changes=[
      ('window("Skylark",W,H,2)','mode=0'),
      ('key = keys()', 'code:u32=read_byte()\n            key=u64(code)'),
      ('ticks()','u64(0)'),
      ('waitns(due-now)','due=now'),
      ('present(f)', 'emit(mode," ",t," ",y," ",speed," ",points," ",best," ",lives,"\\n")\n            write(f)')
    ]
    for old,new in changes:
        if old not in s: raise ValueError(old)
        s=s.replace(old,new)
    return s

def run(path,target='x86-64'):
    history=list(states())
    script=bytes(keys())
    digest=hashlib.sha256()
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"test.rill"
        p.write_text(patch(Path(path).read_text()))
        with sp.Popen([ROOT/"rill","run",p,"--target",target],stdin=sp.PIPE,stdout=sp.PIPE) as app:
            app.stdin.write(script)
            app.stdin.close()
            for i,expected in enumerate(history):
                raw=app.stdout.readline()
                got=tuple(map(int,raw.split()))
                if got!=expected: raise ValueError((i,expected,got))
                frame=app.stdout.read(480*270*4)
                if len(frame)!=480*270*4: raise ValueError("short frame")
                digest.update(frame)
            if app.stdout.read(1) or app.wait()!=0:
                raise ValueError("unexpected extra frames or failure")
    if digest.hexdigest()!="29630e9f9d499e71682356a7c0a0edf642f018299307901643b66e80a84c2e7c":
        raise ValueError(("gameplay raster drift",digest.hexdigest()))
    return dict(frames=len(history),modes=sorted(set(row[0] for row in history)),
                best=max(row[5] for row in history),sha256=digest.hexdigest())
if __name__=="__main__":
    print(run(*sys.argv[1:]))
