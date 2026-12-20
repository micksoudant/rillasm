"""One local RillASM batch process per context, for sequential build jobs."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess


@contextmanager
def batch():
    """Yield a callable that returns one CLI batch reply per request.

    Use trusted paths and tools. Keep the working directory fixed. Check
    reply["ok"] before consuming any output. An individual failure does
    not end the session. A rejected obj input keeps the prior object.
    """
    launcher = Path(__file__).resolve().with_name("rill")
    with subprocess.Popen([launcher, "batch"], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, text=True, encoding="utf-8") as process:
        failed = False

        def job(*args):
            nonlocal failed
            line = json.dumps([os.fspath(arg) for arg in args])
            process.stdin.write(line + "\n")
            process.stdin.flush()
            response = process.stdout.readline()
            if not response:
                raise RuntimeError("RillASM closed the batch before replying")
            reply = json.loads(response)
            failed |= not reply["ok"]
            return reply

        yield job
        process.stdin.close()
        status = process.wait()
        if status != int(failed):
            raise RuntimeError(f"Unexpected RillASM batch exit {status}")
