# ADR-0007 — Maintain a private user-owned repository and integrate on main

Date 2026-12-17

Status Accepted

## Context

The project owner requested private publication outside the organization and continuous integration of successful work.

## Decision

Use the GitHub user namespace, a private repository, a repository-local no-reply author address and main as the integration branch. Exclude binaries, temporary data, local configuration and credentials. Commit source, tests, supporting evidence and instructions together. Push and verify each completed unit. Temporary branches may isolate experiments. Merge accepted changes into main and record rejected hypotheses. Never silently force-push or overwrite another contributor's changes.

## Alternatives

Organization ownership was excluded. Public distribution has not been authorized. An unattended hook that pushes unreviewed content could publish incomplete work. Instead, the agent verifies each push and records blockers.

## Evidence

Before the first push, GitHub reported a private user-owned repository with no organization owner, one collaborator (the owner), and zero teams. Only project files are staged. The repository uses an HTTPS origin with the existing GitHub CLI credential helper supplied at push time.

## Consequences

An individual namespace is separate from organization ownership. The authenticated login still belongs to the account identified as a work account. Moving to a different account requires a separate later instruction. Check access again if ownership changes.

### 2026-12-17 — First integration checks

The initial project setup reached origin/main at 61ac90e. Application verification reached origin/main at 89039a3. Local Git uses the existing GitHub CLI credentials for this checkout. GitHub issue closures link back to the tested commits. Keep generated binaries and media outside source control apart from the static preview.

### 2026-12-17 — Public release

[ADR-0033](0033-public.md) supersedes the private visibility requirement. The owner clarified that the account is personal and also used for work. Maintain individual ownership and verified integration on main.
