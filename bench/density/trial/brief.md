Write three separate standalone programs using only your supplied syntax card. Process arbitrary binary stdin until EOF. Print one unsigned decimal and LF, exit 0. Keep code token-efficient and fast. Use bounded memory independent of total input size. No source generators. Type each complete program directly. No comments. Use the specified spelling for all control flow.

A. Sum each byte times its one-based position across the entire stream, wrapping modulo 2^64. Empty input gives 0.
B. Count bytes strictly greater than the immediately preceding byte. The first byte never counts. Compare as unsigned, across block boundaries. Empty input gives 0.
C. Repair the supplied program in edit.src. Count maximal runs of byte 255, including runs split across reads. Every non-255 byte ends a run, and a final run counts even without a terminator. Empty input gives 0.

Work in the assigned order. For each task write the entire program to A.src, B.src or C.src, then invoke python3 submit.py A (or B or C). Each task permits at most two submissions. A passing public sample locks that program. Retry once on failure. Do not use any other testing or resources.
