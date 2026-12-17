"""Release payload must follow the pinned Git object and be reproducible and closed."""
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tarfile
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]


class Distribution(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix="rill release ")
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)
        self.root=self.d/"test source"
        self.root.mkdir()
        self.env=dict(PATH=os.environ["PATH"], HOME=str(self.d), GIT_CONFIG_NOSYSTEM="1")
        self.git("init","-q")
        self.files=(ROOT/"tools/release.files").read_text().splitlines()
        for name in self.files+["tools/release.files","tools/release.py"]:
            dest=self.root/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/name,dest)
            dest.chmod(0o755 if name=="rill" else 0o644)
        self.original=self.commit()

    def git(self,*args):
        return sp.check_output(["git",*args],cwd=self.root,env=self.env).decode().strip()

    def commit(self):
        self.git("add","-f",".")
        self.git("-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","-qm","fixture")
        return self.git("rev-parse","HEAD")

    def tool(self,action,name,rev="HEAD",ok=True):
        p=sp.run([sys.executable,"-B",self.root/"tools/release.py",action,rev,self.d/name],
                 env=self.env,capture_output=True,cwd=self.d)
        self.assertEqual(p.returncode,0 if ok else 1,p.stderr)
        return json.loads(p.stdout) if ok else p.stderr

    def test_public_distribution(self):
        meta=self.tool("create","public")
        prefix="rillasm-"+meta["version"]+"/"
        with tarfile.open(self.d/"public"/meta["archive"]) as tar:
            def payload(name):
                return tar.extractfile(prefix+name).read()
            for name in ("LICENSE","NOTICE"):
                self.assertEqual(payload(name),payload("skills/rillasm/"+name))
            self.assertEqual(hashlib.sha256(payload("LICENSE")).hexdigest(),
                             "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30")
            for name in ("NOTICE","AUTHORS.md","CONTRIBUTING.md","TRADEMARK.md","README.md"):
                self.assertIn(b"Mick Soudant",payload(name))
            citation=payload("CITATION.cff").decode().splitlines()
            for line in ('license: Apache-2.0','  - family-names: Soudant','    given-names: Mick',
                         'version: "'+meta["version"]+'"'):
                self.assertIn(line,citation)

    def test_exact_archive(self):
        meta=self.tool("create","first")
        archive=self.d/"first"/meta["archive"]
        original=archive.read_bytes()
        self.assertEqual(hashlib.sha256(original).hexdigest(),meta["sha256"])
        (self.root/"rill").write_text("never package a working copy")
        self.assertEqual(meta,self.tool("create","second"))
        self.assertEqual(original,(self.d/"second"/meta["archive"]).read_bytes())
        self.tool("create","first",ok=False)
        self.commit()
        self.tool("verify","first",ok=False)
        self.assertEqual(meta,self.tool("verify","first",self.original))
        with tarfile.open(fileobj=io.BytesIO(original)) as tar:
            prefix="rillasm-"+meta["version"]+"/"
            paths=[prefix+("README.md" if p=="INSTALL.md" else p) for p in self.files]
            self.assertEqual(tar.getnames(),sorted(paths+[prefix+"MANIFEST.json"]))
            manifest=json.load(tar.extractfile(prefix+"MANIFEST.json"))
            self.assertEqual(manifest["commit"],self.original)
            for entry in tar:
                self.assertTrue(entry.isfile())
                self.assertEqual((entry.uid,entry.gid,entry.mtime),(0,0,0))
                self.assertEqual(entry.mode,0o755 if entry.name==prefix+"rill" else 0o644)
                name=entry.name[len(prefix):]
                if name!="MANIFEST.json":
                    data=tar.extractfile(entry).read()
                    self.assertEqual(hashlib.sha256(data).hexdigest(),manifest["files"][name])
                    self.assertEqual(data,(ROOT/("INSTALL.md" if name=="README.md" else name)).read_bytes())
        archive.write_bytes(original[:-1])
        self.assertIn(b"mismatch",self.tool("verify","first",self.original,ok=False))
        archive.write_bytes(original)
        (archive.parent/"SHA256SUMS").write_bytes(b"")
        self.assertIn(b"mismatch",self.tool("verify","first",self.original,ok=False))

    def test_review_required(self):
        (self.root/"apps/forgotten.rill").write_text("def main():return 0")
        self.commit()
        self.assertIn(b"missing distribution member",self.tool("create","bad",ok=False))
        self.assertFalse((self.d/"bad").exists())
        (self.root/"rill").unlink()
        (self.root/"rill").symlink_to("elsewhere")
        self.commit()
        self.assertIn(b"type or mode",self.tool("create","link",ok=False))

    def test_reject_bad_list_or_link(self):
        (self.root/"INSTALL.md").write_text("[test](absent.md)")
        self.commit()
        self.assertIn(b"Broken link",self.tool("create","dangling",ok=False))
        with (self.root/"tools/release.files").open("a") as out:
            out.write("../outside\n")
        self.commit()
        self.assertIn(b"Invalid member",self.tool("create","invalid",ok=False))
