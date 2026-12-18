"""Fresh Linux x86-64 byte stream tasks. Keep the executable oracle outside the author directory."""
from pathlib import Path
import subprocess as sp
import sys
import tempfile

TARGET = {"levels":37,"mid":128}
SIZES = (0,1,2,7,15,16,17,31,32,33,255,256,257,65535,65536,65537,131091)


def check(rill,task,source):
    k = TARGET.get(task)
    with tempfile.TemporaryDirectory() as d:
        result = sp.run([rill,"build","-","-o","run","--json"],input=source,
                        text=True,cwd=d,capture_output=True,timeout=20)
        if result.returncode:
            return (result.stderr or result.stdout).strip()[:450]
        data = bytes((i*73+19)%256 for i in range(max(SIZES)))
        for n in SIZES:
            if task=="clip":
                expected = bytes(max(0,x-50) for x in data[:n])
            elif task=="power":
                expected = f"{sum(x*x for x in data[:n] if x>187)}\n".encode()
            else:
                expected = f"{sum(abs(x-k) for x in data[:n])}\n".encode()
            got = sp.check_output(["./run"],cwd=d,input=data[:n],timeout=5)
            if got!=expected:
                return f"Length {n} expected {expected[:24]} got {got[:24]!r}"
    return "PASS"


if __name__=="__main__":
    print(check(Path(sys.argv[1]).resolve(),sys.argv[2],sys.stdin.read()))
