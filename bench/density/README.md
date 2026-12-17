# Agent syntax comparison

See [ADR-0011](../../docs/adr/0011-agent-first.md), the [research notes](research.md), [syntax](../../agent/README.md) and [ledger](../../docs/LEDGER.md). The base is 9bc3706. The dense front end uses the existing checked compiler. Loading and authoring are different questions.

Run in the checkout containing the experiment with js-tiktoken 1.0.21 available. The mechanical comparison measures each complete file, sums token counts and compares assembler SHA-256 per target. The five substitutions labeled keywords or calls count lexical controls only. They are excluded from the compiled set. The compiler tests cover both alphabets and literal handling.

```sh
python3 -B bench/density/corpus.py | node bench/density/count.cjs > /tmp/rd-count.json
node bench/density/trial/score.cjs > /tmp/rd-score.json
python3 -B bench/density/trial/replay.py
```

The [pilot](trial/brief.md) used six fresh contexts of the same available model. Only the assigned directory, brief, card, edit source and submission command were allowed. No agent had inherited conversation or access by instruction to evaluator feedback, other authors or development files. The filesystem was shared. Order ABC or CBA was assigned in the launch prompt, with one of each per format. The wrapper enforced the attempt cap and locked the first public pass. It did not enforce order or prevent file tampering. All packets were checked against [pre-trial hashes](trial/freeze.json). The supplied C program passes the public example, so the repair needs the hidden cases. The three authors per round received the same public feedback rules. The two authors of each dense format used exactly the same spelling per task. The study does not estimate cross-model variation or the relative difficulty of repairing compiler errors.

The raw [submission archive](trial/submissions.json) stores complete sources, feedback and assembly hashes. The protocol enumerates 45 inputs per task and scores every submitted revision against independent Python functions. [Scoring](trial/score.cjs) counts the supplied brief, exact card, supplied repair input, every submitted file and feedback including LF. Reloading the card for each task is a sensitivity analysis. The launcher, hidden model activity and shell traffic are outside this proxy. The pilot has six independent contexts, with correlated tasks within a session. The historical adapter had an implicit output-path hazard in its CLI, unused by the trial. A post-trial fix protects the input and resolves alias collisions. Replay uses a temporary copy and a minimal reverse diff for exact verification of the original hashes. Use the installed GCC version recorded in the ledger for byte-identical assembly. Replay requires the repository history and the patch utility.
