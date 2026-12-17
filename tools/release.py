"""Reproduce the reviewed source distribution from committed Git blobs."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import posixpath
import re
import subprocess as sp
import tarfile

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return sp.check_output(["git", "--no-replace-objects", *args], cwd=ROOT)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def package(revision):
    commit = git("rev-parse", "--verify", "--end-of-options", revision+"^{commit}").decode().strip()
    tree = {}
    for entry in git("ls-tree", "-r", "-z", commit).split(b"\0"):
        if entry:
            info, path = entry.split(b"\t", 1)
            mode, kind, oid = info.decode().split()
            tree[path.decode("utf-8")] = (mode, kind, oid)

    def blob(path):
        mode, kind, oid = tree[path]
        if kind != "blob" or mode != ("100755" if path == "rill" else "100644"):
            raise ValueError(f"Unexpected type or mode for {path}")
        return git("cat-file", "blob", oid)

    payload = {}
    for path in blob("tools/release.files").decode("ascii").splitlines():
        if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_./-]*", path) or any(
                p in ("", ".", "..") for p in path.split("/")):
            raise ValueError(f"Invalid member {path!r}")
        dest = "README.md" if path == "INSTALL.md" else path
        if dest in payload or dest == "MANIFEST.json":
            raise ValueError(f"Duplicate member {dest}")
        payload[dest] = blob(path)
    for path in tree:
        if path.startswith(("skills/rillasm/", "apps/", "examples/", "docs/schema/")) and path not in payload:
            raise ValueError(f"Review missing distribution member {path}")
    match = re.findall(rb'version="RillASM ([0-9]+\.[0-9]+\.[0-9]+)"',
                       payload["skills/rillasm/scripts/rill.py"])
    if len(match) != 1:
        raise ValueError("Missing or ambiguous CLI version")
    version = match[0].decode()
    for path, body in payload.items():
        if path.endswith(".md"):
            for link in re.findall(r"\]\(([^)#]+)", body.decode()):
                if link.startswith("https://"):
                    continue
                target = posixpath.normpath(posixpath.join(posixpath.dirname(path), link))
                if target not in payload:
                    raise ValueError(f"Broken link from {path} to {target}")
    prefix = "rillasm-"+version
    files = {path:sha(data) for path,data in payload.items()}
    manifest = dict(schema=1, version=version, commit=commit, files=files)
    payload["MANIFEST.json"] = (json.dumps(manifest, indent=2, sort_keys=True)+"\n").encode()
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        for path, data in sorted(payload.items()):
            info = tarfile.TarInfo(prefix+"/"+path)
            info.mode = 0o755 if path == "rill" else 0o644
            info.size = len(data)
            info.mtime = 0
            tar.addfile(info, io.BytesIO(data))
    return manifest, prefix+".tar", stream.getvalue()


def release(action, revision, dest):
    manifest, name, data = package(revision)
    digest = sha(data)
    expected = {name:data, "SHA256SUMS":f"{digest}  {name}\n".encode()}
    if action == "create":
        dest.mkdir(parents=True, exist_ok=False)
        for path, body in expected.items():
            with (dest/path).open("xb") as f:
                f.write(body)
    for path, body in expected.items():
        member = dest/path
        if member.is_symlink() or not member.is_file() or member.read_bytes() != body:
            raise ValueError(f"Distribution mismatch for {path}")
    return dict(archive=name, commit=manifest["commit"], version=manifest["version"],
                files=len(manifest["files"]), bytes=len(data), sha256=digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("create", "verify"))
    parser.add_argument("revision", help="trusted Git commit, preferably its full object ID")
    parser.add_argument("directory", type=Path, help="new directory for create, existing for verify")
    args = parser.parse_args()
    try:
        print(json.dumps(release(args.action, args.revision, args.directory), indent=2))
    except (OSError, KeyError, ValueError, sp.CalledProcessError) as error:
        parser.exit(1, f"Release failed. {error}\n")
