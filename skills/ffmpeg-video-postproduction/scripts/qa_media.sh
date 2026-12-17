#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 || $# -gt 2 ]]; then
  printf 'Usage: %s INPUT [REPORT_DIR]\n' "$0" >&2
  exit 64
fi

input=$1
report_dir=${2:-"${input%.*}_qa"}

if [[ ! -f "$input" ]]; then
  printf 'Input file not found: %s\n' "$input" >&2
  exit 66
fi

mkdir -p "$report_dir"

ffprobe -v error -show_format -show_streams -of json "$input" \
  > "$report_dir/ffprobe.json"
shasum -a 256 "$input" > "$report_dir/sha256.txt"

has_audio=$(ffprobe -v error -select_streams a:0 \
  -show_entries stream=index -of csv=p=0 "$input" || true)

if [[ -n "$has_audio" ]]; then
  ffmpeg -hide_banner -nostats -i "$input" \
    -vf "blackdetect=d=0.3:pix_th=0.10,freezedetect=n=0.003:d=2" \
    -af "silencedetect=n=-50dB:d=1.5" \
    -f null - 2> "$report_dir/detectors.log"
else
  ffmpeg -hide_banner -nostats -i "$input" \
    -vf "blackdetect=d=0.3:pix_th=0.10,freezedetect=n=0.003:d=2" \
    -an -f null - 2> "$report_dir/detectors.log"
  printf 'No audio stream detected.\n' > "$report_dir/audio-status.txt"
fi

printf 'QA report: %s\n' "$report_dir"
