"""Run from a freshly unpacked trusted RillASM distribution, without Git or a checkout."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess as sp
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def require(ok, label):
    if not ok:
        raise ValueError(label)


def inspect():
    manifest = json.loads((ROOT/"MANIFEST.json").read_bytes())
    files = manifest["files"]
    require(manifest["schema"] == 1, "manifest schema")
    paths = {}
    for p in ROOT.rglob("*"):
        require(not p.is_symlink(), p)
        if p.is_dir():
            continue
        require(p.is_file(), p)
        name = p.relative_to(ROOT).as_posix()
        require(bool(p.stat().st_mode & stat.S_IXUSR) == (name == "rill"), name+" mode")
        if name != "MANIFEST.json":
            paths[name] = hashlib.sha256(p.read_bytes()).hexdigest()
    require(files == paths, "payload digest or membership mismatch")
    return manifest


def run(tmp, targets):
    manifest = inspect()
    cmd = ROOT/"rill"
    skill = ROOT/"skills/rillasm/scripts/rill.py"
    env = {"HOME":str(tmp), "LC_ALL":"C", "PATH":os.environ["PATH"], "TMPDIR":str(tmp)}
    # Cross-linking with Zig can need an external library directory and build caches.
    for key in ("LD_LIBRARY_PATH", "ZIG_GLOBAL_CACHE_DIR", "ZIG_LOCAL_CACHE_DIR"):
        if key in os.environ:
            env[key] = os.environ[key]

    def invoke(*args, expected=0, data=b""):
        p = sp.run(args, cwd=tmp, env=env, input=data, capture_output=True, timeout=300)
        require(p.returncode == expected, (args, p.returncode, p.stderr[:512]))
        return p.stderr if expected else p.stdout

    launcher = tmp/"bin with spaces"/"rill"
    launcher.parent.mkdir()
    launcher.symlink_to(cmd)
    env["PATH"] = str(launcher.parent)+os.pathsep+env["PATH"]
    version = "RillASM "+manifest["version"]
    for prefix in (["rill"], [sys.executable, "-E", "-S", "-B", skill]):
        require(invoke(*prefix, "--version").decode().strip() == version, "version")
    app = tmp/"new project"
    shutil.copytree(ROOT/"examples/projects/rollup", app)
    source = app/"main.rill"
    correct = source.read_bytes()
    source.write_bytes(correct.replace(b"add(b)", b"add(b,10)"))
    error = json.loads(invoke("rill", "check", app, "--json", expected=1))["error"]
    require(error["code"] == "E_ARITY" and Path(error["file"]) == source, error)
    symbol = json.loads(invoke(sys.executable, "-E", "-S", "-B", skill, "symbols", app,
                               "--name", "add"))["symbols"]["lines.add"]
    require(symbol["args"] == {"b":"buf"} and symbol["order"] == ["b"] and symbol["returns"] == "u64" and
            Path(symbol["file"]) == app/"lines.rill", "imported signature")
    require(invoke("rill", "ref", "start") == (ROOT/"skills/rillasm/SHORT.md").read_bytes(), "short profile")
    require(b"R(1)" in invoke("rill", "ref", "repair"), "repair guidance")
    signature = b"lines.add(b:buf)->u64"
    require(signature in invoke("rill", "symbols", app, "-q", "--name", "add"), "short lookup")
    require(b"E_ARITY positional "+signature in invoke("rill", "check", app, "-q", expected=1), "short error")
    revision = invoke("rill", "edit", app).splitlines()[0].decode()
    patch = b'[["add(b,10)","add(b)"]]'
    invoke("rill", "edit", app, "--apply", revision, data=patch)
    stale = invoke("rill", "edit", app, "--apply", revision, "--json", data=patch, expected=1)
    require(json.loads(stale)["error"]["code"] == "E_EDIT" and source.read_bytes() == correct, "guarded edit")
    require(invoke("rill", "test", app, "-q") == b"ok 3\n", "short tests")
    lines = ROOT/"examples/lines.rill"
    compact = invoke("rill", "compact", lines, "-q")
    require(invoke("rill", "asm", "-", data=compact) == invoke("rill", "asm", lines), "compact assembly")
    require(json.loads(invoke("rill", "test", app, "--json"))["passed"] == 3, "project repair")
    imported = app/"lines.rill"
    statuses = []
    for output in (b"2\n", b"2\n", b"1\n"):
        if len(statuses) == 2:
            imported.write_bytes(imported.read_bytes().replace(b"count(b,10)", b"count(b,65)"))
        result = json.loads(invoke("rill", "build", app, "-o", "out", "--cache", "cache", "--json"))
        statuses.append(result["cache"])
        require(invoke("./out", data=b"A\nB\n") == output, "imported body change")
    # GCC drivers that cannot be fingerprinted intentionally bypass the cache.
    require(statuses in (["miss", "hit", "miss"], ["bypass"]*3), statuses)
    kernels = ROOT/"examples/kernels.rill"
    require(invoke("rill", "header", kernels) == kernels.with_suffix(".h").read_bytes(), "C header")
    matrix = json.loads(invoke(sys.executable, "-E", "-S", "-B", ROOT/"tools/conformance.py", *targets))
    require(matrix["version"] == version, "matrix version")
    require(inspect() == manifest, "package modified")
    return dict(commit=manifest["commit"], files=len(manifest["files"]), diagnostic=error["code"],
                symbol="lines.add", project_tests=3, cache=statuses, matrix=matrix)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="rill install ") as folder:
        print(json.dumps(run(Path(folder), sys.argv[1:]), indent=2))
