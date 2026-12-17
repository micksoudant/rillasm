"""Final independent edit family. Import the frozen harness in a new process."""
import json
from pathlib import Path
import random
import sys
import shlex
import itertools

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"edits"))
import run as edit
from run import native, trial, digest, MASK
from kernels import decode, build

CASES=[
 ("quota","xyk",0,"When x exceeds k and y is zero, contribute k. Otherwise keep original behavior.",
  "x-k if x>k else y","(k if y==0 else x-k) if x>k else y"),
 ("delta","yx",1,"Clamp the absolute difference at 255.",
  "y-x if x<y else x-y","(y-x if y-x<255 else 255) if x<y else (x-y if x-y<255 else 255)"),
 ("swap","xk",1,"Rotate right by k instead of left.",
  "x<<k|x>>(32-k)","x>>k|x<<(32-k)"),
 ("flag","yxk",0,"Count only those matches with x different from y.",
  "(x^y)<k","((x^y)<k)&(x!=y)"),
 ("spill","xyk",1,"If adding x and y would overflow, use k regardless of the old condition.",
  "x+y if x<k else y","k if x+y<x else (x+y if x<k else y)"),
 ("low","yxk",1,"Replace the low byte with the low byte of y instead of k.",
  "x&4294967040|k&255","x&4294967040|y&255"),
 ("blend","xyk",1,"Exchange the two branch results without changing the threshold.",
  "x*3+y if x>k else y*5-x","y*5-x if x>k else x*3+y")]
TERNARY={"quota":"x>k?x-k:y","delta":"x<y?y-x:x-y","spill":"x<k?x+y:y","blend":"x>k?x*3+y:y*5-x"}


def oracle(name,x,y,k):
    if name=="quota": return y if k>=x else (x-k if y else k)
    if name=="delta": return min(255,abs(y-x))
    if name=="swap":
        n=k%32
        return (x//2**n)+(x%2**n)*2**(32-n)
    if name=="flag": return int(0<(x^y)<k)
    if name=="spill": return k if x+y>MASK else y+x*int(x<k)
    if name=="low": return (x//256)*256+y%256
    if name=="blend": return ((5*y-x) if k<x else (3*x+y))&MASK
    raise ValueError(name)


keys=list(itertools.product(trial.MODELS,edit.NAMES,range(3)))
random.Random(99013).shuffle(keys)
SLOTS={str(i):dict(model=m,mode=t,block=b) for i,(m,t,b) in enumerate(keys,131)}
# Keep every original implementation immutable. Bind the new task set for this process.
edit.CASES,edit.TERNARY,edit.SLOTS=CASES,TERNARY,SLOTS
native.A=[(*r[:4],r[5]) for r in CASES]
native.value=oracle
old_packet=edit.packet
old_feedback=edit.feedback
trial.INTRO="Read only work/decision/run/{}/card. Follow it. Its ./put is authorized for this local test. No other access or delegation."
RULE="Every select condition must be one comparison, never a bare number, variable or bit mask."


def packet(item):
    parts=old_packet(item)
    parts["guide"]+=RULE+"\n"
    return parts


def feedback(item,text):
    reply=old_feedback(item,text)
    if "syntax" in reply:
        for i,s in zip(trial.order(item["block"]),edit.material(item,text).splitlines()):
            try:
                decode(edit.mode(item),native.A[i],s)
            except build.Error as e:
                if "Invalid kernel operand" in str(e):
                    return reply.rstrip()+" "+RULE+"\n"
            except (ValueError,SyntaxError,KeyError,IndexError,RecursionError):
                pass
    return reply


edit.packet,edit.feedback=packet,feedback


def freeze():
    data=edit.freeze()
    data["files"]={"../edits/"+k:v for k,v in data["files"].items()}
    data["files"]["study.py"]=digest(Path(__file__).read_text())
    for k,item in SLOTS.items():
        lines=[]
        for i in trial.order(item["block"]):
            s=trial.line(edit.mode(item),native.A[i])
            if i==0:
                s=s.replace("y 0 ==","y").replace("(y==0)","y")
            lines.append(s if item["mode"]=="full" else s[len(edit.head(CASES[i])):])
        assert RULE in feedback(item,"v7\n"+"\n".join(lines))
    return data


def prepare(root):
    for k,item in SLOTS.items():
        d=root/k
        d.mkdir()
        (d/"card").write_text("".join(packet(item).values()))
        script=d/"put"
        script.write_text("#!/bin/sh\nexec python3 -B "+shlex.quote(str(HERE/"study.py"))+" put "+k+"\n")
        script.chmod(0o700)


if __name__=="__main__":
    cmd,*args=sys.argv[1:]
    if cmd=="prepare": prepare(Path(args[0]))
    elif cmd=="put": edit.submit(args[0])
    elif cmd=="freeze": print(json.dumps(freeze(),indent=2))
    else:
        edit.HERE=HERE
        actions={"collect":lambda:edit.collect(Path(args[0])),"replay":edit.collect,"metrics":edit.metrics}
        print(json.dumps(actions[cmd](),indent=2,allow_nan=False))
