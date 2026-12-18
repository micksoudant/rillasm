"""From the alpha 11 checkout run: taskset -c 10 python3 -B /path/to/units.py > units.json"""
import ctypes,json,os,sys,subprocess as sp,tempfile
from time import perf_counter_ns as now
from pathlib import Path
from statistics import median
root=Path.cwd()
here=root/"bench/alpha11"
sys.path.insert(0,str(here))
from verify import cases
answers=json.loads((here/"trials.json").read_text())["samples"]
rs={
"queue":"""static mut TABLE: [(i32,u64);8] = [(0,0);8];
static mut COUNT: usize = 0;
#[no_mangle]
pub unsafe extern "C" fn clear(){COUNT=0}
#[no_mangle]
pub unsafe extern "C" fn add(tag:i32,a:u32,b:u32){
    let value=a as u64*b as u64;
    for i in 0..COUNT.min(8) {
        if TABLE[i].0==tag {TABLE[i].1=value;return}
    }
    if COUNT<8 {TABLE[COUNT]=(tag,value); COUNT+=1}
}
#[no_mangle]
pub unsafe extern "C" fn lookup(tag:i32)->u64 {
    for i in 0..COUNT.min(8) {
        if TABLE[i].0==tag {return TABLE[i].1}
    }
    0
}
""",
"energy":"""#[no_mangle]
pub unsafe extern "C" fn energy(p:*const u16,n:i32)->u64 {
    if n<=0 {return 0}
    std::slice::from_raw_parts(p,n as usize).iter().map(|&v| u64::from(v)*u64::from(v)).sum()
}
#[no_mangle]
pub unsafe extern "C" fn jumps(p:*const u16,n:i32)->i32 {
    if n<2 {return 0}
    std::slice::from_raw_parts(p,n as usize).windows(2).filter(|x| x[0] as i32-x[1] as i32 >= 300).count() as i32
}
""",
"span":"""#[no_mangle]
pub unsafe extern "C" fn range2(p:*const i32,n:i32)->u64 {
    if n<2 {return 0}
    let s=std::slice::from_raw_parts(p,n as usize);
    let (mut lo,mut hi)=(s[0],s[0]);
    for &v in &s[1..] {lo=lo.min(v); hi=hi.max(v)}
    let d=hi.abs_diff(lo) as u64;
    d*d
}
""",
"product":"""#[no_mangle]
pub extern "C" fn cost(a:u16,b:u16)->u64 {a as u64*b as u64}
#[no_mangle]
pub extern "C" fn gain(a:u16,b:u16)->i32 {a as i32-b as i32}
#[no_mangle]
pub extern "C" fn carry(a:u8,b:u8)->i32 {a.overflowing_add(b).1 as i32}
#[no_mangle]
pub extern "C" fn rolled(a:u8,b:u8)->i32 {(a.wrapping_add(b)<4) as i32}
""",
"flags":"""#[no_mangle]
pub extern "C" fn flag(w:u32)->i32 {(w&4!=0) as i32}
#[no_mangle]
pub extern "C" fn below(x:i32,b:u32)->i32 {((x as i64)<b as i64) as i32}
#[no_mangle]
pub extern "C" fn field(x:u8)->u64 {(x as u64)<<40}
"""}
report={}
def run(*cmd):sp.run(cmd,check=True)
with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
    os.chdir(tmp)
    for task,rust in rs.items():
        ra=answers["e"+task+"1"][0]["source"]
        Path("unit.ra").write_text(ra)
        Path("unit.rs").write_text(rust)
        cmds=[[root/"rill","app","unit.ra","--emit","obj","-o","rill.o"],["rustc","-O","-C","panic=abort","-C","target-cpu=x86-64","--crate-type=lib","--emit=obj","unit.rs","-o","rust.o"]]
        names=["rill","rust"]
        row={k:dict(build_ms=[],runtime_ms=[],source=s) for k,s in zip(names,(ra,rust))}
        for i in range(7):
            for j in ([1,0] if i%2 else [0,1]):
                cmd=cmds[j]
                if i:Path(cmd[-1]).unlink()
                start=now();run(*cmd);elapsed=(now()-start)/1e6
                if i:row[names[j]]["build_ms"].append(elapsed)
        for k in names:
            so=tmp+"/"+task+k+".so"
            run("gcc","-shared","-Wl,-Bsymbolic",k+".o","-o",so)
            n=0
            for op,args,want,got in cases(task,ctypes.CDLL(so)):
                assert want==got,(op,args,want,got)
                n+=1
            row[k]["checks"]=n
            run("gcc","-O2","-D"+task.upper(),here/"native.c",k+".o","-o",k)
        ref=None
        for i in range(21):
            for j in ([1,0] if i%2 else [0,1]):
                k=names[j]
                checksum,ns=sp.check_output(["./"+k],text=True).split()
                if ref is None:ref=checksum
                assert checksum==ref
                if i:row[k]["runtime_ms"].append(int(ns)/1e6)
        report[task]=row
        print(task,[(k,round(median(r["build_ms"]),2),round(median(r["runtime_ms"]),3),r["checks"]) for k,r in row.items()],file=sys.stderr)
print(json.dumps(report,indent=2))
