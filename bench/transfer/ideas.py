"""Measure entry elision on the frozen CLI corpus and isolated proposed syntax costs."""
import ast
import json
import subprocess as sp
import sys
import textwrap

from study import HERE,digest
from metrics import JS
sys.path.insert(0,str(HERE.parents[1]/"skills/rillasm/scripts"))
from language import parse
from build import assemble,header


def project():
    forms=json.loads((HERE/"forms.json").read_bytes())
    answers={}
    texts=[]
    for model in ("astra","sol"):
        items=answers[model]={}
        for key,row in json.loads((HERE/model/"answers.json").read_bytes()).items():
            if not key.endswith("b"):
                continue
            for event in row:
                if not event.get("public"):
                    continue
                src=event["source"]
                label=f"{key}/{event['task']}"
                expected=forms[model][label]
                if not src.startswith("def main():\n") or digest(src)!=expected["forms"]["authored"]["sha256"]:
                    raise ValueError(label)
                body=textwrap.dedent(src.split("\n",1)[1]).rstrip()
                if not body.endswith("return 0"):
                    raise ValueError(label)
                body=body[:-8].rstrip(" ;\n")+"\n"
                restored="def main():\n"+textwrap.indent(body," ")+" return 0\n"
                if ast.dump(ast.parse(src))!=ast.dump(ast.parse(restored)):
                    raise ValueError(label)
                prog=parse(restored)
                checks=dict(header=digest(header(prog)),**{
                    t:digest(assemble(prog,"auto",t,4)[0]) for t in ("x86-64","aarch64")})
                if checks!=expected["checks"]:
                    raise ValueError(label)
                items[label]=dict(body=body,checks=checks)
                texts.append(body)
    sketches={"words":(HERE/"tuned/3.rill").read_text(),
        "indexed":"def main():\n b=slurp();n=0\n for i in range(1,len(b)//2):n+=load16(b,i*2)>load16(b,i*2-2)\n print(n);return 0\n",
        "pairs":"def main():\n b=slurp();n=0\n for a,x in adjacent(words16le(b)):n+=x>a\n print(n);return 0\n",
        "scalar":"def hits(a:In[u8],k:u8)->u64:\n n=0\n for i in range(len(a)):n+=a[i]>k\n return n\n",
        "widen":"@kernel\ndef hits(a:In[u8],k:u8)->u64:return sum64(a>k)\n"}
    for key in ("words","indexed","scalar"):
        parse(sketches[key])
    texts.extend(sketches.values())
    counts=json.loads(sp.check_output(["node","-e",JS],input=json.dumps(texts).encode()))
    report=dict(programs=answers,sketches=sketches)
    for enc,ns in counts.items():
        n=len(answers["astra"])
        report[enc]=dict(astra=sum(ns[:n]),sol=sum(ns[n:2*n]),sketches=dict(zip(sketches,ns[2*n:],strict=True)))
    return report


if __name__=="__main__":
    print(json.dumps(project(),indent=2))
