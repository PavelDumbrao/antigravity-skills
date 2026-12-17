#!/usr/bin/env bash
# Проба параллельности: открываем сессии по одной, пока Colab не откажет.
C="/root/.local/bin/colab --auth=oauth2"; D="${COLAB_PROBE_DIR:-/root/work/colab-test/par}"  # рядом должен лежать colab_spec.py
OPEN=()
cleanup(){ for s in "${OPEN[@]}"; do $C stop -s "$s" >/dev/null 2>&1 || true; done; echo "STOPPED: ${OPEN[*]}"; $C sessions 2>&1 | tail -3; }
trap cleanup EXIT
try(){ local name=$1; shift; local t=$(date +%s)
  if out=$($C new -s "$name" "$@" 2>&1); then OPEN+=("$name"); echo "OK   $name ($*) за $(( $(date +%s)-t ))с"
     $C exec -s "$name" --timeout 120 -f $D/colab_spec.py 2>&1 | sed "s/^/     /"
  else echo "FAIL $name ($*) за $(( $(date +%s)-t ))с: $(echo "$out" | tail -2 | tr "\n" " " | cut -c1-300)"; return 1; fi; }
try cpu1; try cpu2; try cpu3; try cpu4 && try cpu5
try t4a --gpu T4; try t4b --gpu T4
try tpu1 --tpu V5E1
echo "== usage при ${#OPEN[@]} открытых"; $C usage
