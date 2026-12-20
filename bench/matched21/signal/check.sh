#!/bin/sh
set -eu
cd "$(dirname "$0")"
d=$(mktemp -d)
trap 'rm -f "$d/check"; rmdir "$d"' EXIT
i=0
for expected in 0 3 3 3 2 1; do
    gcc -O2 oracle.c controls.c -DBAD="$i" -o "$d/check"
    actual=0
    "$d/check" >/dev/null || actual=$?
    echo "$i expected $expected got $actual"
    test "$actual" -eq "$expected"
    i=$((i+1))
done
