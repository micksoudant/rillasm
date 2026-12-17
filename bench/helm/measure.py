"""Time the release renderer and two controls. Run after building the Linux game."""
from pathlib import Path
import json
import re
import shutil
import statistics
import subprocess as sp
import tempfile

root = Path(__file__).resolve().parents[2]
game = root / "demos/last-berth"
modes = ["c-mix", "inline", "object"]
results = {k: [] for k in modes}


def run(*args):
    return sp.check_output(args, cwd=out, text=True).strip()


with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    run(root/"rill", "header", game/"pigment.rk", "--inline", "-o", "pigment.h")
    run(root/"rill", "header", game/"rules.rk", "--inline", "-o", "rules.h")
    flags = run("pkg-config", "--cflags", "--libs", "sdl2", "cairo").split()
    for mode in modes:
        src = game
        link = []
        if mode == "c-mix":
            # Restore the two original C expressions only in the temporary copy.
            src = out
            for path in game.glob("*.h"):
                shutil.copy(path, out)
            shutil.copy(game/"linux.c", out)
            p = out/"watercolor.h"
            s = p.read_text()
            p.write_text(s[:s.index("        U rb = rill_pigment")] + """
        U rb = (((a & 0xff00ff) * 7 + (b & 0xff00ff) * 3 +
                 (c & 0xff00ff) * 2 + (d & 0xff00ff) * 4) >> 4) & 0xff00ff;
        U green = (((a & 0xff00) * 7 + (b & 0xff00) * 3 +
                    (c & 0xff00) * 2 + (d & 0xff00) * 4) >> 12) & 255;
""" + s[s.index("        int rim ="):])
        if mode == "object":
            run(root/"rill", "header", game/"rules.rk", "-o", "rules.h")
            run(root/"rill", "obj", game/"rules.rk", "-o", "rules.o")
            link.append("rules.o")
        run("cc", "-I.", "-std=c11", "-O3", "-ffp-contract=off", src/"linux.c",
            *link, *flags, "-lm", "-o", mode)
        for i, actions in enumerate(["", "400", "11110001-", "111100000000"]):
            snap = out/f"{mode}-{i}.png"
            run("./"+mode, "--input", "7", actions, snap)
            if snap.read_bytes() != (out/f"c-mix-{i}.png").read_bytes():
                raise RuntimeError(f"Different pixels for {mode} at {actions}")
    for i in range(6):
        order = modes[i%3:] + modes[:i%3]
        for mode in order[::-1] if i >= 3 else order:
            lines = run("./"+mode, "--bench").splitlines()
            if [s.split()[-1] for s in lines[:2]] != ["31557651","2763998053"]:
                raise RuntimeError(lines)
            results[mode].append([float(re.search(r"(\d+\.\d+) ms", s)[1]) for s in lines])
    print(json.dumps(results, indent=2))
    for mode, samples in results.items():
        for label, series in zip(["rules", "replays", "cold", "warm"], zip(*samples)):
            print(mode, label, statistics.median(series), min(series), max(series))
