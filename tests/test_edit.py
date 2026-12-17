"""Transactional function edits in disposable, trusted workspaces."""
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess as sp
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RILL=ROOT/"rill"


class Edit(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)
        self.path=self.d/"app.rill"
        self.path.write_text("def main():\n aaa=0\n print(aaa)\n return 0\n")

    def cmd(self,*args,src="",status=0):
        p=sp.run([RILL,*args],input=src.encode(),cwd=self.d,capture_output=True,timeout=10)
        self.assertEqual(p.returncode,status,p)
        self.assertFalse(p.stdout if status else p.stderr,p)
        return (p.stderr if status else p.stdout).decode()

    def rev(self,*args):
        return self.cmd("edit",self.path.name,*args).splitlines()[0]

    def reject(self,rev,src,*args,code="E_EDIT"):
        saved=self.path.read_bytes()
        ino=self.path.stat().st_ino
        files=set(self.d.iterdir())
        reply=self.cmd("edit",self.path.name,*args,"--apply",rev,"--json",src=src,status=1)
        error=json.loads(reply)["error"]
        self.assertEqual(error["code"],code,error)
        self.assertEqual(self.path.read_bytes(),saved)
        self.assertEqual(self.path.stat().st_ino,ino)
        self.assertEqual(set(self.d.iterdir()),files)

    def test_patch_and_body(self):
        prefix="# note\r\ndef main():\r\n # keep\r\n"
        tail=" # ok\r\n\r\ndef other(x)->u64:return x\r\n"
        self.path.write_bytes((prefix+' say("café");return 0'+tail).encode())
        self.path.chmod(0o640)
        old=self.rev()
        changes=[["café","mint"],["mint","l'été"]]
        reply=self.cmd("edit",self.path.name,"--apply",old,src=json.dumps(changes))
        self.assertEqual(reply,"ok "+self.rev()+"\n")
        self.assertEqual(self.path.read_bytes(),(prefix+' say("l\'été");return 0'+tail).encode())
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode),0o640)
        self.reject(old," return 3")
        self.cmd("edit",self.path.name,"--apply",self.rev(),src=" print(7)\n return 0\n")
        self.assertEqual(self.path.read_bytes(),(prefix+" print(7)\r\n return 0"+tail).encode())
        self.assertEqual(self.cmd("run",self.path.name),"7\n")

    def test_invalid_changes(self):
        old=self.rev()
        for patch in ([],["bad"],[["","x"]],[["aa","a"]],[["missing","a"]],
                      [["aaa=0","aaa=1"],["aaa=0","aaa=2"]],[["aaa=0",3]],[["0","\0"]]):
            with self.subTest(patch=patch):
                self.reject(old,json.dumps(patch))
        self.reject(old,"[")
        self.reject(old,"\n")
        self.reject(old," return 0\ndef injected():return")
        self.reject(old," return 0\nX=1")
        self.reject(old," return unknown",code="E_UNKNOWN")
        self.reject(old," if (:",code="E_SYNTAX")

    def test_revision(self):
        old=self.rev()
        self.path.write_text(self.path.read_text()+"# changed\n")
        self.reject(old," return 1")
        other=self.d/"same.rill"
        other.write_bytes(self.path.read_bytes())
        self.reject(self.cmd("edit",other.name).splitlines()[0]," return 1")
        self.path.write_text("def f():return\ndef main():return 0\n")
        self.reject(self.rev("--name","f")," return 1")
        self.assertIn("E_EDIT",self.cmd("edit",self.path.name,"--name","absent",status=1))

    def test_inferred_kernel(self):
        self.path.write_text("@export\ndef f(x): return sum(x)\n")
        flags=["--name","f"]
        rev=self.rev(*flags)
        self.reject(rev," return",*flags)
        self.cmd("edit",self.path.name,*flags,"--apply",rev,src=" return sum(x+1)\n")
        self.assertEqual(self.path.read_text(),"@export\ndef f(x):\n return sum(x+1)\n")
        self.assertIn("kernel f(x:In[u32])->u32",self.cmd("symbols",self.path.name,"-q"))

    def test_repair_project(self):
        shutil.copytree(ROOT/"examples/projects/rollup",self.d,dirs_exist_ok=True)
        p=self.d/"main.rill"
        p.write_text(p.read_text().replace("add(b)","add()"))
        before=self.cmd("edit",".")
        self.assertIn("add()",before)
        rev=before.splitlines()[0]
        self.assertIn("E_ARITY",self.cmd("check","-q",status=1))
        self.cmd("edit",".","--apply",rev,src='[["add()","add(b)"]]')
        self.assertEqual(self.cmd("test","-q"),"ok 3\n")

    def test_dependency_change(self):
        helper=self.d/"sub.rill"
        helper.write_text("@export\ndef diff(a,b)->u64:return a-b")
        self.path.write_text("from sub import diff\ndef main():print(diff(7,3));return 0")
        rev=self.rev()
        helper.write_text("@export\ndef diff(b,a)->u64:return a-b")
        self.reject(rev,'[["7","8"]]')
        self.assertNotEqual(self.rev(),rev)

    def test_decorators(self):
        text="@(\n export\n)\ndef add(a,b)->u64:return a+b\n"
        self.path.write_text(text)
        result=self.cmd("edit",self.path.name,"--name","add")
        self.assertEqual(result.split("\n",1)[1],text)

    def test_contending_edits(self):
        rev=self.rev()
        from concurrent.futures import ThreadPoolExecutor
        def submit(n):
            return sp.run([RILL,"edit",self.path.name,"--apply",rev],cwd=self.d,text=True,
                          input=f" return {n}\n",capture_output=True,timeout=10)
        with ThreadPoolExecutor(max_workers=4) as pool:
            results=list(pool.map(submit,range(1,5)))
        self.assertEqual(sorted(r.returncode for r in results),[0,1,1,1])
        for n,r in enumerate(results,1):
            if r.returncode:
                self.assertIn("E_EDIT",r.stderr)
            else:
                self.assertEqual(self.path.read_text(),f"def main():\n return {n}\n")
        self.assertEqual(list(self.d.iterdir()),[self.path])

    def test_label_preservation(self):
        import sys
        from unittest.mock import patch
        with patch.object(sys, "path", [str(ROOT/"skills/rillasm/scripts"), *sys.path]):
            import edit
        for a,b in [(None,None),(b"user",b"user"),(b"custom",b"user"),(None,b"user"),(b"user",None)]:
            labels = [a,b]
            def attrs(fd):
                return [] if labels[fd] is None else ["security.selinux"]
            with patch.object(os,"listxattr",attrs), patch.object(os,"getxattr",lambda fd,x:labels[fd]):
                if a==b:
                    edit.check_labels(0,1)
                else:
                    with self.assertRaisesRegex(edit.Error,"SELinux"):
                        edit.check_labels(0,1)

    def test_paths(self):
        rev=self.rev()
        self.path.chmod(0o400)
        self.reject(rev," return 1")
        self.path.chmod(0o4600)
        self.reject(rev," return 1")
        self.path.chmod(0o600)
        (self.d/"link.rill").symlink_to(self.path)
        self.assertIn("E_EDIT",self.cmd("edit","link.rill",status=1))
        os.mkfifo(self.d/"fifo.rill")
        self.assertIn("E_EDIT",self.cmd("edit","fifo.rill",status=1))
        (self.d/"other.rill").hardlink_to(self.path)
        self.reject(rev," return 1")
        for args in (["edit","-"],["edit",self.path.name,"-o","out"],["check","--apply","abcd"]):
            self.assertIn("E_USAGE",self.cmd(*args,status=2))
