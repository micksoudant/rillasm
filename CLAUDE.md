# RillASM

@AGENTS.md

**Every change requires an ADR.** Read [project rules](AGENTS.md), the [ADR index](docs/adr/README.md) and [delivery plan](docs/adr/0008-delivery.md) first. Record the decision, alternatives, evidence and consequences in the same commit, including experiments and project administration.

Use `./rill check file.rill --json` for diagnostics. Run `python3 -B -m unittest discover -s tests -v` and relevant app checks. Never run .rill as Python. The compiler lives in `skills/rillasm/scripts`.

Preserve the [public release and attribution policy](docs/adr/0033-public.md). External contributors use forks and pull requests. Maintainers push tested, accepted work to `origin/main` and verify the remote hash. Temporary branches are for comparisons. Merge improvements back into main and record rejected alternatives in an ADR.

[ADR-0015](docs/adr/0015-syntax-gate.md) puts base syntax, assembly coverage and demo correctness ahead of additional tooling. Keep alternative spellings experimental until the agent and ABI checks pass.

Apply [ADR-0042](docs/adr/0042-agent-priority.md). Favor reliable agent comprehension and minimal total token cost. Keep human-oriented formatting optional.
