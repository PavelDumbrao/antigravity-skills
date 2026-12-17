#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 2 || $# -gt 4 ]]; then
  printf 'Usage: %s INPUT OUTPUT.png [COLUMNS=4] [ROWS=3]\n' "$0" >&2
  exit 64
fi

input=$1
output=$2
columns=${3:-4}
rows=${4:-3}

if [[ ! -f "$input" ]]; then
  printf 'Input file not found: %s\n' "$input" >&2
  exit 66
fi

for value in "$columns" "$rows"; do
  if [[ ! "$value" =~ ^[0-9]+$ ]] || [[ "$value" -le 0 ]]; then
    printf 'COLUMNS and ROWS must be positive integers.\n' >&2
    exit 64
  fi
done

duration=$(ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "$input")
if [[ -z "$duration" ]]; then
  printf 'Could not determine duration: %s\n' "$input" >&2
  exit 65
fi

cells=$((columns * rows))
interval=$(awk -v duration="$duration" -v cells="$cells" 'BEGIN {
  value = duration / cells;
  if (value < 0.04) value = 0.04;
  printf "%.6f", value;
}')

mkdir -p "$(dirname "$output")"

ffmpeg -hide_banner -y -i "$input" \
  -vf "fps=1/${interval},scale=240:-2,setsar=1,tile=${columns}x${rows}:nb_frames=${cells}:padding=8:margin=8:color=white" \
  -frames:v 1 -update 1 "$output"

printf 'Contact sheet: %s\n' "$output"
