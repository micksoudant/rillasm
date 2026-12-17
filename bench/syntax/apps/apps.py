"""Measure compact control flow and call names on the 1.1 application suite.
Run from the root of the development checkout with Python -B and the native, ARM and SDL tools.
"""
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
from unittest.mock import patch

ROOT=Path.cwd()
BENCH=ROOT/"bench"
sys.path[:0]=[str(ROOT),str(BENCH/"replay"),str(BENCH/"heatmap"),str(BENCH/"rebuild")]
import history
import screen
import study as heat
from agent import dense
from forms import compact, inline
from language import parse
from build import header, assemble, c_source, compiler, FLAGS, TARGET
from history import sha
TARGETS=("x86-64","aarch64")


def heads(text, reverse=False):
    """Fixture-only keyword substitution. Handle bare return, @export, quotes and ?? before ?."""
    tokens=dense.DIALECTS["ascii"][0]
    pairs=list(zip(dense.HEADS,tokens,strict=True))
    out=[]
    for raw,sep in dense.segments(text):
        for word,token in pairs:
            if (sep=="{")==(word=="return"):
                continue
            if reverse:
                if raw==word or raw.startswith(word+" "):
                    raw=token+raw[len(word):].lstrip()
                    break
            elif raw.startswith(token):
                raw=(word+" "+raw[len(token):]).rstrip()
                break
        out.append(raw+sep)
    return "".join(out)


def forms(src):
    tight=compact(src,parse(src))
    yield "authored",src,src
    yield "compact",tight,tight
    yield "inline",inline(tight),inline(tight)
    # A two by two comparison with identical names and identical brace syntax.
    for mode,calls in (("ascii","aliases"),("long","full")):
        code=dense.pack(src,mode)
        named=heads(code)
        recovered=heads(named,True)
        if recovered!=code:
            raise ValueError("control transfer")
        yield "words_"+calls,named,dense.unpack(recovered,mode)
        yield "symbols_"+calls,code,dense.unpack(code,mode)
    for mode,short in [("ascii",True),("han",False),("han",True)]:
        code=dense.pack(src,mode,short)
        yield mode+("_short" if short else ""),code,dense.unpack(code,mode)


def count(programs):
    js="""const tok=require("js-tiktoken"),p=JSON.parse(require("fs").readFileSync(0,"utf8"));
    const out={};for(const k of ["o200k_base","cl100k_base"]){
      const enc=tok.getEncoding(k);out[k]=p.map(s=>enc.encode(s,[],[]).length)}
    console.log(JSON.stringify(out))"""
    rows={}
    texts=[]
    order=[]
    for key,methods in programs.items():
        rows[key]={}
        for m,source in methods.items():
            texts.append(source)
            item=rows[key][m]=dict(hash=sha(source.encode()))
            order.append(item)
    for enc,ns in json.loads(sp.check_output(["node","-e",js],input=json.dumps(texts).encode())).items():
        for item,n in zip(order,ns,strict=True):
            item[enc]=n
    return rows


def game_assembly(funcs, target):
    display=(ROOT/"skills/rillasm/scripts/display.h").read_text()
    c=c_source(funcs,target=target)
    if c.count(display)!=1:
        raise ValueError("display")
    src=c.replace(display,screen.DISPLAY)
    return sp.check_output([compiler(target),*FLAGS,*TARGET[target],"-ffunction-sections",
                            "-fdata-sections","-x","c","-S","-","-o","-"],input=src.encode())


def compare(funcs,game=False):
    result=dict(header=sha(header(funcs).encode()))
    for t in TARGETS:
        if t!="aarch64" or not game:
            asm=assemble(funcs,"auto",t,4)[0]
            result[t]=sha(asm.encode())
        if game:
            result[t+"-stub"]=sha(game_assembly(funcs,t))
    return result


def play(src):
    # Same test-mode scripts and display boundary as bench/guide/testmode.py.
    baseline=json.loads((BENCH/"guide/testmode.json").read_bytes())["expected"]
    keys=bytearray(160)
    keys[12:21]=bytes([4,4,0,0,4,0,2,2,0])
    cases=dict(idle=bytes(160)+b"\x01",live=bytes(keys)+b"\x01",quit=bytes(5)+b"\x05")
    display=screen.DISPLAY.replace("script[next_event] || fflush","(next_event<160 && script[next_event]) || fflush")
    display=display.replace("pending=!(event&1);","if (next_event==161) return 0; pending=!(event&1);")
    display=display.replace("clock_ns+=n;","_Exit(94);")
    stream=screen._stream
    def test(cmd,d,script,expected):
        return stream([*cmd,"--test"],d,script,expected)
    result={}
    with patch.object(screen,"DISPLAY",display),patch.object(screen,"_stream",test):
        for target in TARGETS:
            frames=screen.plays(src,target,ROOT,[(v,None) for v in cases.values()])
            row=dict(zip(cases,frames,strict=True))
            if row!=baseline:
                raise ValueError(target)
            result[target]=row
    return result


def project(d,sources):
    folder=ROOT/"examples/projects/heatmap"
    parts=("main","view")
    originals=[(folder/(k+".rill")).read_text() for k in parts]
    # Dense packing of arbitrary project files is unsupported. Stage the siblings explicitly.
    code=['from view import render;{h=buffer(256);@b:chunks(4096){@x:b{?h[x]<255{h[x]+=1}}}render(h);=0}\n',
          '@export;def render(h:buf){b=buffer(256);@i 256{b[i]=u8(255)-h[i%16*16+i//16]}say("P5\\n16 16\\n255\\n");write(b)}\n']
    modes={"authored":originals,"inline":[inline(s) for s in originals],"ascii":code,
           "words":[heads(s) for s in code],
           "han":[s.replace("@b:","每b:").replace("@x:","每x:").replace("?h[","如h[").replace(";=0",";回0").replace("@i ","每i ") for s in code]}
    result={}
    for mode,files in modes.items():
        expanded=[]
        for part,s in zip(parts,files,strict=True):
            sources.setdefault("heatmap/"+part,{})[mode]=s
            if mode=="words":
                s=dense.unpack(heads(s,True))
            if mode in ("ascii","han"):
                s=dense.unpack(s,mode)
            expanded.append(s)
            (d/(part+".rill")).write_text(s)
        entry=d/"main.rill"
        checks=compare(parse(expanded[0],str(entry)))
        if result.setdefault("common",checks)!=checks:
            raise ValueError(mode)
        row=dict(mode="plain",main=expanded[0],view=expanded[1])
        result[mode]={}
        for target in TARGETS:
            summary=heat.check(row,target=="aarch64")
            if summary["failures"] or summary["passed"]!=34 or summary["assembly"]!=checks[target]:
                raise ValueError((mode,target,summary))
            result[mode][target]=summary["passed"]
    return result


def measure(d):
    os.environ["LC_ALL"]="C"
    os.environ["SDL_VIDEODRIVER"]="dummy"
    history.HOME=d
    result=dict(version=history.run(ROOT/"rill","--version").decode().strip(),assembly={},tests=[])
    if result["version"]!="RillASM 1.1.0":
        raise ValueError("use 1.1")
    sources={}
    demos={}
    for p in sorted((ROOT/"apps").glob("*.rill")):
        name=p.stem
        print(name,file=sys.stderr,flush=True)
        methods=sources[name]={}
        for mode,raw,expanded in forms(p.read_text()):
            methods[mode]=raw
            checks=compare(parse(expanded),name=="skylark")
            if result["assembly"].setdefault(name,checks)!=checks:
                raise ValueError((name,mode))
            if mode=="symbols_aliases":
                demos[name]=expanded
    if len(demos)!=11:
        raise ValueError("application count")
    result["heatmap"]=project(d,sources)
    result["cost"]=count(sources)
    result["totals"]={key:{m:sum(result["cost"][name][m][key] for name in demos)
                           for m in sources["skylark"]} for key in ("o200k_base","cl100k_base")}
    cli=ROOT/"rill"
    for name,s in demos.items():
        (d/(name+".rill")).write_text(s)
    for path,args,data,want in history.cases(False):
        if not path.startswith("apps/"):
            continue
        name=Path(path).name
        for t in TARGETS:
            got=history.run(cli,"run",d/name,"--target",t,"--args",*args,data=data)
            if got!=want:
                raise ValueError((name,t,args))
        result["tests"].append(dict(name=name,args=args,input=sha(data),output=sha(want)))
    if set(Path(i["name"]).stem for i in result["tests"])!=demos.keys()-{"skylark"}:
        raise ValueError("missing test")
    result["game"]=history.game(cli,d/"skylark.rill")
    result["test_mode"]=play(demos["skylark"])
    return result


if __name__=="__main__":
    with patch.dict(dense.DIALECTS,long=(dense.DIALECTS["ascii"][0],dense.CALLS)):
        with tempfile.TemporaryDirectory() as tmp:
            print(json.dumps(measure(Path(tmp)),indent=2))
