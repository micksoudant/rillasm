# ADR-0090 — Offer an optional Python build client in 2.1

Date 2026-12-20

Status Accepted

## Context

The [build profile](0089-build-profile.md) for [issue 50](https://github.com/micksoudant/rillasm/issues/50) found that restarting batch mode for every edit lost most of its benefit. The existing protocol requires a caller to flush each line, associate one reply with each request and interpret final status after a rejected input. [ADR-0088](0088-release-gates.md) requires independent author evidence and preserved Linux x86-64 behavior.

## Decision

Add [rillbuild.py](../../rillbuild.py) at the checkout root for Python 3.10+ scripts. Each context starts a single local compiler in the caller's working directory. Call the returned function sequentially with batch CLI arguments. Inspect each reply before using outputs. The client treats status 1 after a job error as expected, rejects invalid replies and prevents further use after an interrupted exchange. Drain late replies during cleanup. The compiler stays unchanged apart from version reporting. Include the optional ABI guide and client in the [2.1.0 release](../releases/2.1.0.md). Gate publication on the complete extracted suite, original contract fixtures, archive example, ADR checks, independent review, clean main and remote verification.

## Alternatives

Raw JSON lines remain available to any language. The [experiment](../../bench/batch21/README.md) compares ordinary process-per-object calls with the optional client. It cannot rank competing persistent clients. A daemon, object cache or new syntax would add complexity without addressing a demonstrated need. The Python adapter uses the existing subprocess boundary. A future readable Rust compiler can preserve the protocol. Retain the Python compiler for differential checks.

## Evidence

Before author recruitment, fixed manifest SHA-256 `d7e31b140f2e7464a0e332a5187a7eb66510eb0ade795b170a676150e8e41ff9`. Two valid controls passed and eight faulty callers failed. All eight first attempts passed independent edit and C checks. The module lowered total visible tokens per correct script in both encodings and both tasks. Successful five-request scripts ran faster on one host. The [ledger](../LEDGER.md) preserves the raw and final comparisons, feedback, memory and exclusions.

A reviewer interrupted a read, caught the timeout and reproduced a stale success on the next request. The frozen prototype was unsuitable for release. Mark a request pending before the first write and clear it only after a validated response. [Tests](../../tests/test_batch_client.py) cover interruption, missing and malformed inputs, recovery, stale outputs, unexpected exit, caller exceptions and successful contexts. The reviewer repeated both caught and propagated interruptions with no leaked child or stderr. The exact final implementation replayed all eight author submissions with the unmodified tagged compiler.

## Consequences

The [2.x promise](../STABILITY.md) remains in force. No change to syntax, arithmetic, ABI or basic commands. The client is optional tooling. Use one sequential caller, trusted local projects and a stable working directory and toolchain. A compilation failure is recoverable. After transport interruption, discard the context and verify outputs before reuse. No automatic retries or guarantee of cancellation. Retire both briefs. Continue with 2.2 only after verifying the release.

### 2026-12-20 · Release candidate

The first staged archive passed the five unchanged contract tests, client tests and documented example. Two of 175 full-suite cases failed on hardcoded 2.0.0 version expectations. Update the standalone expectation to 2.1.0 and mutate a same-length banner prefix in the cache invalidation test. Preserve byte size and timestamp. The original stable fixtures, launcher and baseline evidence are unchanged. Independent reviewers checked the artifacts and scripted object hashes. Update the README to use the included checker and record the 2.1 decision on the roadmap.

Independent review confirmed the cache and version tests retain their original purpose. The corrected checkout passed all 175 tests without skips. The README counter and release batch example passed. The compiler diff against v2.0.0 consists solely of the version banner. Recheck the commit archive before publishing.
