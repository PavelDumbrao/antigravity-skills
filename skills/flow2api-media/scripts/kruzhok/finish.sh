#!/bin/bash
# finish.sh <dir> <src.mp4> <y0> <name>: голос Сони (STS одним куском) + квадрат 640 + кружок
set -e
cd /root/om-work/SK/k2/$1
ffmpeg -v error -y -i $2 -vn -ac 1 -ar 44100 full.wav
python3 /root/om-work/SK/sts.py full.wav sonya.mp3 7
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $2)
ffmpeg -v error -y -i $2 -i sonya.mp3 -map 0:v -map 1:a -t $D -vf "crop=1080:1080:0:$3,scale=640:640,fps=30" -af "apad,loudnorm=I=-14:TP=-1.5:LRA=11" -c:v libx264 -preset slow -crf 20 -pix_fmt yuv420p -c:a aac -b:a 128k -ar 48000 -movflags +faststart $4.mp4
python3 /root/om-work/SV/vibi/vibi_stt.py --input sonya.mp3 --lang ru --model scribe_v2 --out sonya.stt.json > /dev/null 2>&1 || true
python3 -c "import json; d=json.load(open('sonya.stt.json')); r=d.get('result',d); print('STT:', r.get('text'))"
ffprobe -v error -show_entries stream=codec_type,width,height:format=duration -of compact $4.mp4
ffmpeg -v error -y -i $4.mp4 -vf "fps=2,scale=160:160,tile=10x4" -frames:v 1 $4_sheet.jpg
