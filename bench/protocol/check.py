"""Replay a trusted, scripted conversation. No model calls or production editor."""
import ctypes as ct
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RILL = ROOT / "rill"
PACKET = HERE.parent / "author/transfer"
GUIDE = (PACKET / "skill.md").read_text()
DRAFT = json.loads((PACKET / "answers.json").read_text())["01"]
SHORT = """
RillASM. No tools or delegation. Reply with four minimal source lines only, in order.
1 byte filter clear low 3 bits
2 byte filter ASCII digits to 0..9 else 255
3 grouped dist ba sum pairwise XOR
4 named lower(data,$amount,!result):u16 map data minus amount"""
PREFIX = {1: ":=", 2: ":=", 3: "dist ba=", 4: "lower(data,$amount,!result):u16:="}
# Each tuple gives the destination, two ways to specify the same replacement,
# a trusted answer and an independent scalar reference. Edits replace entire bodies.
EDITS = [
    (1, "Keep just the lowest four bits of each byte.", "keep low nibble",
     "x&15", lambda x: x % 16),
    (2, "Write 1 for bytes at least 128 and 0 otherwise.", "1 if byte >=128 else 0",
     "x>=128", lambda x: x // 128),
    (3, "Sum the squared differences of corresponding elements.", "sum squared differences",
     "(b-a)*(b-a)", lambda b, a: (a-b)**2),
    (4, "Write data plus amount.", "add amount to data",
     "data+amount", lambda data, amount: amount+data),
    (1, "Divide each byte by ten, rounding down.", "floor byte / 10",
     "x/10", lambda x: divmod(x, 10)[0]),
    (2, "Convert lowercase ASCII letters to uppercase and preserve other bytes.",
     "ASCII uppercase, preserve rest", "x-97<26?x-32:x", lambda x: bytes([x]).upper()[0]),
    (3, "Count positions where b is smaller than a.", "count b below a",
     "b<a", lambda b, a: int(a>b)),
    (4, "Write the smaller of data and amount.", "min of data and amount",
     "data<amount?data:amount", min),
    (1, "Swap the high and low four bits in each byte.", "swap nibbles",
     "x>>4|x<<4", lambda x: x % 16 * 16 + x // 16),
    (2, "Limit each byte to the inclusive interval from 20 to 210.", "clamp to 20..210",
     "x<20?20:x>210?210:x", lambda x: max(20, min(x, 210))),
    (3, "Sum the larger element of each pair.", "sum pairwise maxima",
     "b>a?b:a", max),
    (4, "Write data multiplied by amount plus one after multiplication.",
     "multiply data by amount then add one", "data*amount+1", lambda data, amount: 1+amount*data),
]
INITIAL = (lambda x: x-x%8, lambda x: x-48 if 48<=x<=57 else 255,
           lambda b, a: b^a, lambda data, amount: data-amount)
# One off-by-one error and one malformed divisor. Expect the actual verifier to catch both.
FAILURES = {2: ("x>128", "byte 128 expected 1 got 0\n"),
            5: ("x/0", "E_DIVISOR")}


def verify(d, slot, ref, serial):
    if slot <= 2:
        sp.run([RILL, "build", "try.rk", "-o", "prog"], cwd=d, check=True)
        for data in (b"", bytes(range(256))*257):
            out = sp.check_output([d/"prog"], input=data, timeout=10)
            if len(out) != len(data):
                raise ValueError("wrong stream length")
            for x, y in zip(data, out):
                if y != ref(x):
                    return f"byte {x} expected {ref(x)} got {y}\n"
        return None

    # Unique filenames prevent dlopen from reusing code from a preceding revision.
    lib = d/f"lib{serial}.so"
    sp.run([RILL, "asm", "try.rk", "-o", "lib.s"], cwd=d, check=True)
    sp.run(["gcc", "-shared", "lib.s", "-o", lib], cwd=d, check=True)
    module = ct.CDLL(str(lib))
    u32, u16 = ct.c_uint32, ct.c_uint16
    values = [0, 1, 65535, 32768, 34, 3, 7, 0xffffffff, 99] * 2
    size = len(values)
    if slot == 3:
        b, a = (u32*size)(*values), (u32*size)(*(values[1:]+[23]))
        call = module.rill_dist
        call.argtypes = [ct.POINTER(u32), ct.POINTER(u32), ct.c_uint64]
        call.restype = u32
        for n in range(size+1):
            if call(b, a, n) != sum(map(ref, b[:n], a[:n])) % (1 << 32):
                raise ValueError(f"dist mismatch at length {n}")
    else:
        data = (u16*size)(*values)
        call = module.rill_lower
        call.argtypes = [ct.POINTER(u16), u16, ct.POINTER(u16), ct.c_uint64]
        call.restype = None
        for n in range(size+1):
            for amount in (0, 1, 34, 65535):
                result = (u16*size)(*([123]*size))
                call(data, amount, result, n)
                want = [ref(x, amount) % 65536 for x in data[:n]]
                if list(result) != want+[123]*(size-n):
                    raise ValueError(f"lower mismatch at length {n}")
    return None


def replay(d, arm):
    messages = []

    def send(kind, value):
        messages.append([kind, value])

    def check(i, source, ref):
        if not source.isascii() or "\n" in source or "\r" in source:
            raise ValueError("expected one ASCII declaration")
        path = d/f"{i}.rk"
        (d/"try.rk").write_text(source)
        args = ["check", "try.rk", "--against", path.name]
        send("command", "./rill "+" ".join(args))
        p = sp.run([RILL, *args], cwd=d, text=True, capture_output=True)
        send("check", p.stdout+p.stderr)
        if p.returncode:
            if not p.stderr:
                raise RuntimeError(f"silent compiler failure {p.returncode}")
            return p.stderr
        error = verify(d, i, ref, len(messages))
        if error:
            send("oracle", error)
            return error
        path.write_text(source)
        return None

    # Seed only ABI stubs, independently of the submitted declarations.
    for i, stub in enumerate((":=x", ":=x", "dist ba=b", "lower(data,$amount,!result):u16:=data"), 1):
        (d/f"{i}.rk").write_text(stub)
    send("prompt", GUIDE+((PACKET/"task.txt").read_text() if arm=="ordinary" else SHORT))
    send("draft", DRAFT)
    if len(DRAFT.splitlines()) != len(INITIAL):
        raise ValueError("archived packet size changed")
    for i, line in enumerate(DRAFT.splitlines(), 1):
        if check(i, line, INITIAL[i-1]):
            raise ValueError("archived answer failed")
    send("setup", "Each numbered edit replaces that computation. Keep interfaces fixed. "
         "Retry on error. Reply only with the new " +
         ("expression after = or :=." if arm=="body" else "source line."))
    for j, (i, full, short, body, ref) in enumerate(EDITS, 1):
        send("edit", f"{i} "+(full if arm=="ordinary" else short))
        path = d/f"{i}.rk"
        old = path.read_text()
        prefix, sep, _ = old.partition("=")
        if prefix+sep != PREFIX[i]:
            raise ValueError("unsupported signature spelling")

        def attempt(expr, kind):
            answer = expr if arm=="body" else PREFIX[i]+expr
            send(kind, answer)
            return check(i, prefix+sep+answer if arm=="body" else answer, ref)

        if j in FAILURES:
            bad, expected = FAILURES[j]
            error = attempt(bad, "failed")
            if not error or expected not in error or path.read_text()!=old:
                raise ValueError("missed rejection or mutated previous version")
        if attempt(body, "retry" if j in FAILURES else "answer"):
            raise ValueError(f"edit {j} failed")
    return messages


def count(traces):
    js = """
const tok=require("js-tiktoken"), traces=JSON.parse(require("fs").readFileSync(0,"utf8"));
const result={};
for(const name of ["o200k_base","cl100k_base"]){
  const t=tok.getEncoding(name), rows=result[name]={};
  for(const [arm,log] of Object.entries(traces)){
    const parts={};
    for(const [kind,value] of log) parts[kind]=(parts[kind]||0)+t.encode(value).length;
    const total=Object.values(parts).reduce((a,b)=>a+b,0);
    const correct=log.filter(([kind])=>kind==="check").length-log.filter(([kind])=>kind==="failed").length;
    rows[arm]={parts,total,per_correct:total/correct,auto_check:total-parts.command};
  }
}
console.log(JSON.stringify(result))"""
    return json.loads(sp.check_output(["node", "-e", js], input=json.dumps(traces).encode()))


if __name__ == "__main__":
    traces = {}
    for arm in ("ordinary", "terse", "body"):
        with tempfile.TemporaryDirectory() as tmp:
            traces[arm] = replay(Path(tmp).resolve(), arm)
    print(json.dumps(traces if "--trace" in sys.argv else count(traces), indent=2))
