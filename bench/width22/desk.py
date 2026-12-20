"""Single-author repair broker. Captures public events, with no oracle feedback."""
import json
from pathlib import Path
import subprocess
import sys

home = Path(__file__).resolve().parent
sid, action, *args = sys.argv[1:]
number = int(sid)
assert 1 <= number <= 8
variant = "base" if number in (1, 4, 6, 7) else "next"
case = json.loads((home / "cases.json").read_text())[(number-1)//4]
cwd = home / "work" / sid
cwd.mkdir(exist_ok=True, parents=True)
log = cwd / "events.json"
events = json.loads(log.read_text()) if log.exists() else []
assert not events or not events[-1]["done"]


def run(*arguments):
    result = subprocess.run([home/variant/"rill", *arguments], cwd=cwd,
                            capture_output=True, text=True)
    return result.returncode, result.stdout + result.stderr


def check(text):
    (cwd/"edit.rk").write_text(text)
    return run("check","edit.rk","--against","contract.rk")


done = False
request = f"python3 work/width22/desk.py {sid} {action}"
if action == "start":
    assert not events
    (cwd/"contract.rk").write_text(case["base"])
    skill = (home/"base/skills/rillasm/SKILL.md").read_text()
    status, diagnostic = check(case["edit"])
    assert status == 1
    reply = skill + case["task"] + "\nedit.rk\n" + case["edit"] + diagnostic
elif action == "sig":
    assert events and not any(e["action"] == "sig" for e in events)
    status, reply = run("sig","contract.rk","--only",case["name"])
    assert not status
else:
    assert events and action == "send" and len(args) == 1
    line = args[0]
    assert len(line.splitlines()) == 1
    request += " '" + line + "'"
    text = "".join(line + "\n" if row.startswith(case["name"]+"(") else row
                   for row in case["edit"].splitlines(keepends=True))
    status, reply = check(text)
    done = status == 0 or any(e["action"] == "send" for e in events)
events.append(dict(action=action, request=request, reply=reply, done=done))
log.write_text(json.dumps(events, indent=2)+"\n")
print(reply, end="")
