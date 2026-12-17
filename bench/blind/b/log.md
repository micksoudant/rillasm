# Development log

Saved first.rill before invoking the compiler. I chose whole-line batches, checking the first and last bytes at 64 possible starts before testing their interior. An unsigned addition propagates a seen-match bit up to the next LF. The tail uses scalar comparisons.

1. `python3 rillasm/scripts/rill.py build first.rill -o trial`
   Build passed with no diagnostics. `python3 cases.py ./trial` passed 914 generated checks against Python byte membership, including stdout, stderr and exit status. `python3 speed.py ./trial` passed eight throughput cases (four repetitions each, warm 16 MiB regular files). Median MB/s in script order were 7428, 5954, 5120, 2906, 5689, 6147, 359, 85. The last two were long near misses in runs of 'a'.

2. `python3 rillasm/scripts/rill.py build repair1.rill -o trial1`

   Added a shortcut for isolated candidates with long literals. Also tried checking the interior in reverse order to reduce work when matching prefixes are long.
   Build passed with no diagnostics. `python3 cases.py ./trial1` passed 914 checks. `python3 speed.py ./trial1` passed all cases, with median MB/s of 7035, 5464, 4528, 4084, 4636, 4675, 3812, 1117. Additional inline checks on both builds with 262144 'a' bytes passed for all-'a' literals of 256, 8192 and 60000 bytes and with a 'b' inserted in the middle. Both builds took about 0.17 seconds on the longest near miss.

3. `python3 rillasm/scripts/rill.py build repair2.rill -o trial2`

   Choose a second filter byte distinct from the first where possible. After filtering, use same() on candidates longer than two bytes and discard the rest of the line after success.
   Build passed with no diagnostics. `python3 cases.py ./trial2` passed 914 checks. `python3 speed.py ./trial2` passed all cases, with median MB/s of 7067, 5821, 4781, 4480, 4771, 4956, 4292, 1185. `python3 dense.py ./trial ./trial1 ./trial2` passed nine extra 4 MiB repetitive cases per build. Repair 2 slowed on frequent short matches (1044 versus 2715 MB/s for repair 1 on repeated aaa with LF).

4. `python3 rillasm/scripts/rill.py build repair3.rill -o trial3`

   Combine the distinct second byte with vector verification for dense candidates and direct comparison for isolated candidates. Skip population counts for blocks without hits.
   Build passed with no diagnostics. `python3 cases.py ./trial3` passed 914 checks. `python3 speed.py ./trial3` passed all cases with median MB/s of 5975, 5136, 4353, 3762, 4790, 4569, 4318, 1142. `python3 dense.py ./trial3` passed all nine cases and repeated aaa with LF reached 2449 MB/s.

5. `python3 rillasm/scripts/rill.py build solution.rill -o final`

   Restored unconditional carry arithmetic to keep the loop short. Moved the empty key path out of the scan, so filtering setup needs no special case. Simplified variable names and comments.
   Build passed with no diagnostics. `python3 cases.py ./final` passed all 914 checks. `python3 speed.py ./final` passed all cases, with median MB/s of 5375, 5147, 4315, 3683, 4420, 4537, 4101, 1115. `python3 dense.py ./final` passed all nine cases (312–2871 MB/s). `python3 extra.py` passed another 148 checks including up to 65535-byte literals and lines over 16 MiB.

I used five compiler invocations, all at the default target. Measurements are local and variable. Whole-line batches need storage proportional to the longest input line. Dense near matches against very long literals can require many byte comparisons.
