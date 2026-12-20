"""Count each full visible message separately. Source is a subtotal."""
import json
from pathlib import Path
import subprocess as sp

HERE = Path(__file__).resolve().parent


def read(name):
    return (HERE/name).read_text().removesuffix("\n")


def mode(key):
    return "primary" if key in "ABCD" else "reserved"


def source(key):
    return read("replies/"+key).split("END\n")[0]


def messages():
    texts = {}
    for key in "ABCDEFGH":
        card = "standard" if key in "ACEG" else "candidate"
        texts[key] = ["\n".join(map(read,(mode(key),card,"suffix"))),read("replies/"+key),source(key)]
    js = """
const enc = require('js-tiktoken'), result = {};
const texts = JSON.parse(require('fs').readFileSync(0,'utf8'));
for (const name of ['o200k_base','cl100k_base']) {
    const tokenizer=enc.getEncoding(name);
    result[name]=Object.fromEntries(Object.entries(texts).map(([k,v])=>[k,v.map(s=>tokenizer.encode(s).length)]));
}
console.log(JSON.stringify(result))
"""
    return json.loads(sp.check_output(["node","-e",js],input=json.dumps(texts).encode()))


if __name__=="__main__":
    print(json.dumps(messages(),indent=2))
