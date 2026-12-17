# ADR-0022 — Preserve the selected input stream across readers

Date 2026-12-17

Status Accepted

## Context

The [storage review](0021-storage.md) found two input failures tracked in [issue 27](https://github.com/micksoudant/rillasm/issues/27). On 93d63a9 a record loop receiving the first batch of `first\nsecond` and exiting via break left no data for a second loop. Reading a byte with stdin A and selected file B produced 65 instead of 66. Record read-ahead belonged to the exiting loop. The byte primitive always used getchar on stdin.

## Decision

Make every RillASM reader observe the selected stream in order. A yielded batch consumes the whole batch. Keep any bytes after its last newline in stream-owned storage before entering the loop body. A reader in the body can consume those bytes while the outer batch stays valid. The suffix is at most the size of the latest read. When reading from the queue, that much space is available at its front. Otherwise the queue has drained and can be resized. Use a separate queue for stdin, retained across file selections. Opening a file resets the file queue. Buffer individual byte reads in blocks of 8192 and preserve the existing EOF and error value.

Track input operations during lowering. Enable shared storage for every byte reader, for multiple readers involving records, for repeatable record loops and for record loops with possible in-body source changes. A single records loop in main outside any loop with no other readers or in-loop source changes can retain the original local suffix because no other operation can observe it.

## Alternatives

Seeking back cannot work for a pipe. Saving bytes only at cleanup loses the order when readers nest. Copying all suffixes in every application would add work even to programs that only iterate once. A one-byte system call for every byte would give up buffering.

## Evidence

All 104 tests passed. The [regression cases](../../tests/test_streams.py) include the original failures, nested loops, repeated sites, early return, NUL and 0xff, file switching and randomized mixed reads through 65,537 bytes. They ran on x86-64 and emulated AArch64. All 66 current and 59 archived assembly controls stayed identical.

Run `git archive 93d63a9 rill skills | tar xf - -C "$before"` into an empty directory and `taskset -c 6 python3 -B bench/streams/replay.py "$before"` on Linux x86-64. The [raw data](../../bench/streams/results.json) compares the same [byte sum](../../bench/streams/sum.rill) on complete stdin streams, with a Python checksum. For 16 MiB the median dropped from 48.36 to 8.60 ms. Linked text grew from 431 to 646 bytes. The smaller input was within the 5% tie band. No token change to the program. See [ledger](../LEDGER.md).

## Consequences

The queues retain their maximum allocation for reuse over the life of the single-threaded process. Only RillASM readers share this position. External stdio or descriptor reads cannot observe pending bytes. Future input operations must join the lowering analysis and mixed reader tests. Do not compare the broken cases as if faster incorrect output were a baseline.
