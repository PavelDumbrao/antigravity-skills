# Шпаргалка по промптингу моделей Google через MCP `google-media`

> Полная копия этих разделов доступна прямо внутри MCP через `get_prompt_guide(topic)` и ресурсы `guide://*`.

---

## 1. Google Omni 1.2 Flash (`flow_generate_video`, `flow_edit_video`, `flow_extend_video`, `flow_upscale_video`)

### Ключевые правила и формат
- **Без устаревших тегов:** `<FIRST_FRAME>`, `<IMAGE_REF_0>` не работают — роль фото пиши словами:
  - Первый кадр: `Use this image as the starting frame.`
  - Только лицо/идентичность: `Use the image only as a reference for his face and identity; do not show the photo itself.`
- **Один непрерывный план:** всегда начинай с `In a single continuous shot, no scene cuts.`
- **Несколько планов внутри до 15 с:**
  ```text
  [0-3s] Medium shot, neutral 5600K daylight...
  [3-7s] Hard cut. Close-up on his hands...
  ```
  Склейку надёжнее привязывать к действию (`When he opens his palm, hard cut to...`).

### Правило речи N-2 и липсинк
- Речь обязана закончиться **за 2 секунды до конца ролика** (`10s` → до `8s`, `15s` → до `13s`).
- Формат реплики: `He says in Russian: Привет! Сегодня разберём три шага.` — **без кавычек** вокруг слов (кавычки превращаются в субтитры). Ударения — знаком `U+0301` (`Герме́с`).
- В конце обязательно ставь блок тишины: `[8-10s] Silence: he has finished speaking, mouth closed, only room tone.`
- Темп ~`2.2` слова/с (`steady conversational pace`). Под **~30 слов** бери **`13s`**, а не `15s` (чтобы модель не добивала хвост повторами).

### Character Sheet & Identity Lock + строка звука и запретов
```text
Character: <name, age, build, hair, eye color/heterochromia>.
Outfit: <exact clothes, no rings, no jewelry>.
Lighting & Color: Neutral daylight 5600K, natural skin tones, NO green or teal color cast.
...
Sound: Crisp natural room ambience, soft cloth rustle, clear studio voice. No music.
No subtitles, no captions, no on-screen text, no logos, no watermarks.
```

### Ограничения `extend` и нативного `4K`
- Потолок цепочки `extend` в Flow ≈ `41s` (оптимум: `base 10s + 2×extend 10s = 30s`).
- **В промежуточных блоках `extend` НЕ пиши `pause, mouth closed`** — иначе на стыке будет стоп-кадр на 1 с и телепортация рук.
- Нативный `4K` (`flow_upscale_video`) работает на одиночных клипах `3–15s`, на 30-с `extend`-цепочках Flow его скрывает.

### V2V-редактирование внешнего видео (`flow_edit_video` / `jIps6`)
- Для **внешнего MP4** (файл с диска/VPS, URL или `data:video/mp4;base64,...`) используй **`flow_edit_video`** (`macaron_cookie_edit` через RPC `jIps6`): загрузка в Flow project (`/upload/v1/flow/upload/video/{project_id}`), ожидание статуса готовности (`as29s`) и стилизация с опциональными `1–3` реф-картинками.
- Фиксируй инварианты (`Keep exact camera movement, subject pose, timing, and motion trajectory from the source video; transform ONLY ...`).
- Возвращаемый `media_id` можно сразу передавать в `flow_extend_video` или `flow_upscale_video`.
- **Лайфхак: нативный `4K` / `1080p` апскейл ЛЮБОГО внешнего MP4 (`3–10 с`, до `15 с`):** `flow_upscale_video` не принимает файл с диска напрямую, поэтому прогони MP4 через `flow_edit_video` с промптом полного сохранения:
  `Keep the source video completely unchanged: preserve the exact person, face, clothing, background, lighting, colors, camera motion, framing, timing, and audio with no modifications, no added objects, and no style change.`
  Затем передай полученный `media_id` в `flow_upscale_video(target_resolution="4k")` (или `"1080p"`). Проверено 16.12.2026: `720×1280` → `SSIM 0.9792` → `2160×3840` (`laplacian_var` резкость ×3.19, `-59` кр. Flow за 3 с). Для видео с речью/лицами проверяй кадры и при необходимости подкладывай исходный звук через `ffmpeg`.

---

## 2. Google Nano Banana 3 (`flow_generate_image`)

- **Цена в `flow2api`:** `0` кредитов (`2K` landscape = `2688×1536`).
- В `flow_generate_image` передавай структурированный **`prompt_json`** (лучше держит композицию, текст и фон):

```json
{
  "canvas": {
    "aspect_ratio": "16:9",
    "resolution": "2K",
    "background_setting": "deep matte obsidian #0D1117"
  },
  "subject": {
    "description": "Sleek matte-black AI terminal cube floating over a dark desk",
    "details": "brushed aluminum bevels, warm amber #FFB020 edge glow"
  },
  "typography": {
    "text_content": "\"PRO AI\"",
    "font_style": "bold geometric sans-serif, zero typos, crisp kerning",
    "placement": "centered above the object, safe margins"
  },
  "photography": {
    "camera_shot": "medium hero product shot",
    "camera_body": "Hasselblad X1D",
    "lens": "85mm f/1.4",
    "lighting": "softbox diffused key light + warm rim light",
    "depth_of_field": "shallow creamy bokeh"
  },
  "constraints": {
    "negative": "blurry text, typos, extra limbs, watermark"
  }
}
```

### Лайфхаки Nano Banana 3
1. **Точный текст (в т.ч. кириллица):** оборачивай надпись в кавычки `"ТОЧНЫЙ ТЕКСТ"` и указывай safe margins.
2. **Точные HEX-цвета:** `#0D1117`, `#FFB020`, `#10B981` прямо в полях.
3. **Точный счёт:** `"layout": "Exactly 9 minimalist 3D icons arranged in a strict 3x3 grid, equal spacing."`
4. **Настоящий прозрачный фон (RGBA PNG):** `true transparent background (PNG with real alpha transparency, no solid background, no drawn checkerboard, no floor shadow)`.
5. **Точечный edit (`images=[...]`):** `Keep the person's face, pose, logo text, and framing 100% unchanged; modify ONLY the lighting to warm golden sunset light from the left.`
6. **Оптика и свет:** `Hasselblad X1D`, `Leica M10`, `RED Monstro`; `35mm f/1.8`, `85mm f/1.4`, `100mm macro`; `Rembrandt lighting`, `Chiaroscuro`, `Golden hour volumetric light`.

---

## 3. Google Lyria 4 (`music_generate`, `music_get_result`)

### Формула квадратных скобок
```text
[Genre & Style], [Mood & Emotion], [Instrumentation], [Tempo / BPM & Key], [Vocal Style & Delivery], [Production Texture]
```

### Теги структуры песни и подачи
- Секции (с новой строки): `[Intro]`, `[Verse 1]`, `[Pre-Chorus]`, `[Chorus]`, `[Bridge]`, `[Drop]`, `[Outro]`, `[Instrumental]`.
- Ремарки подачи внутри текста в `(...)`: `(whispered)`, `(intimate close-mic vocal)`, `(belting with high energy)`, `(beat drops out, solo Rhodes keys)`.
- Негативные исключения: `[No electric guitars, no operatic vocals, no heavy distortion]`.
- Таймлайн интенсивности:
  ```text
  [0:00 - 0:15] Intro: Filtered analog pad and soft vinyl crackle. Intensity: 2/10
  [0:15 - 0:45] Main Groove: Crisp kick, pulsing sub-bass, bright synth lead. Intensity: 7/10
  [0:45 - 1:05] Outro: Smooth low-pass fade out. Intensity: 2/10
  ```

### JSON-шаблон для `music_generate(prompt_json=...)`
```json
{
  "genre": "Melodic Deep House / Progressive",
  "tempo_bpm": 124,
  "key": "A minor",
  "mood": ["Hypnotic", "Late-night", "Focused"],
  "instrumentation": ["Deep sub-bass", "Crisp TR-909 hats", "Warm Rhodes chords", "Analog arpeggio"],
  "vocals": "Instrumental, no vocals",
  "arrangement": [
    "[0:00-0:15] Intro: Filtered pad and soft kick. Intensity: 3/10",
    "[0:15-0:50] Main Groove: Full bassline and crisp hats. Intensity: 7/10",
    "[0:50-1:10] Outro: Smooth filter sweep fade. Intensity: 2/10"
  ],
  "exclude": ["harsh EDM risers", "vocals", "heavy distortion"]
}
```

---

## 4. Google Veo 3.1 (`flow_generate_video`, `family="veo-3.1-lite"`)

- **Правило 8 секунд:** 1 главное физическое действие + 1 плавное движение камеры (`slow dolly-in`, `180-degree smooth arc shot`, `slow crane rising`, `over-the-shoulder tracking shot`).
- **Frozen-Block + 15-атрибутный `subject`:** для многоплановых сцен замораживай `subject`, `scene`, `style` байт-в-байт, меняя только `action` и камеру.

```json
{
  "prompt": "Medium tracking shot of an artisan barista pouring latte art in a rainy cafe at dusk.",
  "subject": "Male barista, 28, short messy brown hair, warm olive skin, dark green canvas apron over black crewneck t-shirt, silver watch on left wrist.",
  "action": "Steady hands tilt a white ceramic cup, pouring glossy microfoam into espresso to form a rosetta.",
  "scene": "Cozy artisan coffee shop, rain-streaked glass window with warm bokeh city lights outside, amber pendant lamps.",
  "style": "Medium tracking shot, eye-level, 35mm lens, shallow depth of field, warm cinematic grade, continuous smooth camera movement.",
  "dialogue": [
    {
      "start_time": "2.0s",
      "end_time": "5.0s",
      "sequence": "Barista smiles gently and says in Russian: Ваш кофе готов, хорошего утра."
    }
  ],
  "sounds": "SFX: Soft steam hiss, gentle ceramic clink. Ambient noise: Rain pattering on glass, quiet cafe hum. No music.",
  "negative_prompt": "subtitles, captions, watermarks, morphing fingers, distorted cup"
}
```

---

## 5. Google Vids (`vids_generate_video`, `vids_generate_image`, `vids_tts`)

- Квота Ultra 20x: `10 000` с видео/мес (нативный `1080p`), `1 000` фото/мес, `~999 999` TTS (`24 kHz` WAV).
- Строго **1 задача за раз** на аккаунт (`429 busy` при параллели).
- `edit` / `extend` / `upscale` работают **только по `source_id` активного ролика в Vids-документе** сразу после генерации базы (цепочка `text → edit → extend` от `edit_id` работает нативно: `3s → 3s → 6s`). Передача внешнего `video_base64` в `edit` или `extend` отклоняется Google с `HTTP 400 INVALID_ARGUMENT / REQUEST_REFUSED` (квоту не тратит) — для внешних MP4 используй `flow_edit_video`.
- При склейке `mode="animate"` обрезай первые `0.40–0.55s` клипа, чтобы убрать рывок позы от стартового фото.

---

## 6. Бесшовное сглаживание стыков в Omni V2V (`flow_edit_video`) + сохранение речи и 4K

Проверено 16.12.2026 на 53.6-секундном 4K-аватаре (`CAM1 → CAM2 → CAM3 → CAM1`, `pavel_seamless_4k_53s_FINAL.mp4`, `2160×3840 @ 24 fps`):

### Обязательный порядок (чтобы не переделывать дважды)
1. **Сначала звук поверх чернового `720p`:** в `flow_edit_video` подаётся `10`-секундный стык (`5 с конца Сцены 1 + 5 с начала Сцены 2`) **УЖЕ С ГОТОВЫМ АУДИО (№1 ElevenLabs Speech-to-Speech `<YOUR_ELEVENLABS_VOICE_ID>`, либо резерв `RVC v2`)**, а не немым (`-an`). При немом входе Omni додумывает рот на стыке и липсинк распадается; при подаче со звуком Omni удерживает речь и синхронизацию губ (`-18.4..-18.9 dB`) поверх перехода.
2. **Pre-4K гейт `SSIM >= 0.90` + середина стыка (`frames 85..155`) на `720p`:** перед тратой 4K-кредитов проверить НЕ только граничные кадры `0` и `239` (особенно на крупном плане `CAM3` без стола), но и **середину перехода (`frames 85..155`)** визуально (`read_file`) и по минимальному межкадровому `SSIM`: `v2_mid_window_24s_zoom` на `CAM2↔CAM3` может оставить жёсткий скачок или тёмный прямоугольный артефакт в углу головы → при таком сбое использовать `v5_beat_timeline_arc` / `glide` и отбирать чистый вариант до 4K.
3. **Нативный `4K`-апскейл по `media_id`:** `flow_upscale_video(media_id, target_resolution="4k")` только для мостов, прошедших гейт; сам по себе 4K-апскейл швов не создаёт (`5/6` стыков с оригинальным `4K` дали `SSIM 0.931–0.959` в `1:1` кропе).
4. **Единая звуковая дорожка в финале:** склеить `4K`-сегменты и мосты (или `24 fps` таймлайн целиком) и наложить единый несжатый мастер **ElevenLabs STS** `-14 LUFS` целиком.
5. **Операционный предел MCP:** 10-с `flow_edit_video` занимает `180–235 с`, что упирается в 3-мин таймаут `call_mcp_tool` — для `10–15 с` клипов запускать `Flow2APIClient` напрямую на VPS (`read=600s`, `gen_retries=2`).

### Утверждённые copy-paste промпты для `5 с + 5 с` стыков

**Вариант A — Побитовый `dolly-arc / push-in` (`v5_beat_timeline_arc`, лучший для смены планов со столом `CAM1 → CAM2`):**
```text
[0.0s-3.2s] Identical untouched original footage and Russian voice/lip-sync of the speaker, locked framing and lighting. [3.2s-6.8s] Seamless unbroken continuous shot with zero hard cuts while keeping speech natural and synced to the audio: camera performs a confident, smooth cinematic dolly-arc glide around the studio desk with a subtle push-in, smoothly transforming the first camera angle into the second camera angle without face distortion or flicker. [6.8s-10.0s] Settle smoothly back into the exact untouched original footage and lip-sync of the second angle.
```

**Вариант B — Быстрый оптический `zoom + speed-blur` (`v2_mid_window_24s_zoom`, лучший при коротком окне и входе/выходе в крупный план):**
```text
Keep the exact Russian speech audio, voice timbre, and lip-sync of [0.0s-3.7s] and [6.3s-10.0s] completely unchanged—exact same framing, camera distance, microphone position, facial expression, and lighting. Fix ONLY the jump cut at 5.0s inside [3.8s-6.2s]: replace the hard snap with a smooth, fast optical zoom-out and speed-blur pulse centered on the speaker's eyes that flows naturally from the first shot directly into the second shot, locking cleanly onto original footage and audio by 6.3s.
```

**Вариант C — Короткий центрированный `whip pan` (`m2c_short_whip_center`, для резкой смены двух разных локаций/столов):**
```text
The input video has a jump cut at 5.0 seconds between two camera angles. Keep [0.0s-2.0s] and [8.0s-10.0s] 100% unchanged from the source video. ONLY inside [4.5s-5.5s], turn the hard cut into a very quick, tight horizontal whip-pan camera sweep with clean optical motion blur while keeping the speaker centered in frame, landing smoothly onto the second angle by 5.6s and returning cleanly to the exact original motion. Preserve exact subject identity, realistic anatomy, and studio background.
```

**Вариант D — Базовое прямое сведение (`m1a_direct_smooth`) и мягкая дуга (`m2a_cinematic_arc`):**
- `m1a_direct_smooth`: *"Fix ONLY the middle section around 5.0s: eliminate the sudden cut and create smooth, physically natural continuous movement connecting the end of the first shot into the beginning of the second shot with zero distortion..."* + жёстко `[0.0s-2.0s]` и `[8.0s-10.0s]` без изменений (для роликов с паузой на стыке).
- `m2a_cinematic_arc`: *"Across the middle [3.0s-7.0s], replace the jump cut with a smooth, motivated cinematic camera orbit / gentle push transition..."* (хорошо работает на разных ракурсах; если на стыке идёт речь — обязательно подавать клип с аудио).
