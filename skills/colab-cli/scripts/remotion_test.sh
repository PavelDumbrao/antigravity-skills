#!/usr/bin/env bash
# Проверено 13.11.2026: Lesson1, 150 кадров 2K на бесплатной CPU-машине Colab, ~5 мин.
# Шаг 1 (бандл) — см. references/remotion-cpu-render.md; здесь заливка частями, рендер, скачивание.
set -euo pipefail
C="/root/.local/bin/colab --auth=oauth2"
W=/root/work/colab-test
S=rtest
t0=$(date +%s)
cd "$W"
mkdir -p parts && find parts -name 'l1.part*' -delete
split -b 20M -d "$W/l1.tgz" parts/l1.part
trap '$C stop -s $S || true' EXIT
$C new -s $S
t1=$(date +%s)
for p in parts/l1.part*; do $C upload -s $S "$p" "/content/$(basename "$p")"; done
echo "upload: $(( $(date +%s) - t1 ))s ($(ls parts | wc -l) parts)"
$C exec -s $S --timeout 0 -f "$W/remotion_job.py"
t2=$(date +%s); $C download -s $S /content/out.mp4 "$W/out.mp4"; echo "download: $(( $(date +%s) - t2 ))s"
$C usage
ffprobe -v error -show_entries stream=width,height,nb_frames,codec_name -of csv=p=0 "$W/out.mp4"
echo "TOTAL: $(( $(date +%s) - t0 ))s"
