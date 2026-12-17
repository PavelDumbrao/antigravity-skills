#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 2 || $# -gt 5 ]]; then
  printf 'Usage: %s INPUT OUTPUT [WIDTH=1080] [HEIGHT=1920] [FPS=30]\n' "$0" >&2
  exit 64
fi

input=$1
output=$2
width=${3:-1080}
height=${4:-1920}
fps=${5:-30}

if [[ ! -f "$input" ]]; then
  printf 'Input file not found: %s\n' "$input" >&2
  exit 66
fi

for value in "$width" "$height" "$fps"; do
  if [[ ! "$value" =~ ^[0-9]+$ ]] || [[ "$value" -le 0 ]]; then
    printf 'WIDTH, HEIGHT and FPS must be positive integers.\n' >&2
    exit 64
  fi
done

mkdir -p "$(dirname "$output")"

has_audio=$(ffprobe -v error -select_streams a:0 \
  -show_entries stream=index -of csv=p=0 "$input" || true)

command=(
  ffmpeg -hide_banner -y -i "$input"
  -map 0:v:0
  -vf "scale=${width}:${height}:force_original_aspect_ratio=decrease,pad=${width}:${height}:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps=${fps},format=yuv420p"
  -c:v libx264 -preset medium -crf 18
)

if [[ -n "$has_audio" ]]; then
  command+=(
    -map 0:a:0
    -c:a aac -b:a 192k -ar 48000 -ac 2
  )
else
  command+=(-an)
fi

command+=(-movflags +faststart "$output")
"${command[@]}"

printf 'Normalized clip: %s\n' "$output"
