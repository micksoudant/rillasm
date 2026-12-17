set -eu
export revision=302f3dc9f9ee5cb8161bd68920822dc109b7922a
export D="$scratch/replay" PKG="$scratch/relocated package/rillasm-1.1.0"
: "${OLD_PKG:?Set OLD_PKG to a verified 1.0.1 extraction}"
mkdir -p "$D/tests" "$D/game"
git archive "$revision" | tar xf - -C "$D/tests"
python3 -B - <<'PY'
import os,json,shutil
from pathlib import Path
src=Path(os.environ["PKG"])
dst=Path(os.environ["D"])/"tests"
for p in json.loads((src/"MANIFEST.json").read_bytes())["files"]:
    f=dst/("INSTALL.md" if p=="README.md" else p)
    assert f.read_bytes()==(src/p).read_bytes(),p
    shutil.copy2(src/p,f)
PY
(cd "$D/tests" && python3 -B -m unittest discover -s tests -v) > "$D/suite.log" 2>&1
tail -5 "$D/suite.log"
mkdir "$D/peers"
git archive "$revision" agent bench/bitmap bench/surface/check.py bench/startup/compat.py bench/density/count.cjs | tar xf - -C "$D/peers"
cp -a "$PKG/rill" "$PKG/skills" "$PKG/apps" "$PKG/examples" "$D/peers/"
sed -i 's/ProcessPoolExecutor/ThreadPoolExecutor/g' "$D/peers/bench/surface/check.py"
python3 -B "$D/peers/bench/surface/check.py" > "$D/results.json"
cmp "$D/results.json" bench/surface/results.json
python3 -B "$D/peers/bench/bitmap/probe.py" > "$D/bitmap.json"
cmp "$D/bitmap.json" bench/bitmap/results.json
python3 -B "$D/peers/bench/startup/compat.py" "$OLD_PKG" > "$D/compat.json"
cmp "$D/compat.json" bench/surface/compat.json
echo machine-ok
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
echo history-ok

python3 -B bench/stable/receipt.py "$D" "$revision" 1.1.0 > "$D/replay.json"
cmp "$D/replay.json" bench/releases/1.1/replay.json
(
export SHORT="$D/short"
mkdir "$SHORT"
cp -a "$PKG/rill" "$PKG/skills" "$SHORT/"
cp "$SHORT/skills/rillasm/SHORT.md" "$SHORT/skills/rillasm/SKILL.md"
export PKG="$OLD_PKG"
for m in astra sol; do
    d=bench/transfer/$m
    python3 -B bench/transfer/study.py replay "$d/answers.json" > "$D/$m-transfer.json"
    cmp "$D/$m-transfer.json" "$d/scores.json"
    echo "$m transfer-ok"
done
)
(
export SHORT="$PKG" PKG="$OLD_PKG"
for m in astra sol; do
    d=bench/blueprints/followup/$m
    python3 -B bench/blueprints/experiment.py --followup replay "$d/answers.json" > "$D/$m-scores.json"
    cmp "$D/$m-scores.json" "$d/scores.json"
    python3 -B bench/blueprints/experiment.py --followup metrics "$d/answers.json" "$d/scores.json" > "$D/$m-metrics.json"
    cmp "$D/$m-metrics.json" "$d/metrics.json"
done
)
