# Verify RillASM 1.0.0

[ADR-0032](../../docs/adr/0032-stable.md) pins source revision `097c1862f249a22bdb49019d3481ac073d72ed42`. The later evidence commits extend the development repository. The archive contains the installation guide as README.md. See the [package receipt](../releases/1.0.0.json) and [ledger](../../docs/LEDGER.md).

## Replay

Follow the [two-build check](../releases/README.md) in a subshell with revision set to the full hash and scratch to a fresh absolute directory. Return to this repository. Use the [standalone replay prerequisites](../replay/README.md) and [surface tools](../surface/README.md). Define D as another fresh absolute directory. Use the versions and ISA features in the evidence for exact comparisons. Executing these commands builds and runs native programs.

```sh
set -eu
PKG="$scratch/relocated package/rillasm-1.0.0"
mkdir -p "$D/before" "$D/peers" "$D/game" "$D/tests"
git archive 851f83a rill skills | tar xf - -C "$D/before"
git archive "$revision" agent bench/repair bench/ten bench/portfolio.py bench/jpeg/rss.c bench/bitmap bench/surface/check.py bench/density/count.cjs | tar xf - -C "$D/peers"
cp -a "$PKG/rill" "$PKG/skills" "$PKG/apps" "$PKG/examples" "$D/peers/"
sed -i 's/ProcessPoolExecutor/ThreadPoolExecutor/g' "$D/peers/bench/surface/check.py"
python3 -B "$D/peers/bench/surface/check.py" > "$D/results.json"
python3 -B "$D/peers/bench/bitmap/probe.py" > "$D/bitmap.json"
cmp "$D/bitmap.json" bench/bitmap/results.json
python3 -B bench/startup/compat.py "$D/before" > "$D/compat.json"
python3 -B bench/replay/history.py "$PKG" > "$D/history.json"
python3 -B bench/replay/probes.py "$PKG" > "$D/probes.json"
python3 -B bench/replay/trial.py replay "$PKG" bench/replay/answers.json > "$D/scores.json"
cmp "$D/scores.json" bench/replay/scores.json
python3 -B bench/replay/drafts.py "$PKG" > "$D/drafts.json"
cmp "$D/drafts.json" bench/replay/drafts.json
git archive 821bf8d bench/rebuild apps/skylark.rill bench/sky/states.py | tar xf - -C "$D/game"
ln -s "$PKG" "$D/game/package"
python3 -B bench/guide/testmode.py "$D/game" > "$D/live-input.json"
cmp "$D/live-input.json" bench/guide/testmode.json
python3 -B bench/stable/receipt.py "$D" > "$D/receipt.json"
cmp "$D/receipt.json" bench/stable/receipt.json
```

The packaged surface check used threads in the disposable harness to avoid host process-pool restrictions. The assembly and token checks are unchanged. The [receipt](receipt.json) compares seven reports byte by byte before hashing them. Only the expected compiler version in history and probes and the installed revision in history change. The replay uses the three fresh 0.9 sessions, with no additional recruitment. The historical game inputs and known failed draft remain part of the test.

For the [regression log](suite.txt), export the exact Git tree to D/tests. Verify and overlay all 67 packaged files, mapping the installation guide back. Test names and outcomes must match. Elapsed time varies.

```sh
export D PKG
git archive "$revision" | tar xf - -C "$D/tests" && python3 -B - <<'PY'
import os, json,shutil
from pathlib import Path
src=Path(os.environ["PKG"])
dst=Path(os.environ["D"])/"tests"
for p in json.loads((src/"MANIFEST.json").read_bytes())["files"]:
    f=dst/("INSTALL.md" if p=="README.md" else p)
    assert f.read_bytes()==(src/p).read_bytes(),p
    shutil.copy2(src/p,f)
PY
(cd "$D/tests" && python3 -B -m unittest discover -s tests -v) > "$D/suite.log" 2>&1
```

## Measure

Use [the historical compiler and Go settings](../ten/README.md) including OLD, and [the repair prerequisites](../repair/README.md). Keep the machine idle, use a single available logical CPU, disable optional RillASM caching and run serially. The ten tasks time all passing final drafts on 2 MiB fixtures. Repair includes compiler diagnostics, two changed builds, an unchanged build and a fresh build for the same final program, plus execution on 3 MiB. Use the raw files for per-author samples, median absolute deviations, fixture hashes and host details. Compare distributions and output hashes across runs. Exact timing equality is not expected.

```sh
taskset -c 6 python3 -B "$D/peers/bench/ten/timing.py" > "$D/ten.json"
for file in timing repeat
do
    taskset -c 6 python3 -B "$D/peers/bench/repair/timing.py" bench/repair/answers.json bench/repair/scores.json > "$D/$file.json"
    echo "$file complete"
done
python3 -B tools/check_evidence.py
```

The audit checks the committed [ten tasks](ten.json), [repair run](timing.json) and [repeat](repeat.json). The token studies were collected before 1.0 and cover only the visible traffic in their respective protocols. All timings here use x86-64.
