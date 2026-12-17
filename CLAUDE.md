# RillASM

@AGENTS.md

**Every change requires an ADR.** Read [project rules](AGENTS.md), the [ADR index](docs/adr/README.md) and [delivery plan](docs/adr/0008-delivery.md) first. Record the decision, alternatives, evidence and consequences in the same commit, including experiments and project administration.

Use `./rill check file.rill --json` for diagnostics. Run `python3 -B -m unittest discover -s tests -v` and relevant app checks. Never run .rill as Python. The compiler lives in `skills/rillasm/scripts`.

Keep the repo private. Push tested, accepted work to `origin/main` and verify the remote hash. Temporary branches are for comparisons. Merge improvements back into main and record rejected alternatives in an ADR.
