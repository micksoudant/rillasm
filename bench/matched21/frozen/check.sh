#!/bin/sh
set -eu
cd "$(dirname "$0")"
d=$(mktemp -d)
trap 'rm -f "$d/check"; rmdir "$d"' EXIT
for test_case in 1:0:0 2:0:0 3:0:0 4:0:0 2:1:1 2:2:1 2:3:2 2:4:5 2:5:4 4:6:5; do
    stage=${test_case%%:*}
    pair=${test_case#*:}
    i=${pair%:*}
    expected=${pair#*:}
    gcc -O2 oracle.c controls.c -DSTAGE="$stage" -DBAD="$i" -o "$d/check"
    actual=0
    "$d/check" "$stage" >/dev/null || actual=$?
    echo "stage $stage mutant $i expected $expected got $actual"
    test "$actual" -eq "$expected"
done
