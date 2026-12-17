"""Supplement the frozen study with scripted --test input on both targets."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BASE = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(BASE / "bench/rebuild"))
import oracle
import screen
import verify


def programs():
    yield "original", (BASE / "apps/skylark.rill").read_text()
    for group, directory in [("prior", HERE.parent / "rebuild"), ("guide", HERE)]:
        answers = json.loads((directory / "answers.json").read_text())
        for author, attempts in answers.items():
            yield group + "-" + author, attempts[-1]["source"]


def scripts():
    yield "idle", bytes(160) + b"\x01"
    keys = bytearray(160)
    keys[12:21] = bytes([4, 4, 0, 0, 4, 0, 2, 2, 0])
    yield "live", bytes(keys) + b"\x01"
    yield "quit", bytes(5) + b"\x05"


def replay():
    sources = dict(programs())
    before = sources["guide-one"]
    old = "if test:key=2 if frame%32<12 else 0"
    if before.count(old) != 1:
        raise ValueError("unexpected draft")
    sources["repair"] = before.replace(old, "if test and frame%32<12:key=2")
    cases = dict(scripts())
    expected = {}
    for name, keys in cases.items():
        forced = bytes(k if k & 1 or i % 32 >= 12 else 2 for i, k in enumerate(keys))
        expected[name] = dict(frames=len(keys)-1, sha256=oracle.digest(oracle.flights(forced)))

    # The original polls once more before stopping. Return a non-quit mask
    # after 160 presentations so an unbounded loop cannot pass on a sentinel.
    # A quit on a forced frame must stop immediately. _stream checks byte count.
    stub = screen.DISPLAY.replace("script[next_event] || fflush", "(next_event<160 && script[next_event]) || fflush")
    stub = stub.replace("pending=!(event&1);", "if (next_event==161) return 0; pending=!(event&1);")
    stub = stub.replace("clock_ns+=n;", "_Exit(94);")
    stream = screen._stream

    def test_stream(cmd, cwd, script, expected):
        return stream([*cmd, "--test"], cwd, script, expected)

    results = {}
    with patch.object(screen, "DISPLAY", stub), patch.object(screen, "_stream", test_stream):
        for label, src in sources.items():
            results[label] = {}
            for target in ("x86-64", "aarch64"):
                frames = screen.plays(src, target, BASE / "package", [(s, None) for s in cases.values()])
                results[label][target] = dict(zip(cases, frames, strict=True))
    failures = [(name, cpu, case) for name, runs in results.items() for cpu, frames in runs.items()
                for case, result in frames.items() if result != expected[case]]
    if failures != [("guide-one", cpu, "live") for cpu in ("x86-64", "aarch64")]:
        raise ValueError(failures)
    score = verify.score(sources["repair"], BASE / "package")
    if not score["passed"]:
        raise ValueError(score)
    return dict(sources={k:oracle.sha(v.encode()) for k,v in sources.items()}, expected=expected,
                results=results, failures=failures, repair=score)


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
