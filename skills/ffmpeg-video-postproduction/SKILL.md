---
name: ffmpeg-video-postproduction
description: >-
  Reliable FFmpeg postproduction for AI-generated media: inspect and normalize
  clips, concatenate or crossfade shots, replace/mix/duck audio, normalize
  loudness, add subtitles, extract continuation frames, build contact sheets,
  detect black/frozen/silent sections, and export delivery-ready MP4/WebM.
  Use after any video/image/voice generation or when repairing media outputs.
---

# FFmpeg Video Postproduction

Этот skill превращает provider outputs в проверяемый delivery-файл. Он нужен,
потому что AI video routes часто возвращают разные resolution, fps, duration,
pixel format и audio layout даже в рамках одной серии.

## Инварианты

1. Сохраняй оригинальные provider outputs неизменными.
2. Всегда запускай `ffprobe` до монтажа и после финального export.
3. Не используй concat demuxer для несовместимых streams.
4. Перед `xfade` нормализуй resolution, pixel format, fps и timebase.
5. Не считай наличие файла доказательством наличия звука.
6. Не нормализуй loudness повторно на каждой промежуточной итерации.
7. Финальный social/web MP4 по умолчанию: H.264, `yuv420p`, AAC 48 kHz,
   `+faststart`, если площадка не требует иного.

## Быстрый workflow

### 1. Inspect

```bash
ffprobe -v error -show_format -show_streams -of json input.mp4
```

Зафиксируй duration, width, height, sample aspect ratio, fps, codec, pixel
format, audio codec, channels и sample rate.

### 2. Normalize clips

Для вертикального master:

```bash
scripts/normalize_clip.sh input.mp4 normalized.mp4 1080 1920 30
```

Скрипт сохраняет весь кадр через `scale + pad`, выравнивает SAR/fps/pixel
format и перекодирует доступный audio stream в AAC 48 kHz.

### 3. Assemble

- одинаковые streams и обычные cuts: concat demuxer;
- разные streams: сначала normalize, затем concat filter;
- переходы: `xfade` для video и `acrossfade` для audio;
- точный рекламный монтаж: отдельные clips, затем FFmpeg timeline.

Команды смотри в `references/recipes.md`.

### 4. Audio

- dialogue/voice-over сначала привязывается к master timing;
- native provider audio можно заменить или оставить тихим ambience;
- для вертикальных Reels/Shorts фоновую музыку НЕ накладывать (No BGM Policy, решение Павла 2026-10-31), оставлять чистый голос (-14 LUFS) для добавления звука в соцсетях;
- финальный loudness измеряется и нормализуется один раз.

### 5. QA

```bash
scripts/qa_media.sh final.mp4 qa/final
scripts/contact_sheet.sh final.mp4 qa/final/contact-sheet.png 4 3
```

QA script сохраняет `ffprobe.json`, SHA-256 и detector log для black, freeze и
silence. Detection является сигналом для просмотра, а не автоматическим
приговором: статичный packshot или художественная тишина могут быть намеренными.

## AI-video операции

### Continuation

Извлеки последний декодированный frame и используй его как start image
следующего generation job:

```bash
ffmpeg -sseof -0.1 -i clip.mp4 -frames:v 1 -update 1 last-frame.png
```

После генерации продолжения проверь continuity и сделай короткий overlap/cut.

### Несколько first-frame клипов

Если модель принимает только один start image, генерируй каждый shot отдельно,
нормализуй все clips и собирай их. Это обычно надежнее, чем пытаться заставить
один длинный I2V запрос точно выполнить шесть разных планов.

### First + last boundaries

Для `S` последовательных clips подготовь до `S + 1` boundary frames. End frame
предыдущего clip становится start frame следующего. Перед submit проверь, что
направление движения и поза допускают правдоподобный переход.

### Замена надписи на экране

Текст на телефоне/мониторе в кадре с движущейся камерой → `scripts/replace_screen_text.py` (трекинг по гомографии, стирание, SF-шрифт). Порядок и QA — `references/recipes.md`, раздел «Replace text on a phone/monitor screen».

### Voice replacement

Если provider сгенерировал неподходящий голос, сначала реши, нужен ли native
ambience. Полная замена и mix с ambience являются разными операциями. Не мапь
случайно старый audio stream в финальный файл.

## Acceptance gate

- `ffprobe` читает файл без ошибок;
- duration соответствует brief;
- video stream имеет ожидаемые dimensions/fps/pixel format;
- audio stream присутствует или намеренно отсутствует;
- **Safe Zones вертикального видео (9:16, 1080×1920):** весь смысловой контент, плашки, инфографика и кастомные субтитры заканчиваются на $y \le 1380$ (идеально $y \le 1180–1250$), оставляя нижние 540–740px под системный оверлей Reels/Shorts/TikTok (профиль, описание, кнопки лайков и комментариев);
- **Visual Pre-Flight QA (Gemini Flash Vision):** отсутствие битых шрифтовых глифов ($\square$), контрастность синапсов/линий $\ge 2\text{px}$;
- detector logs просмотрены;
- contact sheet не показывает пустые, дублированные или сломанные сцены;
- начало и конец не обрезают речь;
- локальный playback проверен;
- delivery copy имеет понятное имя и не перезаписывает source master.

## Источники

- [FFmpeg formats and concat demuxer](https://ffmpeg.org/ffmpeg-formats.html#concat)
- [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html)
- [FFmpeg command documentation](https://ffmpeg.org/ffmpeg.html)

