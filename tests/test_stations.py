"""Checked output transitions, UTF-8 boundaries and station parser regressions."""
from pathlib import Path
import subprocess as sp
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RILL=ROOT/"rill"


class Stations(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)
        self.exe=self.d/"exe"

    def build(self,s):
        sp.run([RILL,"build","-","-o",self.exe],input=s.encode(),check=True)

    def test_batch(self):
        self.build("""def line():
    emit("a",17)
def main():
    say("start")
    batch()
    line()
    b=slurp()
    write(b)
    print(7)
    batch(0)
    say("end")
    batch(1)
    emit(42)
    if len(b): return 259
    return 256
""")
        for data in [b"",b"\x00ab"*20000]:
            p=sp.run([self.exe],input=data,capture_output=True)
            self.assertEqual(p.stdout,b"starta17"+data+b"7\nend42")
            self.assertEqual(p.returncode,3 if data else 0)

    def test_c_entry(self):
        src=b'def main(): batch(); say("hello"); return 17'
        sp.run([RILL,"asm","-","-o","code.s"],input=src,cwd=self.d,check=True)
        sp.run(["gcc","-c","code.s","-o","code.o"],cwd=self.d,check=True)
        sp.run(["objcopy","--redefine-sym","main=wrapped","code.o"],cwd=self.d,check=True)
        (self.d/"call.c").write_text("""#include <stdint.h>
#include <unistd.h>
extern uint32_t rill_main(void);
int main(void) {
    uint32_t rc=rill_main();
    write(1,"!",1);
    return rc;
}
""")
        sp.run(["gcc","code.o","call.c","-o",self.exe],cwd=self.d,check=True)
        p=sp.run([self.exe],capture_output=True)
        self.assertEqual((p.stdout,p.returncode),(b"hello!",17))
        if Path("/dev/full").exists():
            with open("/dev/full","wb") as out:
                p=sp.run([self.exe],stdout=out,stderr=sp.PIPE)
            self.assertEqual(p.returncode,1)
            self.assertIn(b"write",p.stderr)

    def test_visibility(self):
        src=b'def rl_batch(): say("a")\ndef rl_utf8(): say("b")\ndef main(): rl_batch(); rl_utf8(); return 0'
        code=sp.check_output([RILL,"c","-"],input=src)
        self.assertNotIn(b"#define RL_BATCH",code)
        self.assertNotIn(b"uint64_t rl_utf8(",code)
        self.build("def utf8(x)->u64: return x\ndef batch(): print(utf8(7))\ndef main(): batch(); return 0")
        self.assertEqual(sp.check_output([self.exe]),b"7\n")
        self.build("@record\nclass batch: v:u64\n@record\nclass utf8: v:u64\ndef main(): a=batch(); b=utf8(1); print(a.v+b[0].v); return 0")
        self.assertEqual(sp.check_output([self.exe]),b"0\n")
        for s in ['def f(): batch()', 'def main(): batch(1,2); return 0',
                  'def main(): print(utf8("x")); return 0']:
            p=sp.run([RILL,"check","-"],input=s.encode(),capture_output=True)
            self.assertNotEqual(p.returncode,0)

    def test_utf8(self):
        self.build("""def main():
    b=slurp()
    p=0
    while p<len(b):
        n=u64(b[p])
        p+=1
        emit(utf8(slice(b,p,n)))
        p+=n
    return 0
""")
        items=[b"",b"\0",b"aa\x00aa",b"\xc0\xbf",b"\xf4\x90\x80\x80",b"\xf0\x80\x80\x80"]
        for cp in [127,128,2047,2048,0xd7ff,0xd800,0xdfff,0xe000,0xffff,0x10000,0x10ffff]:
            raw=chr(cp).encode("utf-8","surrogatepass")
            items.extend(raw[:i] for i in range(1,len(raw)+1))
        data=b"".join(bytes([len(v)])+v for v in items)
        def valid(b):
            try: b.decode()
            except UnicodeDecodeError: return b"0"
            return b"1"
        self.assertEqual(sp.check_output([self.exe],input=data),b"".join(map(valid,items)))

    def test_weather(self):
        keys=[b"abcdefgh"+str(i).zfill(4).encode()+b"ijklmnop" for i in range(300)]
        keys.extend([b"x",b"x\0",b"a"*100])
        data=b"".join(k+b";-0.1\n"+k+b";0.0\n" for k in keys)
        expected=b"{"+b", ".join(k+b"=-0.1/0.0/0.0" for k in sorted(keys))+b"}\n"
        for folder in ["apps","examples/projects"]:
            source=ROOT/f"{folder}/weather.rill"
            asm=sp.check_output([RILL,"asm",source])
            for form in ["compact","expand"]:
                s=sp.check_output([RILL,form,source])
                self.assertEqual(asm,sp.check_output([RILL,"asm","-"],input=s))
            sp.run([RILL,"build",source,"-o",self.exe],check=True)
            self.assertEqual(sp.check_output([self.exe],input=data[:-1]),expected)
            for bad in [b"Missing\nB;1.0",b"X\rY;1.0",b"\x80;1.0",b"\xed\xa0\x80;1.0",b"A;0.\0",b"A;0",b"A;-.1",b"A;00.a",b"A;1.00"]:
                for suffix in [b"",b"\n"]:
                    p=sp.run([self.exe],input=bad+suffix,capture_output=True)
                    self.assertEqual((p.returncode,p.stdout),(1,b""),bad)
