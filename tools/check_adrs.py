#!/usr/bin/env python3
"""Verify ADR structure and require a decision update in the staged tree."""
import argparse
import re
import subprocess as sp
from pathlib import Path
from datetime import date

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--staged", action="store_true")
args = parser.parse_args()


def git(*argv):
    return sp.check_output(["git", *argv], cwd=root).decode("utf-8")


def read(path):
    return git("show", ":" + path) if args.staged else (root / path).read_text()


def check(ok, msg):
    if not ok:
        raise SystemExit("ADR check failed. " + msg)


prefix = "docs/adr/"
files = (git("ls-files", "-z", prefix).split("\0") if args.staged else
         [prefix+p.name for p in (root/prefix).glob("*.md")])
records = {p for p in files if re.fullmatch(r"docs/adr/[0-9]{4}-[a-z0-9-]+\.md", p)}
check(prefix+"README.md" in files,"Stage the ADR index first.")
index = read(prefix+"README.md")
ids = set()
check(records, "No records found.")
for p in sorted(records):
    name = Path(p).name
    key = "ADR-" + name[:4]
    check(key not in ids, f"Duplicate ID {key}")
    ids.add(key)
    body = read(p)
    check(f"[{key}]({name})" in index, f"Index {key} in README.md")
    check(body.startswith("# "+key+" "), f"Incorrect title in {name}")
    check(re.search(r"^Status (Proposed|Accepted|Rejected|Superseded) *$", body, re.M), f"Invalid status in {name}")
    stamp = re.search(r"^Date (\d{4}-\d\d-\d\d) *$", body, re.M)
    check(stamp, f"Missing date in {name}")
    date.fromisoformat(stamp[1])
    for section in ("Context","Decision","Alternatives","Evidence","Consequences"):
        check(re.search(r"^## "+section+r"\s+(?!#)\w", body, re.M), f"Missing {section} in {name}")
if args.staged:
    changed = set(git("diff","--cached","--name-only","--diff-filter=AM","-z").split("\0"))
    check(changed & records, "Add or update a numbered decision record in this commit.")
    patch = git("diff","--cached","--no-color","--unified=0","--",*sorted(changed & records))
    check(any(line.startswith("+") and not line.startswith("+++") and len(line.strip())>20
              for line in patch.splitlines()), "Add a substantive decision or evidence entry.")
print(f"Verified {len(records)} decision records.")
