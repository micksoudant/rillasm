"""Execute archived sources and installed demos via the extracted release toolchain."""
import base64
import collections
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import subprocess as sp
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ROUTES=("x86-64","portable","dispatch","aarch64","native","avx2")
HOME=None


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(*cmd,data=b"",status=0):
    p=sp.run(cmd,input=data,capture_output=True,timeout=60,cwd=HOME)
    if p.returncode!=status:
        raise ValueError((cmd,p.returncode,p.stderr[:512]))
    return p.stdout


def runner(target):
    return [shutil.which("qemu-aarch64-static") or "qemu-aarch64"] if target=="aarch64" else []


def link(target,*inputs):
    flags=["aarch64-linux-gnu-gcc","-static"] if target=="aarch64" else ["gcc"]
    run(*flags,"-std=c11","-O2","-I.",*inputs,"-o","out")
    return run(*runner(target),"./out")


def cases(projects):
    rng=random.Random(310003)
    data=bytes(range(256))*513+b"\nabc\x00tail"
    lines=(str(data.count(b"\n"))+"\n").encode()
    for name in ("lines","scan"):
        yield f"examples/{name}.rill",[],data,lines
    yield "examples/demo.rill",[],b"",b"884\n12\n"
    yield "apps/base64.rill",["-w0"],data,base64.b64encode(data)
    yield "apps/base64.rill",["-d"],base64.b64encode(data),data
    text=b"no comma\nfoo,a,b\nabc,abc,abc\0\n"*12345+b"abc"
    for name,opts,reference,src in [
        ("wc",[],["wc","-lwc"],text),
        ("grep",["abc"],["grep","-aFc","abc"],text),
        ("cut",["-d,","-f2-"],["cut","-d,","-f2-"],text),
        ("factor",[],["factor"],b"0 1 36 99991 4294967291 18446744073709551615\n")]:
        yield f"apps/{name}.rill",opts,src,run(*reference,data=src)
    raw=rng.randbytes(65537)+b"sample"*22222
    yield "apps/unlz4.rill",[],run("lz4","-q","-c","-BI","-B4",data=raw),raw
    jpeg=run("cjpeg","-quality","83","-grayscale",data=b"P5\n31 19\n255\n"+rng.randbytes(31*19))
    yield "apps/gray.rill",[],jpeg,run("djpeg","-strict","-grayscale","-dct","int","-pnm",data=jpeg)
    for folder in (["apps","examples/projects"] if projects else ["apps"]):
        src=b"P6\n# rgb\n33 35\n255\n"+rng.randbytes(33*35*3)
        yield folder+"/transpose.rill",[],src,run("pamflip","-transpose",data=src)
        src=b"P4\n35 19\n"+rng.randbytes(5*19)
        yield folder+"/life.rill",[],src,run("pbmlife",data=src)
        src="Z;1.0\nA;-1.0\nZ;1.1\nÅ;-3.4\nA;-1.1".encode()
        yield folder+"/weather.rill",[],src,"{A=-1.1/-1.0/-1.0, Z=1.0/1.1/1.1, Å=-3.4/-3.4/-3.4}\n".encode()
    if projects:
        yield "examples/projects/rollup/main.rill",[],data,lines
        pixels=rng.randbytes(4095)+b"\x7f"*400
        counts=collections.Counter(pixels)
        out=b"P5\n16 16\n255\n"+bytes(max(0,255-counts[x*16+y]) for y in range(16) for x in range(16))
        yield "examples/projects/heatmap/main.rill",[],pixels,out


def libraries(cli,folder):
    rows={}
    for name in ("filters","kernels"):
        run(cli,"header",folder/"examples"/(name+".rill"),"-o",name+".h")
    for route in [*ROUTES,"direct-1","direct-2","direct-4","direct-8","gcc-avx2"]:
        direct=route.startswith("direct-")
        target=route if route in ROUTES else "avx2"
        row={}
        for name in ("filters","kernels"):
            mode="direct" if direct and name=="kernels" else "gcc" if route=="gcc-avx2" else "auto"
            asm=run(cli,"asm",folder/"examples"/(name+".rill"),"--target",target,
                    "--backend",mode,"--unroll",route[-1] if direct else "4")
            if mode=="direct" and b"vpmulld" not in asm:
                raise ValueError("missing direct vector path")
            (HOME/(name+".s")).write_bytes(asm)
            row[name]=sha(asm)
        if link(target,HERE/"caller.c","filters.s","kernels.s")!=b"ok\n":
            raise ValueError(route)
        rows[route]=row
    return rows


def game(cli,path):
    run(cli,"build",path,"-o","game")
    run("./game","--test")
    result={"sdl_dummy":"passed"}
    for name,want in (("snapshot","8d4b34557bcf542c493ce622a9292dd6fd8ecbf3ceeebe645060c796b79cd479"),
                      ("video","afde50d4ff04b858fdb97b03d64177b74f11a364e545a4a1487811f5353dfc3d")):
        with (HOME/"frames").open("wb") as fd:
            sp.run(["./game","--"+name],stdout=fd,cwd=HOME,check=True,timeout=60)
        digest=hashlib.sha256()
        with (HOME/"frames").open("rb") as fd:
            for chunk in iter(lambda:fd.read(1048576),b""):
                digest.update(chunk)
        if digest.hexdigest()!=want:
            raise ValueError((path,name,digest.hexdigest()))
        result[name]=want
    sys.path.insert(0,str(HERE.parent/"rebuild"))
    import screen
    for target in ("x86-64","aarch64"):
        result[target]=screen.play(path.read_text(),target,cli.parent)
    return result


def exercise(package,folder,revision):
    cli=package/"rill"
    paths={p.relative_to(folder).as_posix():sha(p.read_bytes()) for base in ("apps","examples")
           for p in sorted((folder/base).rglob("*.rill"))}
    projects="examples/projects/pnm.rill" in paths
    rows=[]
    for name,args,data,expected in cases(projects):
        row={"name":name,"args":args,"input":sha(data),"output":sha(expected),"passed":[]}
        for target in ROUTES:
            got=run(cli,"run",folder/name,"--target",target,"--args",*args,data=data)
            if got!=expected:
                raise ValueError((revision,name,target,got[:60],expected[:60]))
            row["passed"].append(target)
        rows.append(row)
    libs=libraries(cli,folder)
    graphics=game(cli,folder/"apps/skylark.rill")
    exercised={r["name"] for r in rows}|{"examples/kernels.rill","examples/filters.rill","apps/skylark.rill"}
    if projects:
        exercised.update(("examples/projects/pnm.rill","examples/projects/heatmap/view.rill",
                          "examples/projects/rollup/lines.rill"))
    abi_routes=[]
    if "examples/abi/library.rill" in paths:
        abi=folder/"examples/abi"
        run(cli,"header",abi/"library.rill","-o","library.h")
        for t in ROUTES:
            run(cli,"asm",abi/"library.rill","--target",t,"-o","library.s")
            if link(t,abi/"caller.c","library.s"):
                raise ValueError(t)
            abi_routes.append(t)
        exercised.add("examples/abi/library.rill")
    if set(paths)!=exercised:
        raise ValueError(set(paths)^exercised)
    return dict(revision=revision,sources=paths,cases=rows,libraries=libs,game=graphics,abi=abi_routes)


def main(package):
    global HOME
    os.environ["LC_ALL"]="C"
    os.environ["SDL_VIDEODRIVER"]="dummy"
    os.environ.pop("POSIXLY_CORRECT",None)
    with tempfile.TemporaryDirectory() as tmp:
        HOME=Path(tmp)
        os.environ["HOME"]=tmp
        report={"compiler":run(package/"rill","--version").decode().strip(),"runs":[]}
        for ref in ("c52d113","232c2d0","installed"):
            print(ref,file=sys.stderr,flush=True)
            if ref=="installed":
                folder=package
                revision=json.loads((package/"MANIFEST.json").read_bytes())["commit"]
            else:
                folder=HOME/ref
                folder.mkdir()
                revision=run("git","-C",ROOT,"rev-parse",ref).decode().strip()
                run("tar","xf","-","-C",folder,data=run("git","-C",ROOT,"archive",revision,"apps","examples"))
            report["runs"].append(exercise(package,folder,revision))
        return report


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]).resolve()),indent=2))
