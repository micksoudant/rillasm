"""Replay the ordinary interactive branch by substituting the packaged display API."""
import hashlib
import os
from pathlib import Path
import runpy
import selectors
import shutil
import subprocess as sp
import tempfile
import time

SKY = Path(__file__).resolve().parents[1] / "sky"
SCRIPT = bytes(runpy.run_path(str(SKY / "states.py"))["keys"]())
FRAMES = 672
SIZE = 480 * 270 * 4
DIGEST = "29630e9f9d499e71682356a7c0a0edf642f018299307901643b66e80a84c2e7c"

DISPLAY = r"""
static const char *script;
static unsigned opened, next_event, pending;
static uint64_t clock_ns;
__attribute__((destructor)) static void check_exit(void) {
    if (!opened || pending || script[next_event] || fflush(stdout)) _Exit(90);
}
static void rl_window(const char *title,uint64_t w,uint64_t h,uint64_t zoom) {
    if (opened || strcmp(title,"Skylark") || w!=480 || h!=270 || zoom!=2) _Exit(91);
    script=getenv("SKYLARK_INPUT");
    if (!script) _Exit(91);
    opened=1;
}
static uint64_t rl_keys(void) {
    if (!opened || pending || !script[next_event]) _Exit(92);
    uint8_t event=script[next_event++]-32;
    pending=!(event&1);
    return event;
}
static void rl_present(rl_buf img) {
    const size_t n=480*270*4;
    if (!pending || img.n<n || fwrite(img.p,1,n,stdout)!=n) _Exit(93);
    pending=0;
}
static inline uint64_t rl_ticks(void) {return clock_ns+=1000;}
static inline void rl_waitns(uint64_t n) {clock_ns+=n;}
"""


def _stream(cmd, cwd, script, expected):
    """Bound elapsed time even when a game stalls mid-frame or leaves stdout open."""
    if script is None:
        script = SCRIPT
        if expected is None:
            expected = DIGEST
        if len(script) != FRAMES+1:
            raise ValueError("unexpected gameplay script length")
    script = bytes(script)
    if len(script)<2 or not (script[-1]&1) or any(k&1 for k in script[:-1]) or max(script)>63:
        raise ValueError("invalid input script")
    # Keep argv and stdin untouched. Encode all six-bit key masks as printable ASCII.
    env = dict(os.environ, SKYLARK_INPUT="".join(chr(k+32) for k in script))
    frames = len(script)-1
    digest = hashlib.sha256()
    size = 0
    deadline = time.monotonic() + 60
    with sp.Popen(cmd, cwd=cwd, env=env, stdin=sp.DEVNULL, stdout=sp.PIPE, stderr=sp.DEVNULL) as game:
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(game.stdout, selectors.EVENT_READ)
                while True:
                    left = deadline - time.monotonic()
                    if left <= 0 or not selector.select(left):
                        raise ValueError("interactive timeout")
                    chunk = os.read(game.stdout.fileno(), 65536)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > SIZE * frames:
                        raise ValueError("extra interactive output")
                    digest.update(chunk)
            status = game.wait(timeout=max(0, deadline - time.monotonic()))
        finally:
            if game.poll() is None:
                game.kill()
    if status or size != SIZE * frames:
        raise ValueError(f"interactive exit {status}, received {size} bytes")
    if expected is not None and digest.hexdigest() != expected:
        raise ValueError(f"interactive frame mismatch {digest.hexdigest()}")
    return dict(frames=size // SIZE, sha256=digest.hexdigest())


def plays(src, target, compiler, cases):
    """Compare every presented pixel to the recorded gameplay digest, with no SDL dependency."""
    if target not in ("x86-64", "aarch64"):
        raise ValueError("unsupported replay target")
    root = Path(compiler).resolve()
    arm = target == "aarch64"
    cc = "aarch64-linux-gnu-gcc" if arm else "gcc"
    flags = ["-O3","-std=c11","-ffp-contract=off","-fno-semantic-interposition",
             "-fno-asynchronous-unwind-tables","-ffunction-sections","-fdata-sections",
             "-march=armv8-a" if arm else "-march=x86-64", "-Wl,--gc-sections"]
    if arm:
        flags.append("-static")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            c = sp.check_output([root/"rill","c","-","--target",target], cwd=d, input=src,
                                text=True, stderr=sp.PIPE, timeout=15)
            display = (root/"skills/rillasm/scripts/display.h").read_text()
            if c.count(display)!=1:
                raise ValueError("expected one packaged display implementation")
            c = c.replace(display, DISPLAY)
            exe = d/"play"
            sp.run([cc,*flags,"-x","c","-","-o",exe],cwd=d,input=c,text=True,
                   check=True, capture_output=True, timeout=30)
            runner = [shutil.which("qemu-aarch64-static") or "qemu-aarch64"] if arm else []
            results=[]
            for i,(script,expected) in enumerate(cases):
                try:
                    results.append(_stream([*runner,exe],d,script,expected))
                except ValueError as e:
                    raise ValueError(f"{target} script {i} {e}") from e
            return results
    except sp.TimeoutExpired as e:
        raise ValueError("interactive build or execution timeout") from e
    except sp.CalledProcessError as e:
        raise ValueError(f"interactive build failed with status {e.returncode}") from e
    except OSError as e:
        raise ValueError(f"interactive replay unavailable ({e.strerror})") from e


def play(src, target, compiler, script=None, expected=None):
    """Use the original 672-frame script and hash unless given a custom input."""
    return plays(src,target,compiler,[(script,expected)])[0]
