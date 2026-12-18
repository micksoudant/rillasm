"""Replay the agent's three-file solution against independent state in Python."""
from functools import partial
from pathlib import Path
import random
import subprocess as sp
import tempfile

base = Path(__file__).resolve().parent
rill = base.parents[1]/"rill"
files = [base/"pilot"/name for name in ("store.ra","schedule.ra","due.ra")]
with tempfile.TemporaryDirectory() as tmp:
    run = partial(sp.run,cwd=tmp)
    run([rill,"app",*files,"--emit","obj","-o","pilot.o","--save-asm","pilot.s",
         "--also-wasm","pilot32.o"],check=True)
    assert (Path(tmp)/"pilot.s").stat().st_size>0
    c = """
    #include <stdio.h>
    extern int due(int);
    extern void ring(int,int,int);
    int main(void){
     int i,t,n,now;
     while(scanf("%d%d%d%d",&i,&t,&n,&now)==4){
      ring(i,t,n);
      printf("%d %d\\n",due(now),due(now));
     }
    }
    """
    run(["gcc","-O2","pilot.o","-x","c","-","-o","check-native"],input=c,text=True,check=True)
    run(["wasm-ld","--no-entry","--export=due","--export=ring","pilot32.o","-o","pilot.wasm"],check=True)
    js="""
    const fs=require('fs'), {due,ring}=new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync("pilot.wasm"))).exports
    for(let line of fs.readFileSync(0,'utf8').trim().split('\\n')){
     const [i,t,n,x]=line.split(" ").map(Number)
     ring(i,t,n);console.log(due(x),due(x))
    }
    """
    r=random.Random(631)
    data=""
    expected=[]
    state=[(0,0)]*5
    for step in range(1000):
        i=step%5
        t=r.randint(-2,10)
        n=r.randint(0,100)
        x=r.randint(-2,10)
        state[i]=(t,n)
        data+=f"{i} {t} {n} {x}\n"
        expected+=[sum(n for t,n in state if 0<t<=x)]*2
    for cmd in (['./check-native'],['node','-e',js]):
        actual=list(map(int,sp.check_output(cmd,text=True,input=data,cwd=tmp).split()))
        assert actual==expected
        print(cmd[0],len(actual),'matched')
