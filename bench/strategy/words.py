"""One fixed loop, two independent changes to the generated C. No compiler edits."""
import argparse
import json
from pathlib import Path
import random
import subprocess as sp
import sys
import tempfile

BENCH = Path(__file__).resolve().parents[1]
ROOT = BENCH.parent
sys.path.insert(0, str(BENCH))
from portfolio import run_case, setup, sha, text_bytes
from transfer.tasks import cases, expected


def variants(source):
    # Only for the exact frozen program. No general inference about arbitrary loads.
    if sha(source.encode()) != "5ca3a25c125c01d6afe29793cb13cdd2e77366a8105e99fcb9399e229eb030ae":
        raise ValueError("Check the generated loop and bounds argument before porting")
    start = source.index("    uint16_t v_p =")
    end = source.index("    if (printf", start)
    pair = source[:start] + """    for (uint64_t i=1; i<v_b.n/2; i++) {
        uint16_t x=rl_load16(v_b,2*i);
        uint16_t p=rl_load16(v_b,2*(i-1));
        v_n += x>p;
    }
""" + source[end:]
    helper = """#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error This isolated probe requires little endian.
#endif
static inline uint16_t wire(rl_buf b,uint64_t i) {
    uint16_t v;
    memcpy(&v,b.p+i,sizeof v);
    return v;
}
"""
    checked = helper.replace("    uint16_t v;", "    if (i>=b.n/2) __builtin_trap();\n    uint16_t v;")
    checked = checked.replace("b.p+i", "b.p+2*i")
    for name, code in (("current", source), ("adjacent", pair)):
        yield name, code
        before, after = code.split("uint32_t rill_main(void);")
        yield name+"_proven", before + helper + "uint32_t rill_main(void);" + after.replace("rl_load16(", "wire(")

        words = after.replace("rl_load16(v_b,((uint64_t)((v_i) * (((uint64_t)2ULL)))))", "wire(v_b,v_i)")
        words = words.replace("rl_load16(v_b,2*i)", "wire(v_b,i)")
        words = words.replace("rl_load16(v_b,2*(i-1))", "wire(v_b,i-1)")
        if "rl_load16" in words:
            raise ValueError(name)
        yield name+"_checked", before + checked + "uint32_t rill_main(void);" + words


def measure(d, pilot=False):
    result = setup()
    source = sp.check_output([ROOT/"rill", "c", BENCH/"transfer/tuned/3.rill"], text=True)
    programs = {}
    fixtures = [item for group in ("public", "hidden", "speed") for item in cases(3, group)]
    rng = random.Random(211)
    for n in [*range(40), 63, 64, 65, 127, 128, 129]:
        data = rng.randbytes(n)
        fixtures.append((data, expected(3, data)))
    for data in (b"\xff\xff\0\0\1\0", b"\0\0\xff\xff"*32769, b"\x00\x80\xff\x7f"*25):
        fixtures.append((data, expected(3, data)))
    result["cases_per_binary"] = len(fixtures)
    result["targets"] = {}
    for arch, cc, runner in (("x86-64","gcc",[]), ("armv8-a","aarch64-linux-gnu-gcc",["qemu-aarch64-static"])):
        flags = ["-O3","-std=c11","-ffp-contract=off","-fno-semantic-interposition",
                 "-fno-asynchronous-unwind-tables","-march="+arch,"-ffunction-sections","-fdata-sections"]
        target = result["targets"][arch] = dict(gcc=sp.check_output([cc,"-dumpfullversion"], text=True).strip(),
                                              runner=runner, programs={})
        for name, code in variants(source):
            if pilot and name.endswith("_checked"):
                continue
            exe = d/(arch+name)
            build = sp.run([cc,*flags,"-S","-fopt-info-vec-optimized","-x","c","-","-o","-"],
                           input=code, text=True, capture_output=True, check=True)
            assembly = build.stdout
            sp.run([cc,*(["-static"] if runner else []),"-x","assembler","-","-o",exe,"-Wl,--gc-sections"],
                   input=assembly, text=True, check=True)
            cmd = [*runner,exe]
            for i, (data, want) in enumerate(fixtures):
                p = sp.run(cmd, input=data, capture_output=True, timeout=15)
                if p.returncode or p.stderr or p.stdout != want:
                    raise ValueError((arch, name, i, p.returncode, p.stderr, p.stdout, want))
            target["programs"][name] = dict(c=sha(code.encode()), asm=sha(assembly.encode()),
                vectorized=[s for s in build.stderr.splitlines() if "loop vectorized" in s],
                instructions={op:assembly.count("\t"+op+"\t") for op in
                              (("psubusw","paddq") if not runner else ("cmhi","uaddw"))})
            if not runner:
                programs[name] = cmd
                result["linked_text"][name] = text_bytes(exe)
    for name, data in [("random", cases(3,"speed")[0][0]), ("flat", b"\x80"*(2**21-1)),
                       ("small", rng.randbytes(4097))]:
        want = expected(3, data)
        row = run_case(d,name,data,programs,rounds=21)
        if row["output"] != sha(want):
            raise ValueError(name)
        result["results"].append(row)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", action="store_true", help="repeat the preliminary four-way comparison")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(Path(tmp), args.pilot),indent=2))
