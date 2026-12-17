# ADR-0001 — Record every project change

Date 2026-12-17

Status Accepted

## Context

Agent sessions are transient. Source diffs alone do not explain why a design, experiment, benchmark, naming choice or management rule exists. The project owner requires everything to be written into architecture decision records.

## Decision

A substantive ADR change accompanies **every change**. This includes code, tests, documentation, planning, benchmark runs, rejected experiments, scope changes, tools, repository administration and release decisions. Keep detailed supporting artifacts in versioned files and summarize and link them here. Do not copy secrets or private conversations into records. Add dated evidence to an existing decision or add a new indexed ADR. Never rewrite a past result to imply it was known earlier. Use Proposed, Accepted, Rejected or Superseded. Each change of direction gets a successor and backlink.

## Alternatives

A changelog loses alternatives. An issue-only process leaves clones without history. A record per line creates noise. Group closely related changes into a coherent decision with dated entries.

## Evidence

The initial eight records reconstruct the pre-repository prototype and project setup. The hook checks staged ADR content, ID, status, sections, date and index membership. It rejects a code-only commit. The documented workflow and both agent instruction files apply the same rule.

## Consequences

Fresh clones need local hook activation. Reviewers check that records are accurate. Metadata checks cannot detect a misleading explanation. The project maintainer owns the policy and reviews exceptions as new ADRs.
