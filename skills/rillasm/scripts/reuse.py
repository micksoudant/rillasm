"""Opt-in local assembly cache. Always parse, type check, preprocess and relink."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile
from language import Error


def fingerprint(cc, flags, target, source, sources, preprocessed=None):
    key=hashlib.sha256()
    def add(data):
        if isinstance(data,str):
            data=data.encode()
        key.update(len(data).to_bytes(8,"big"))
        key.update(data)
    for item in (target,*flags,source,*sources):
        add(item)
    root=Path(__file__).parent
    for p in sorted([*root.glob("*.py"),*root.glob("*.h")]):
        add(p.name)
        add(p.read_bytes())
    # Capture actual header contents, target-specific options and driver version.
    args=["-E" if f=="-S" else f for f in flags]
    result=subprocess.run([cc,"-v",*args],input=source.encode(),capture_output=True)
    if result.returncode:
        raise Error(None,"E_GCC",result.stderr.decode(errors="replace"))
    if preprocessed is not None:
        preprocessed.append(result.stdout)
    add(result.stdout)
    add(result.stderr)
    programs=[Path(shutil.which(cc))]
    for line in result.stderr.decode(errors="replace").splitlines():
        if line.startswith(" ") and " -E " in line:
            programs.append(Path(line.strip().split(" -E ",1)[0]))
    if len(programs)!=2 or not programs[1].is_file():
        return None
    for p in programs:
        st=p.stat()
        add(str((p.resolve(),st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)))
    return key.hexdigest()


def assembly(cache,cc,flags,target,source,sources,compile_fn):
    if not shutil.which(cc):
        return compile_fn()
    folder=Path(cache["dir"])
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    if folder.is_symlink() or folder.stat().st_mode & 0o022:
        raise Error(None,"E_CACHE","Use a private cache directory.")
    preprocessed=[]
    key=fingerprint(cc,flags,target,source,sources,preprocessed)
    if not key:
        cache["status"]="bypass"
        return compile_fn()
    entry=folder/(key+".asm")
    if entry.is_file() and not entry.is_symlink():
        digest,_,data=entry.read_bytes().partition(b"\n")
        if digest==hashlib.sha256(data).hexdigest().encode():
            cache["status"]="hit"
            return data.decode()
    # Compile the exact preprocessed input just fingerprinted, once.
    args=flags.copy()
    args[args.index("-x")+1]="cpp-output"
    p=subprocess.run([cc,*args],input=preprocessed[0],capture_output=True)
    if p.returncode:
        raise Error(None,"E_GCC",p.stderr.decode(errors="replace"))
    code=p.stdout.decode()
    data=code.encode()
    with tempfile.NamedTemporaryFile(dir=folder,delete=False) as tmp:
        tmp.write(hashlib.sha256(data).hexdigest().encode()+b"\n"+data)
    Path(tmp.name).replace(entry)
    cache["status"]="miss"
    return code
