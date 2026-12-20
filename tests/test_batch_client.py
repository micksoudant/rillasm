"""Public Python batch caller against the actual launcher and failure controls."""
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("rillbuild", ROOT/"rillbuild.py")
client = importlib.util.module_from_spec(spec)
spec.loader.exec_module(client)


class BatchClient(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="RillASM jobs ")
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def test_edit_reject_and_recover(self):
        src = self.folder/"input file.rk"
        obj = self.folder/"result file.o"
        src.write_text("wide(x):u16->u64=x*3\n")
        stamp = src.stat().st_mtime_ns
        with client.batch() as job:
            self.assertTrue(job("obj",src,"-o",obj)["ok"])
            original = obj.read_bytes()
            src.write_text("wide(x):u16->u64=x/0\n")
            os.utime(src,ns=(stamp,stamp))
            reply = job("obj",src,"-o",obj)
            self.assertFalse(reply["ok"])
            self.assertEqual(reply["error"]["code"], "E_DIVISOR")
            self.assertEqual(obj.read_bytes(),original)
            src.write_text("wide(x):u16->u64=x*7\n")
            os.utime(src,ns=(stamp,stamp))
            self.assertTrue(job("obj",src,"-o",obj)["ok"])
            self.assertNotEqual(obj.read_bytes(),original)
            fresh = self.folder/"fresh.o"
            subprocess.run([ROOT/"rill","obj",src,"-o",fresh],check=True)
            self.assertEqual(obj.read_bytes(),fresh.read_bytes())

    def test_success_and_empty(self):
        with client.batch():
            pass
        src = self.folder/'α "quoted"\n.rk'
        src.write_text("foo(x):u16=x\n")
        with client.batch() as job:
            self.assertIn("foo",job("check",src,"--json")["abi"])
            self.assertTrue(job("header",src,"-o",self.folder/"api.h")["ok"])
        self.assertIn("rill_foo", (self.folder/"api.h").read_text())

    def test_caller_exception_reaps_child(self):
        popen = subprocess.Popen
        children = []

        def capture(*args, **kwargs):
            child = popen(*args, **kwargs)
            children.append(child)
            return child

        with patch.object(client.subprocess,"Popen",capture):
            with self.assertRaisesRegex(ValueError,"stop here"):
                with client.batch() as job:
                    self.assertFalse(job("check",self.folder/"absent.rk")["ok"])
                    raise ValueError("stop here")
        self.assertEqual(children[0].poll(),1)

    def test_caught_interruption_cannot_shift_replies(self):
        with patch.object(client.subprocess, "Popen") as popen:
            process = popen.return_value.__enter__.return_value
            process.stdout.readline.side_effect = [TimeoutError(), '{"ok":true}\n']
            with self.assertRaisesRegex(RuntimeError,"Interrupted batch"):
                with client.batch() as job:
                    with self.assertRaises(TypeError):
                        job(None)
                    with self.assertRaises(TimeoutError):
                        job("check", self.folder/"missing.rk")
                    with self.assertRaisesRegex(RuntimeError,"Interrupted batch"):
                        job("check", self.folder/"different.rk")
            process.stdin.write.assert_called_once()
            process.stdout.readline.assert_called_once()
            process.communicate.assert_called_once_with()
            process.wait.assert_not_called()
            popen.return_value.__exit__.assert_called_once()

    def test_early_eof_and_unexpected_status(self):
        fake = self.folder/"rill"
        fake.write_text("#!/bin/sh\nread -r line\nexit 0\n")
        fake.chmod(0o755)
        with patch.object(client,"__file__",str(self.folder/"rillbuild.py")):
            with self.assertRaisesRegex(RuntimeError,"before replying"):
                with client.batch() as job:
                    job("check","x.rk")
            fake.write_text("#!/bin/sh\nread -r line\necho '{\"ok\":true}'\nexit 3\n")
            with self.assertRaisesRegex(RuntimeError,"exit 3"):
                with client.batch() as job:
                    job("check","x.rk")


if __name__=="__main__":
    unittest.main()
