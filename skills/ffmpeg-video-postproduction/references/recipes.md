# FFmpeg recipes

Все примеры предполагают доверенные локальные файлы. Имена с пробелами всегда
заключай в кавычки.

## Inspect

```bash
ffprobe -v error \
  -show_entries format=filename,format_name,duration,size,bit_rate \
  -show_entries stream=index,codec_type,codec_name,width,height,pix_fmt,r_frame_rate,avg_frame_rate,sample_rate,channels,channel_layout \
  -of json input.mp4
```

## Normalize one clip

```bash
ffmpeg -y -i input.mp4 \
  -map 0:v:0 -map 0:a:0? \
  -vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps=30,format=yuv420p" \
  -c:v libx264 -preset medium -crf 18 \
  -c:a aac -b:a 192k -ar 48000 -ac 2 \
  -movflags +faststart normalized.mp4
```

`pad` сохраняет весь кадр. Если нужен crop, используй его только после
визуальной проверки safe zones.

## Cut without re-encode

Быстро, но граница зависит от keyframes:

```bash
ffmpeg -ss 2.0 -to 7.0 -i input.mp4 -c copy clip.mp4
```

Frame-accurate cut:

```bash
ffmpeg -ss 2.0 -to 7.0 -i input.mp4 \
  -c:v libx264 -crf 18 -preset medium -c:a aac -b:a 192k clip.mp4
```

## Concat identical streams without re-encode

`clips.ffconcat`:

```text
ffconcat version 1.0
file clip-01.mp4
file clip-02.mp4
file clip-03.mp4
```

```bash
ffmpeg -f concat -safe 0 -i clips.ffconcat -c copy joined.mp4
```

Используй только при одинаковых codec parameters. Concat demuxer читает файлы
как одну packet sequence и не исправляет произвольные различия streams.

## Concat normalized clips with re-encode

```bash
ffmpeg -i clip-01.mp4 -i clip-02.mp4 \
  -filter_complex \
  "[0:v]setpts=PTS-STARTPTS[v0];[0:a]asetpts=PTS-STARTPTS[a0];\
   [1:v]setpts=PTS-STARTPTS[v1];[1:a]asetpts=PTS-STARTPTS[a1];\
   [v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]" \
  -map "[v]" -map "[a]" \
  -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p \
  -c:a aac -b:a 192k -ar 48000 -movflags +faststart joined.mp4
```

Concat filter требует, чтобы сегменты начинались с timestamp 0. Resolution
нужно выровнять явно. Если clip без audio, сначала добавь silence.

## Add silent audio to a clip

```bash
ffmpeg -i silent-video.mp4 \
  -f lavfi -i anullsrc=channel_layout=stereo:sample_rate=48000 \
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k \
  -shortest with-audio.mp4
```

## Crossfade two clips

Оба video inputs должны иметь одинаковые resolution, pixel format, fps и
timebase. Пусть первый clip длится 5 секунд, fade длится 0.5 секунды, тогда
`offset=4.5`.

```bash
ffmpeg -i clip-01.mp4 -i clip-02.mp4 \
  -filter_complex \
  "[0:v][1:v]xfade=transition=fade:duration=0.5:offset=4.5[v];\
   [0:a][1:a]acrossfade=d=0.5:c1=tri:c2=tri[a]" \
  -map "[v]" -map "[a]" \
  -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p \
  -c:a aac -b:a 192k -movflags +faststart crossfade.mp4
```

## Replace audio completely

```bash
ffmpeg -i video.mp4 -i voice.wav \
  -map 0:v:0 -map 1:a:0 -c:v copy \
  -c:a aac -b:a 192k -ar 48000 -ac 2 \
  -shortest -movflags +faststart voiced.mp4
```

Если voice короче video и хвост должен сохраниться, добавь `apad` вместо
`-shortest`.

## Mix voice and music

Простой mix:

```bash
ffmpeg -i video.mp4 -i voice.wav -stream_loop -1 -i music.mp3 \
  -filter_complex \
  "[1:a]volume=1.0[voice];[2:a]volume=0.16[music];\
   [voice][music]amix=inputs=2:duration=first:normalize=0[a]" \
  -map 0:v:0 -map "[a]" -c:v copy \
  -c:a aac -b:a 192k -ar 48000 -shortest mixed.mp4
```

Voice-driven ducking:

```bash
ffmpeg -i video.mp4 -i voice.wav -stream_loop -1 -i music.mp3 \
  -filter_complex \
  "[1:a]asplit=2[voice][side];\
   [2:a][side]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300[ducked];\
   [voice][ducked]amix=inputs=2:duration=first:normalize=0[a]" \
  -map 0:v:0 -map "[a]" -c:v copy \
  -c:a aac -b:a 192k -ar 48000 -shortest ducked.mp4
```

## Loudness normalization

Черновой single pass:

```bash
ffmpeg -i input.mp4 \
  -af "loudnorm=I=-16:LRA=7:TP=-1.5" \
  -c:v copy -c:a aac -b:a 192k -ar 48000 normalized-loudness.mp4
```

Для final master используй double pass: первый проход с
`print_format=json`, затем передай `measured_I`, `measured_LRA`,
`measured_TP`, `measured_thresh` и `offset` во второй проход. FFmpeg official
filter поддерживает single и double pass; не подставляй придуманные measured
values.

## Burn subtitles

```bash
ffmpeg -i input.mp4 \
  -vf "subtitles=captions.srt:force_style='FontSize=18,Outline=2,Shadow=0'" \
  -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p \
  -c:a copy subtitled.mp4
```

Требуется FFmpeg build с `libass`.

## Soft subtitles in MP4

```bash
ffmpeg -i input.mp4 -i captions.srt \
  -map 0:v -map 0:a? -map 1:0 \
  -c:v copy -c:a copy -c:s mov_text subtitled-soft.mp4
```

## Extract first and last frames

```bash
ffmpeg -i clip.mp4 -frames:v 1 first-frame.png
ffmpeg -sseof -0.1 -i clip.mp4 -frames:v 1 -update 1 last-frame.png
```

## Still image to video with subtle movement

```bash
ffmpeg -loop 1 -i still.png -t 5 \
  -vf "scale=2160:3840,zoompan=z='min(zoom+0.0008,1.08)':d=150:s=1080x1920:fps=30,format=yuv420p" \
  -c:v libx264 -crf 18 -preset medium -movflags +faststart still-motion.mp4
```

## Speed change

Video and audio at 1.1x:

```bash
ffmpeg -i input.mp4 \
  -filter_complex "[0:v]setpts=PTS/1.1[v];[0:a]atempo=1.1[a]" \
  -map "[v]" -map "[a]" output-1.1x.mp4
```

## Technical detectors

```bash
ffmpeg -i input.mp4 \
  -vf "blackdetect=d=0.3:pix_th=0.10,freezedetect=n=0.003:d=2" \
  -af "silencedetect=n=-50dB:d=1.5" \
  -f null -
```

- `blackdetect`: почти полностью черные интервалы;
- `freezedetect`: отсутствие значимого изменения кадра;
- `silencedetect`: audio ниже threshold в течение заданного времени.

Порог подбирается под ролик. Detector log требует визуальной интерпретации.

## Contact sheet

```bash
scripts/contact_sheet.sh input.mp4 contact-sheet.png 4 3
```

FFmpeg `tile` объединяет последовательные sampled frames в одну сетку.

## Web MP4

```bash
ffmpeg -i master.mov \
  -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p \
  -c:a aac -b:a 160k -ar 48000 -movflags +faststart delivery.mp4
```

## WebM fallback

```bash
ffmpeg -i master.mov \
  -c:v libvpx-vp9 -crf 32 -b:v 0 \
  -c:a libopus -b:a 128k delivery.webm
```

## Official behavior used here

- `xfade` requires matching constant frame rate, resolution, pixel format,
  frame rate and timebase.
- concat filter expects segments to start at timestamp 0 and requires matching
  corresponding stream parameters.
- `loudnorm` supports EBU R128 single and double pass.
- `blackdetect`, `freezedetect`, `silencedetect` and `tile` are official
  FFmpeg filters.

Source: [FFmpeg filters documentation](https://ffmpeg.org/ffmpeg-filters.html)
and [FFmpeg formats documentation](https://ffmpeg.org/ffmpeg-formats.html).


## Replace text on a phone/monitor screen (moving camera)

Проверено 05.10.2026 (iPhone-экран «Don't get distracted.» → «Не отвлекайся.», наезд камеры 0.89→1.0).
Простой `drawtext`/overlay не годится, если камера движется — надпись «плывёт».

1. Кадры сцены без потерь в PNG (из исходника, с тем же scale/crop, что в финальной сборке).
2. Найти первый кадр с надписью (контакт-лист покадрово).
3. `python scripts/replace_screen_text.py FRAMES "Новый" "Original" Semibold OUT FIRST --only-ref` —
   сверка: оригинал vs перерисованный оригинал (`compare.png`). Подобрать вес (Semibold/Bold), пока не совпадёт.
4. Полный прогон с новым текстом → кадры в OUT; собрать как image sequence (`-framerate 30000/1001 -i OUT/f_%03d.png`).
5. QA: крупные кропы 3–4 кадров; дрожание — 2-я разность центроида тёмных пикселей, должна быть ≈ как у оригинала.

Грабли: `cv2.inpaint` оставляет светлые пятна (ореол резкости вокруг букв) — нужна маска +17px
и заливка нормированной свёрткой с шумом; `rm -rf` блокирует PreToolUse-хук — писать в новую папку.
