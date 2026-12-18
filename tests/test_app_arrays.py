"""Source-level array checks and resolution across application files."""
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"compiler"))
from app import translate
from app_context import query
from core import Error, parse


class ApplicationArrays(unittest.TestCase):
    def reject(self,source,token,prelude="",kernels=()):
        units = [("types.ra",prelude),("test.ra",source)]
        with self.assertRaises(Error) as caught:
            translate(units,kernels)
        err = caught.exception
        prefix = source[:source.index(token)]
        self.assertEqual((err.code,err.file,err.line,err.column),
                         ("E_APP","test.ra",prefix.count("\n")+1,len(prefix.split("\n")[-1])+1))
        return err

    def test_literal_dimensions(self):
        for source,bad in (("i32 a[0];","0"),("rec R{i32 a[2][-01];}","-01"),
                           ("f(){keep i32 b,a[((+0x0u))];}","((+"),
                           ("f(){i32 a[-(0b11)];}","-("),
                           ("f(){for(i32 a[-0U];1;1){}}","-0U")):
            with self.subTest(source=source):
                err = self.reject(source,bad)
                self.assertIn("positive",str(err))
                self.assertIn("'a'",str(err))
        translate([("ok.ra","i32 a[-0xffffffff],b[-4294967295u],c[010];f(){c[9]=1;}")],[])

    def test_inferred_lengths(self):
        cases = (
            ("i32 a[]={};",1),
            ("type I=i32;I b,a[]={1,2,},c;",2),
            ('type S=str;S a[]={"abc"};',1),
            ('str a[]={"a,b","c"};',2),
            ('char a[]="";',1),
            ('char a[]={"café",};',6),
            (r'type B=u8;type Byte=B;Byte a[]="\177\n\x62\0\\X";',7),
            ('i8 a[]=("\\\"");',2),
            ("i32 a[][2]={{0,1},{2}};",2),
            ("rec R{i32 x,y;}type P=R;P a[]={{.x=1,.y=2},{3,4}};",2),
        )
        for source,n in cases:
            with self.subTest(source=source):
                err = self.reject(f"f(){{\n(a)[{n}];}}",str(n),source)
                self.assertIn(f"length {n}",str(err))
                translate([("data.ra",source),("use.ra",f"f(){{a[{n-1}];&((a)[{n}]);}}")],[])

    def test_shadowing_and_initializer_expressions(self):
        self.reject("f(){keep i32 a[]={1};{i32 a[]={2,3};a[1]=0;}\na[+1]=0;}",
                    "+1","i32 a[8];")
        self.reject("f(){i32 a[]={pair(1,2),pair(3,4)},b=a[(2)];}",
                    "(2)","host pair(i32 x,y):i32;")
        self.reject("f(){&a[2].x;}","2","rec R{i32 x;}R a[]={{1},{2}};")
        self.reject("f(){&(a[2]+1);}","2","i32 a[]={1,2};")
        self.reject("f(){a[1][3]=0;}","3","i32 a[][3]={1,2,3,4};")

    def test_native_lengths_and_aliases(self):
        source = r'''
            type B=char;
            B s[]={"é\x41\000Z"};
            str names[]={"a,b","cd"};
            rec R{i32 a[8];}
            i32 a[]={1,2},grid[][2]={{1,2},{3,4}};
            pub main():i32{
                R r={};R* p=&r;i32* a=p->a;
                a[6]=9;
                return sizeof s!=6||s[5]!=0||&s[6]-s!=6||names[1][1]!='d'||
                       r.a[6]!=9||p->a[6]!=9||grid[1][1]!=4||&grid[2]-grid!=2;
            }
        '''
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/"main.ra").write_text(source)
            sp.run([ROOT/"rill","app","main.ra","--emit","exe","-o","run"],
                   cwd=d,check=True,timeout=20)
            sp.run(["./run"],cwd=d,check=True,timeout=5)

    def test_unknown_names_in_translation_only(self):
        source = "pub f():i32=known()+\n INT8_MAX+missing();known():i32=1;"
        err = self.reject(source,"INT8_MAX")
        self.assertIn("INT8_MAX",str(err))
        self.assertIn("host",err.hint)
        self.reject("f(){missing();}","missing")
        reply = json.loads(query([("partial.ra",source)],[],"f",True))
        self.assertEqual(reply["targets"][0]["name"],"f")

    def test_enum_and_kernel_names(self):
        kernels = parse("dot xy=x*y\nfill(!dst,$k):u32:=k\n")
        translate([("use.ra","u32 a[2];f(){rill_fill(K,a,2);late(one_dot(K,M)+rill_dot(a,a,2));}"),
                   ("lib.ra","enum{K=1,M=K+1}host late(u32 n);")],kernels)
        self.reject("f(){one_fill(1);}","one_fill",kernels=kernels)
