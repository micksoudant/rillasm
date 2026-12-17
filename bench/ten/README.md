# Ten-task pilot

The [decision](../../docs/adr/0019-ten-tasks.md) and [manifest](freeze.json) freeze the experiment before collection. Each of three blocks contains ordinary RillASM, ASCII, Han, Rust 2021, Go and 0.2.1 in that order. Each author receives a fresh context and only a dedicated directory, one read and access to its submission command. Task order differs by block. The experiment is blind by instruction, with a shared filesystem. It does not enforce a security boundary. Run only trusted submissions in a disposable environment. The wrappers inherit the local toolchain configuration and stay outside Git.

Each task gets three public examples, seventeen hidden examples and a separate 2 MiB speed fixture. All must match status and output bytes. Require ≤4096-byte streaming reads and bounded storage in tasks 3 and 4, actual flag use in task 10, fixed signatures, and no alternate file access. Inspect submitted source for requirements outside byte tests. Check every submission, including public failures. Never send hidden feedback. Missing tasks fail, with a maximum of eight drafts per task. Repeated packets and identical source across contexts are retained. The parser accepts a complete batch of numbered submissions. Time starts with delivery of the packet, so later tasks include earlier work and feedback. There is no wall-clock contest.

| IDs | Work |
|---|---|
| 1–2 | New wrapping checksum and little-endian rotation |
| 3–4 | New streaming digit-run counter and byte delta encoder |
| 5 | Repair truncated and invalid frames |
| 6 | Add a sibling transformation module |
| 7–8 | Repair grayscale rendering and an in-place dependency |
| 9–10 | Repair record aggregation and two-layout updates |

The primary comparison covers 30 attempts per format. The 0.2.1 subset covers 21, omitting tasks 6, 9 and 10. Only tasks 3 and 4 require the whole CLI. The others measure the function or module supplied by the author. Timing includes the frozen caller. Equivalent reference spellings must produce identical per-target assembly. Independent drafts can use different algorithms. Do not attribute timing differences to a spelling without comparable code.

The [cost analysis](metrics.py) charges one packet, including the assigned card, all initial code and examples, plus every submitted source and returned feedback. Fields are encoded separately using o200k_base and cl100k_base. Divide by the number of final solutions passing all checks. Zero successes cannot win. Repeated context, orchestration, tool wrappers, internal work, cache hits, unsubmitted edits and actual model usage are unavailable. Account for the longer current packet on the historical subset. Compute uncertainty by resampling whole authors, keeping the tasks fixed. Three authors give very little precision. Compare the direction and spread of results, including the loss cases.

Use Linux x86-64, Python 3.10+, Node with js-tiktoken, GCC, Go, Rust and the [ARM tools](../../docs/PLATFORMS.md). Match the recorded compiler versions. Set up an absolute temporary directory outside the tree. From the repository root run the following.

```sh
export OLD="$scratch/old" GOCACHE="$scratch/gocache" GOAMD64=v1 GOTOOLCHAIN=local GOTELEMETRY=off GOPROXY=off
mkdir -p "$OLD"
git archive c52d113 rill skills | tar xf - -C "$OLD"
python3 -B bench/ten/freeze.py > "$scratch/manifest.json"
cmp "$scratch/manifest.json" bench/ten/freeze.json
python3 -B bench/ten/study.py prepare "$scratch/packets"
```

For each fresh context assign one directory. Run ./read once followed only by ./submit with source on stdin. The [packet generator](spec.py) includes the command format. Use a new directory for new trials. Keep the original data immutable.

```sh
python3 -B bench/ten/study.py collect "$scratch/packets" > "$scratch/live.json"
python3 -B bench/ten/study.py score "$scratch/live.json" > "$scratch/native.json"
python3 -B bench/ten/study.py arm "$scratch/native.json" > "$scratch/answers.json"
python3 -B bench/ten/metrics.py "$scratch/answers.json"
taskset -c 6 python3 -B bench/ten/timing.py --answers "$scratch/answers.json"
```

The timing script uses warm dependencies, one warm-up, three shuffled builds per correct final solution in fresh directories, seven shuffled fresh process runs after warm-up, regular files and a separate peak RSS probe. It includes expansion, staging and linking. Go can reuse cached packages. For every task report the median across authors of individual medians. Ratios divide peer time by RillASM time. Separate failure counts accompany conditional timings. Benchmark on native hardware only.

## Results and replay

See [measurements and limitations](../../docs/LEDGER.md), [drafts](answers.json), [token scores](metrics.json), [timings](timing.json) and [the historical rerun](repeat.json). The experiment used 88cd4d8. All authors received the same instruction to work only in the assigned directory, run ./read once, submit via a quoted heredoc, fix public failures and return only the final count. No prior conversation was passed. The task orders matched the packets. One author supplied all ten answers in one batch per context, or seven on 0.2.1. Independent review found 124 distinct texts among 171 drafts. Rust's standard streams may buffer internally. The 4096-byte limit applies to application reads. Error policies for failed streams differ and are outside the study.

For exact replay keep the saved JSON files and use the compiler and trial scripts from 88cd4d8. Use the environment above. The score and arm commands also accept the saved answers as input. Rerun against the original reviewed submissions, then compare the JSON. The rerun script outside this directory pairs the same historical answer with each compiler and checks all output bytes.

```sh
python3 -B bench/ten/study.py score bench/ten/answers.json > "$scratch/host.json"
python3 -B bench/ten/study.py arm "$scratch/host.json" > "$scratch/replay.json"
cmp "$scratch/replay.json" bench/ten/answers.json
python3 -B bench/ten/metrics.py --check bench/ten/metrics.json
taskset -c 2 python3 -B bench/ten_repeat.py
python3 -B tools/check_evidence.py
```
