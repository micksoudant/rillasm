# Blind interface pilot

Use the Git revision introducing this directory for the candidate, and c52d113 for the control. Four fresh contexts got the same brief, an eight-call limit and separate directories on a shared filesystem. Packets 0 and 3 got a manifest, sibling dependency and the new skill. Packets 1 and 2 got the earlier skill with the same helper inline. Both had the same broken argument types and order. The helper must be unchanged. This compares packages, including the structure of the application. It cannot isolate a single language feature.

From the repository root with Node and js-tiktoken 1.0.21, use a fresh temporary path.

```sh
d=$(mktemp -d)
python3 -B bench/edit/prepare.py "$d" > "$d/identities"
diff bench/edit/freeze.jsonl "$d/identities"
node bench/edit/count.cjs "$d"
```

The counter verifies file hashes before using the recorded calls. To repeat the trial with new agents, give each only its packet and direct it to brief.txt and skill/SKILL.md. The launcher logs each compiler invocation and current main.rill. After completion run `python3 -B bench/edit/score.py "$d"` to compile the distinct snapshots and evaluate 13 cases each. Check the original helper and packet files for modifications. Trials are isolated by instruction, without filesystem enforcement.

The cost proxy charges the entire brief, original main, skill card and reported reference and project reads once each. It adds full distinct edited files, compiler commands and feedback. Recorded absolute paths become PACKETS. Repeated reads, other tool messages, prompts, model output outside submitted code and caching are unmeasured. Full-file edits can overcharge patch tools. All observed new drafts succeeded on the first attempt. The zero in packet 3 is the unchanged broken input observed during symbol inspection. Elapsed milliseconds count compiler subprocesses including their executed programs only. The agents chose their own additional tests. This is a feasibility pilot on one task, with no total cost or confidence claim.

Use the current prepare.py to recreate the originals from Git c52d113 and aca06e3. To replay the two follow-up packets, append --lean to prepare.py, count.cjs and score.py, with a new scratch directory. Compare initial file hashes with lean-freeze.jsonl. These packets use the same project and compiler as packets 0 and 3. Only SKILL.md changes. The two authors reported direct reads of brief.txt, skill/SKILL.md and main.rill plus a symbol query, which the proxy counts as tool traffic. Editing the guidance after seeing the task makes this exploratory. Replicate on different tasks before generalizing.
