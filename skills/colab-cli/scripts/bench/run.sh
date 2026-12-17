#!/usr/bin/env bash
# run.sh <session> <job.py> [colab new args...]
set -uo pipefail
S=$1; J=$2; shift 2
C="/root/.local/bin/colab --auth=oauth2"; W=/root/work/colab-test; B=$W/bench
trap "$C stop -s $S >/dev/null 2>&1 || true; echo STOPPED $S" EXIT
t0=$(date +%s)
$C new -s $S "$@" || exit 1
for p in $W/parts/l1.part*; do $C upload -s $S "$p" "/content/$(basename "$p")" >/dev/null; done
$C upload -s $S $B/common.py /content/common.py >/dev/null
$C exec -s $S --timeout 0 -f "$B/$J"
$C usage
echo "TOTAL $(( $(date +%s) - t0 ))s"
