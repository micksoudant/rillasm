# RillASM 1.1 agent efficiency

[ADR-0035](../../docs/adr/0035-agent-efficiency.md) sets the target. [Baseline](baseline.json) uses the 1.0.1 package and three previously recorded sessions. No new authors participated in this replay. The development and maintenance studies used different tasks and accounting rules. Never combine their totals.

Follow the [replay prerequisites](../replay/README.md). Use a fresh absolute scratch directory, the original public archive or a reconstruction and the project history. Set NODE_PATH for js-tiktoken 1.0.21 if needed. Run from the repository root with the documented Linux and AArch64 tools on PATH.

```sh
set -eu
mkdir -p "$scratch"
python3 -B tools/release.py create v1.0.1 "$scratch/base"
python3 -B tools/release.py verify v1.0.1 "$scratch/base"
tar xf "$scratch/base/rillasm-1.0.1.tar" -C "$scratch"
base="$scratch/rillasm-1.0.1"
python3 -B bench/replay/trial.py replay "$base" bench/replay/answers.json > "$scratch/scores.json"
cmp "$scratch/scores.json" bench/replay/scores.json
python3 -B bench/efficiency/profile.py "$base" baseline > "$scratch/profile.json"
cmp "$scratch/profile.json" bench/efficiency/baseline.json
python3 -B bench/ten/metrics.py --check bench/ten/metrics.json > /dev/null
python3 -B bench/repair/metrics.py bench/repair/answers.json bench/repair/scores.json > "$scratch/repair.json"
cmp "$scratch/repair.json" bench/repair/metrics.json
python3 -B tools/check_evidence.py
```

The [profiler](profile.py) charges each instruction, command, response and submitted edit once when visible. The open response already contains the skill, task and starter. The separate skill and reference counts are for diagnosis only. The three historical authors loaded no extra references. Assigned paths, shell syntax, unsubmitted work, model internals, caches, orchestration and billing metadata are unavailable. A replay holds drafts and command choices fixed, so it cannot detect whether a shorter skill causes more retries.

## Short response experiment

The [candidate entry](entry.md) is staged only in a test package. The [compact report](compact.json) replays the same edits, leaving the full symbol query mandatory even though the new diagnostic gives the signature. It updates instructions and command text to charge each -q option. The available reference list and complete starter are unchanged. The ordinary skill and schema 1 remain the compatibility control. Use a fresh directory, the CLI implementation at the experiment revision and the prerequisites above.

```sh
mkdir "$scratch/compact"
cp -a rill skills "$scratch/compact/"
cp bench/efficiency/entry.md "$scratch/compact/skills/rillasm/SKILL.md"
python3 -B bench/efficiency/profile.py "$scratch/compact" compact > "$scratch/short.json"
cmp "$scratch/short.json" bench/efficiency/compact.json
python3 -B bench/replay/trial.py replay "$PWD" bench/replay/answers.json > "$scratch/default.json"
cmp "$scratch/default.json" bench/replay/scores.json
python3 -B bench/startup/compat.py "$base" > "$scratch/compat.json"
cmp "$scratch/compat.json" bench/surface/compat.json
```

The cost comparison holds the three correct drafts fixed. Real sessions can request more guidance or submit more repairs. Only a separate blind trial can measure this. The Go and Rust baselines used different tasks and receive no ratio from this replay.

## Checked edits

From the same checkout with the installed 1.0.1 base, cross compiler, QEMU and tokenizer setup above, run the following.

```sh
python3 -B bench/efficiency/edits.py "$base" > "$scratch/edits.json"
cmp "$scratch/edits.json" bench/efficiency/edits.json
```

The [report](edits.json) covers all ordinary fixed-header functions from ten tasks and all ordinary submissions in the two-stage repair. Each command, response and stdin payload counts separately. Each chain starts with one inspection. Revision digits have fixed token length on both tokenizers. The whole-function column in the [ledger](../../docs/LEDGER.md) is source alone. The edit columns include a CLI guard with no equivalent in that column. No brief, test feedback, peer ratio or end-to-end benefit is inferred. Check each resulting file against the original harness reconstruction, compare assembly with 1.0.1 and execute public, hidden and speed inputs as correctness tests on both targets. No timings.
