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
        pending = False

        def job(*args):
            nonlocal failed, pending
            if pending:
                raise RuntimeError("Interrupted batch exchange. Start a new batch.")
            line = json.dumps([os.fspath(arg) for arg in args])
            # Replies are positional. Never reuse a stream after a partial exchange.
            pending = True
            process.stdin.write(line + "\n")
            process.stdin.flush()
            response = process.stdout.readline()
            if not response:
                raise RuntimeError("RillASM closed the batch before replying")
            reply = json.loads(response)
            if not isinstance(reply, dict) or type(reply.get("ok")) is not bool:
                raise RuntimeError("Invalid RillASM batch reply")
            failed |= not reply["ok"]
            pending = False
            return reply

        try:
            yield job
        finally:
            if pending:
                # Close input and drain any late reply before reaping the child.
                process.communicate()
        if pending:
            raise RuntimeError("Interrupted batch exchange. Start a new batch.")
        process.stdin.close()
        status = process.wait()
        if status != int(failed):
            raise RuntimeError(f"Unexpected RillASM batch exit {status}")
