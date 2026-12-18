"""Private, opt-in build receipts. Never load code or filenames from a receipt."""
import hashlib
import json
import os
import shutil
import subprocess

from cli import VERSION
from core import Error

MAGIC = "RillASM object v1 "


def digest(path):
    h = hashlib.sha256()
    with open(path,"rb") as f:
        for chunk in iter(lambda: f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()


def identity(program):
    path = shutil.which(program)
    if not path:
        raise Error("E_TOOLCHAIN",f"Cannot locate {program}.")
    path = os.path.realpath(path)
    st = os.stat(path)
    return path,st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns


def key(cmd,target,pair,code,preprocessed):
    tools = [identity(cmd[0])]
    if target!="wasm32":
        for tool in ("cc1","as"):
            p = subprocess.run([cmd[0],"-print-prog-name="+tool],
                               text=True,capture_output=True)
            if p.returncode:
                raise Error("E_TOOLCHAIN",f"Cannot identify {tool}.")
            tools.append(identity(p.stdout.strip()))
    # Include the effective header contents. Hash environment values in memory only.
    env = {k:v for k,v in os.environ.items() if k not in ("_","SHLVL","OLDPWD")}
    args = [VERSION,cmd,target,pair,tools,os.getcwd(),env]
    h = hashlib.sha256(json.dumps(args,sort_keys=True).encode())
    for source in (code,preprocessed):
        h.update(b"\0")
        h.update(source.encode())
    return h.hexdigest()


def record(key,files):
    return MAGIC + " ".join([key,*map(digest,files)]) + "\n"


def matches(path,key,files):
    if not os.path.exists(path):
        return False
    with open(path,"rb") as f:
        data = f.read(512)
    if not data.startswith(MAGIC.encode()):
        raise Error("E_PATH","Refusing to overwrite an unrelated file as a reuse receipt.")
    return (data.startswith((MAGIC+key+" ").encode()) and
            all(os.path.isfile(p) for p in files) and data==record(key,files).encode())
