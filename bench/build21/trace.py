"""One instrumented Python compiler invocation, run in isolated mode."""
import sys
from time import perf_counter_ns as clock

stamps = {}
started = clock()
sys.path.insert(0,sys.argv.pop(1))
import cli
stamps["frontend_import"] = clock()-started
started = clock()
import subprocess
stamps["process_import"] = clock()-started


def instrument(module, name, key):
    function = getattr(module,name)

    def timed(*args, **kwargs):
        start = clock()
        value = function(*args, **kwargs)
        stamps[key] = clock()-start
        return value

    setattr(module,name,timed)


instrument(cli,"source","read")
instrument(cli,"parse","parse_check")
instrument(cli.emit,"c_source","emit_c")
instrument(subprocess,"run","gcc")
status = cli.main(sys.argv[1:])
assert status==0
for key, elapsed in stamps.items():
    print(key,elapsed)
