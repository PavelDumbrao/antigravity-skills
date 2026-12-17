---
name: flow-avatar-reels
description: >-
  Производство 55–60-секундных вертикальных Reels в нативном 4K (2160×3840 @ 24 fps, 9:16) с аватаром Павла на базе Google Flow (золотой стандарт 4×13–15 с одиночных шотов с 3 канонических камер CAM1/CAM2/CAM3 + нативный Flow 4K апскейл veo_3_1_upsampler_4k + ElevenLabs STS <YOUR_ELEVENLABS_VOICE_ID> + Remotion 4K на 24 контейнерах Modal acc1; резерв RVC v2 / Seed-VC v1 или 2×30 с extend + RealESRGAN 4K). Use when Павел просит «сделай 60-с видео/рилс через Flow», «4K рилс с моим аватаром», «3 ракурса через Flow», «переозвучь моим голосом / Speech-to-Speech».
---

# `flow-avatar-reels`: 60-с Reels в нативном 4K (Каноническая триада 3 камер + Google Flow 4×13–15 с + Native Flow 4K + ElevenLabs STS + Remotion 4K)

Отработанный конвейер создания вертикального видео `55–60 с` (**нативный Google Flow 4K `2160×3840 @ 24 fps`, `~27 Mbps`, `H.264/AAC 256k`, `-14.0 LUFS`, без BGM**) на Hostinger VPS через `flow2api` + `Modal acc1` с сохранением настоящих серо-зелёных глаз Павла, 5,2× киношной детализацией пор/бороды/микрофона и **Speech-to-Speech переозвучкой в голос Павла (№1: официальный ElevenLabs `eleven_multilingual_sts_v2`, PVC `<YOUR_ELEVENLABS_VOICE_ID>`; резерв №2: Vibi; open-source резерв №3: `Personal RVC v2` / `Seed-VC v1`)**.

---

> **Полный воркфлоу от идеи до 60-с 4K-ролика под ключ (обновлено 16.12.2026):** [docs/end-to-end-60s-workflow.md](docs/end-to-end-60s-workflow.md) — `720p` база → аудит речи (`scribe_v2` + `argon_advisor.py`) и ремонт через `flow_edit_video` (`r2` хвост / `t2` `-an`) → единый **ElevenLabs Speech-to-Speech (`<YOUR_ELEVENLABS_VOICE_ID>`)** → бесшовные V2V-стыки со звуком (`pre-4K SSIM ≥ 0.90` + проверка середины стыка!) → нативный Flow `4K` + запечённые B-roll + синхронные `props` в Remotion `4K`.

## 0. Золотой стандарт №1 (утверждено Павлом 14.12.2026: «вот тепреь ТОП!», `message_id: 1242932–1242933`)

> **Почему `4×13–15 с` одиночных шотов вместо `2×30 с extend`:**
> - На `extend`-цепочках `20–30 с` Google Flow **полностью отключает и `1080p`, и `4K`** (в UI остаются только `270p GIF` и `720p`).
> - На одиночных шотах **`≤ 15 с`** работает нативный серверный апскейл **`omni-1.2-flash-upscale-4k-portrait` (`p0UkFb`, `veo_3_1_upsampler_4k`)**, который даёт **в 5,2 раза более высокую резкость** (`Laplacian 67.1` против `12.8` у `RealESRGAN_x2plus`, живые поры, волоски бороды, текстура Shure SM7B, 100% сохранение глаз) и убирает любые швы/телепортации рук от `extend`.
> - Смена 3 канонических планов (`CAM1 → CAM2 → CAM3 крупный план → CAM1`) + 3 нативных 4K B-roll даёт киношную динамику Reels.

### Архитектура эталона `NativeFlow4K` (7 шагов)
1. **Каноническая триада 3 камер Павла** (`$HOME/Documents/AI-Assets/Pavel/canonical/`):
   - **`CAM1`** (`pavel_master_scene1_front_varA.png`): фронтальный средний план, стол, Shure SM7B слева (`shot1`, `shot4`).
   - **`CAM2`** (`pavel_master_scene2_dynamic34.png`): динамичный 3/4 план, Shure SM7B справа (`shot2`).
   - **`CAM3`** (`pavel_master_scene3_closeup.png`): выразительный крупный план с акцентом на серо-зелёные глаза + Shure SM7B (`shot3`, без жестов рук в кадре).
   - В каждый промпт обязательно вставлять `identity_lock` (`gray-green eyes with warm golden-amber central heterochromia ring around pupils, warm neutral 5600K studio white balance, NO green or teal color cast`) и `hand_rules` (кроме `CAM3`).
2. **Параллельная генерация базы `720p` (7 потоков в `flow2api`):**
   - `4 × A-roll` одиночных шота (`omni-1.2-flash-13s-portrait` для ~30 слов, `omni-1.2-flash-15s-portrait` для ~31–34 слов — подбирать длину так, чтобы речь заканчивалась за `0.5–1.2 с` до конца и Flow не добивал хвост повтором).
   - `3–4 × B-roll` по `4 с` (`omni-1.2-flash-4s-portrait`, без речи/музыки/логотипов, тёплый тёмный студийный стиль `5600K`).
   - Скрипт-шаблон: `scripts/native4k/gen_4x15s_shots.py`.
3. **Двойной речевой гейт ДО траты 4K-кредитов:**
   - `Vibi Scribe v2`: `ratio >= 0.96`, `|len(n_stt) - len(n_ref)| <= 1`, наличие `must_end_with`, 0 подрядных повторов, 0 аномально длинных слов (`> 1.05 с` — признак скрытого заикания).
   - **Обязательная прослушка MP3 каждого шота ушами (`read_file`):** если Flow договорил повтор в самом хвосте после конца фразы (как было на `12.40–14.10 с`), не перегенерировать — чисто обрезать по тихой паузе на границе `24 fps`.
4. **Нативный Google Flow 4K-апскейл по API (`scripts/native4k/upscale_all_flow4k.py`):**
   - Модель `omni-1.2-flash-upscale-4k-portrait` (`upsample://<MEDIA_ID>`, `p0UkFb`: `upsample_res_val=3`, `veo_3_1_upsampler_4k`, забор подписанной ссылки через `as29s`).
   - Запускать **по 3 потока одновременно** (с джиттером `2.5 с`) — 7/7 клипов апскейлятся в `2160×3840 @ 24 fps` (`11–15 Mbps`) за ~`5–6 мин` с 0 ошибок.
   - Цена: `50` бонусов за 4–10 с, `65` за 13 с, `75` за 15 с (итого ~`440` бонусов за 4K-апскейл всех 7 клипов; весь ролик «под ключ» в чистом прогоне ≈ **`700–750` бонусов** из `25 000`/мес Ultra-квоты).
5. **Голос Павла (№1 — официальный ElevenLabs STS, `~3.5 с/шот`):**
   - **Приоритет №1:** официальный **ElevenLabs `eleven_multilingual_sts_v2`** (`api.elevenlabs.io/v1/speech-to-speech/<YOUR_ELEVENLABS_VOICE_ID>`, `remove_background_noise=true`, `stability=0.45`, `similarity_boost=0.85`, `WavLM-SV ~0.980`) с ключом `/root/.elevenlabs.env`. Запас №2 — **Vibi**, open-source резерв №3 — **Personal RVC v2** / **Seed-VC v1** (`Modal acc1`, если квота ElevenLabs исчерпана).
   - Полировка речи (`highpass=75`, мягкий `loudnorm=I=-14:TP=-1.5:LRA=7`, **без BGM**), прослушка/аудит `argon_advisor.py` и пословные тайминги `scribe_v2`.
6. **Покадровая сборка `24 fps` + Нативный 4K Remotion (`scripts/native4k/prep_remotion_4k.py` + `NativeFlow4K.tsx`):**
   - Каждый 4K-шот и его RVC WAV подгоняются к **точному целому числу кадров `24 fps`** (`0.000 с` дрейфа липсинка на стыках, промежуточный `CRF 12` сохраняет 100% микродетализации).
   - Проверить RGB углов фона всех камер (`<= 3 RGB` отклонение без зелёного тинта; при дрейфе — `curves`).
   - Заголовки `ВАЙБ-КОДИНГ` / `ПРОДАКТ` и шаговую плашку ставить **чисто в верхний воздух над головой** (без альфа-масок поверх лица/глаз — 100% нетронутые нативные 4K-пиксели Павла!), субтитры-караоке `Montserrat 900` (`#FFE14D`) из `Vibi STT` с нормализацией `Вайб-кодинг` / `продакт`.
   - Облачный рендер на **24 контейнерах Modal `acc1`** (`--fps 24 --scale 2 --crf=15`, `AAC 256k`, ~`3–4 мин`, ~\$0.10) → честный `2160×3840 @ 24 fps`, `~27 Mbps`, `BLACK=0`, `FREEZE=0`.
7. **Обязательный визуальный 4K QA и доставка:**
   - Снять и просмотреть через `read_file` **1:1 4K-кропы лица/глаз всех 3 камер (`CAM1`, `CAM2`, `CAM3`) + 8-кадровый лист**; проверить `ffprobe`, `blackdetect`, `freezedetect`.
   - Доставить в Избранное (`me`) через Telethon `StringSession` (`/etc/telegram-scripts/session.env`) **двумя сообщениями**: потоковый 4K-просмотр (`supports_streaming=True` + обложка) + несжатый мастер (`force_document=True`).

---

## 0.1. Резервные режимы и ключевые инварианты

- **Главный S2S-стандарт поверх нативного липсинка Flow (обновлено Павлом 16.12.2026):** **№1 официальный ElevenLabs Speech-to-Speech** (`eleven_multilingual_sts_v2`, PVC `<YOUR_ELEVENLABS_VOICE_ID>`, `WavLM-SV ~0.980`). Резерв №2 — **Vibi**; open-source резерв №3 — **Personal RVC v2** (`pavel2_200e_22000s.pth`) или **Seed-VC v1 (`f0auto`, `44.1 kHz`)** по рефу `pavel_pvc_ref1_20s.wav`.
- **Чистый TTS с нуля (без нативного липсинка):** **№1 официальный ElevenLabs** (`eleven_v4_turbo` / `eleven_v4`, PVC `<YOUR_ELEVENLABS_VOICE_ID>`); резерв №2 — **Vibi**; open-source резерв №3 — **Fish Audio Drama 3** (`fish-drama3-pavel-voice`) или **OmniVoice**.
- **Резерв для непрерывных 30-сек планов без склеек (`2×30 с extend`):** если принципиально нужен 30-секундный план одной камерой без смены ракурса, использовать `2×30 с extend` (см. разделы 1–4 ниже) + нейро-апскейл `RealESRGAN_x2plus` (`10× L4` на Modal `acc1`) + Remotion 4K (`--scale 2 --fps 30`).
- **КРИТИЧЕСКИЙ ЗАПРЕТ (`ad_pavel.mp3`):** `/root/work/seedtts/ad_pavel.mp3` — **НЕ голос Павла**, это чужой синтетический диктор из OpenRouter (`/root/work/seedtts/tts.py`). Никогда не использовать его и телефонный 16 кГц `ref_pavel_real.wav` в качестве `--ref`.
- **Тяжёлые расчёты строго на VPS (`ssh hostinger`):** во все `ffmpeg`-команды передавать `-nostdin`. Секреты (`.secrets.env`, `vibi.env`, `session.env`, HF token) в stdout/доки не выводить.

---

## 1. Подготовка сценария и визуальных референсов

1. **Утверждённая каноническая триада Павла (НЕ старый `v_scene_waist.jpg`, где потерян цвет глаз!):**
   - `CAM1` (фронтальный подкаст-план): `$HOME/Documents/AI-Assets/Pavel/canonical/pavel_master_scene1_front_varA.png` (копия на VPS: `/root/work/flow-vibecoding-canonical/refs/pavel_master_scene1_front_varA.png`).
   - `CAM2` (динамичный 3/4 ракурс в той же студии): `$HOME/Documents/AI-Assets/Pavel/canonical/pavel_master_scene2_dynamic34.png` (копия на VPS: `/root/work/flow-vibecoding-canonical/refs/pavel_master_scene2_dynamic34.png`).
   - **Обязательный `identity_lock` в каждом промпте Flow:** фиксировать `gray-green eyes with warm golden-amber central heterochromia ring around pupils, warm neutral 5600K studio white balance, identical warm dark studio background, NO green or teal color cast on background or skin`.
   - **Обязательный пост-колор-матчинг `CAM2 → CAM1`:** после генерации в Flow сверять RGB/Lab углов фона по всем 6 блокам и подгонять `CAM2` к `CAM1` через `curves` до разницы `<= 1–2 RGB`.
   - **Маски для текста за спиной (`hyperframes@0.8.172 remove-background`):** обязательно чистить остаточную альфу фона через `ffmpeg -vf "format=yuva420p,lut=a=if(lt(val\,65)\,0\,val)"`, чтобы фон не светлел при появлении титра. Зум держать плавным `1.00×–1.045×` без рывков.
2. **Жёсткие правила промптов 10-секундных блоков (`scenes.json`):**
   - **Объём и темп:** каждый 10-с блок = ровно **20–21 слово** в спокойном темпе (`at a steady, clear, natural conversational pace`). Слишком короткая фраза (~15 слов) или темп `briskly` заставляют Flow заполнять остаток времени повторами-филлерами.
   - **Никаких замираний в промежуточных блоках (`step 0, 1`):** запрещено писать `pause`, `mouth closed`, `clasping hands`. Финальная реплика заканчивается `[9.0-10s]` спокойной улыбкой; только в самом последнем блоке (блок 5) рот плавно закрывается.
   - **Запрет украшений и счёта на пальцах:** в каждый промпт добавлять:
     `Bare hands with NO rings, NO jewelry, NO watch. Relaxed natural open-hand conversational gestures kept low near lower chest and stomach (never raised high near upper chest or chin, never counting on fingers, never holding fingers up stiffly, keeping upper black turtleneck completely clear), five natural fingers.`
   - **Чистая фонетика:** избегать стыков согласных вроде `с-с` («сейчас, соберёт»), дефисов и кавычек в `spoken`.

---

## 2. Генерация 2×30 с цепочек с пошаговым гейтом (`scripts/generate_chains.py`)

```bash
python3 scripts/generate_chains.py --workdir /root/work/<project> --scenes scenes.json --chain all
```

- На **каждом** шаге (`step 0, 1, 2`) сразу снимается 10.2-с хвост аудио и прогоняется через `Vibi Scribe v2`:
  - `ratio >= 0.98`, **строгое равенство числа слов `len(n_stt) == len(n_ref)`**, наличие `must_end_with`, **0** повторов 1/2/3-словных фраз и skip-повторов через 1–2 слова.
- **Обязательная проверка ушами и глазами до озвучки:** `Vibi Scribe v2` иногда сглаживает эхо-заикания (`«сам, сам»`, `«соберёт рабоч-соберёт»`) в `ratio=1.0`. Поэтому сразу после `generate_chains.py` выгрузить контакт-листы швов `cam1_check.jpg` / `cam2_check.jpg` и MP3-хвосты последних блоков, прослушать ушами и просмотреть глазами (`read_file`). При локальном браке перегенерировать только сломанный шаг: `--chain cam2 --force-step <1|2>`.

---

## 3. Сборка `master_1080p.mp4` и переозвучка (`Fish Audio Drama 3` + `InfiniteTalk V2V`)

1. Снять полный `Vibi STT` и 20ms RMS хвостов `cam1_step2.mp4` и `cam2_step2.mp4`, чтобы точно отрезать пустой старт и лишние «договорки» в конце (оставить `~0.5–0.8 с` живой улыбки).
2. Апскейлить и склеить: `scale=1080:1920:flags=lanczos,unsharp=3:3:0.35,fps=30,setsar=1` (для `CAM2` — предварительно `crop=iw*0.80:ih*0.80:(iw-ow)/2:ih*0.03` + цветоматчинг).
3. Разрезать `master_raw.wav` **строго по паузам речи на чанки по ~10–15 с** (монолитный 60-с файл на HF Space зависает; слишком длинный чанк повышает риск эхо-повторов).
4. Сгенерировать студийную озвучку в `Fish Audio Drama 3` (`fish-drama3-pavel-voice`, `Modal acc2 H100`) по 2 сида (`42`/`107`) и прогнать видимые A-roll сцены через `infinitetalk-v2v-modal` (`Modal acc2 A100`, `1072×1424`) или `ElevenLabs STS PVC`.

## 4. RMS-субтитры без сирот и обложка (`scripts/build_subs_and_final.py`)

```bash
python3 scripts/build_subs_and_final.py --workdir /root/work/<project> --scenes scenes.json
```

- **Безопасная полоса:** на `1080×1920` проверить 6 кадров `CAM1 + крупный CAM2` с Y-сеткой. Оптимальный `MarginV = 650` (`y ≈ 1140..1280` — строго ниже подбородка/воротника и выше пальцев, шрифт `Montserrat` `Fontsize=56`, `Bold=-1`, `Outline=3.5`, `Shadow=2`, подсветка `#FFE066` = `&H0066E0FF`).
- **Анти-сироты и исчезновение в паузах:**
  - Группировать слова по **исходным `raw_timings`** (из STT до RMS-подрезки!) с порогом разрыва **`gap > 0.45s`**, иначе после RMS-подрезки слова вроде `не`, `их`, `быстрее` отрываются в мигающие одиночные вспышки по `0.17–0.23 с`.
  - Вторым проходом принудительно склеивать любые оставшиеся 1-словные группы с соседней группой внутри предложения (`1-word orphans: 0`).
  - Группы не пересекают склейку камер `cam1_cam2_seam`; `g_end = min(last_word_end + 0.08, next_group_start)`.
- **Обложка:** вырезать чистый кадр **без субтитров** из `master_1080p.mp4` на паузе с открытыми глазами и уверенной улыбкой; обязательно проверить кадр через `read_file` (защита от моргания).

---

## 5. Двойной командный QA с Google Gemini 4 Argon (`scripts/run_argon_pair.py`)

Сжать компактную 720p-копию (`~7–10 МБ`, `30 fps`), создать изолированную подпапку `qa2_dir` с хардлинком `ln -f` (защита от `exit 75: Project directory is currently locked`) и запустить двух независимых Pro-воркеров параллельно (`-w 1` и `-w 8`, `--no-failover -m gemini-pro-orchestrator-argon -n -t 420`):

```bash
python3 scripts/run_argon_pair.py --workdir /root/work/<project> --video qa_720p.mp4 --tag argon_r1 --w1 1 --w2 8
```

- В промпте **явно требовать смотреть видео напрямую через нативный `read_file` без запуска субагентов и массовых ffmpeg-нарезок** (иначе `frame by frame` уводит Argon в `exit_code: 3 print_timeout`).
- Каждый найденный `CRITICAL`/`MAJOR` перепроверить лично по кадрам/аудио (`read_file`), точечно исправить подтверждённые дефекты и прогнать Раунд 2 (`--tag argon_r2`) до `0` подтверждённых `CRITICAL`/`MAJOR`.

---

## 6. Технический ОТК и доставка в Telegram

1. `ffprobe`: `1080×1920`, `30 fps`, `h264/yuv420p`, `aac 48 kHz`, `|video_dur - audio_dur| <= 0.01s`.
2. `ebur128=peak=true`: `-15.0 .. -13.0 LUFS`, `True peak <= -1.0 dBFS`.
3. `blackdetect=d=0.1:pix_th=0.1` и `freezedetect=n=0.003:d=0.6`: `0` срабатываний.
4. Отправка в Избранное (`chat_id: "me"`) строго через Telethon user-сессию: сначала `--dry-run`, затем 1 live-вызов `/opt/telegram-api-engine/venv/bin/python3 /opt/video-skills/outfit-swap/send_saved.py <mp4> "<caption>" --thumb <cover.jpg>`; проверить `systemctl is-active telegram-api-engine.service` (`active`).

---

## Экономика и ресурсы (60-с ролик, данные боевого прогона 12.12.2026)

| Этап | Инструмент | Чистая цена следующего ролика |
|---|---|---|
| **2-й ракурс (`CAM2`)** | Google Flow (`Nano Banana 3` 2K) | **`0` кр.** |
| **Видео 60 с (`2×30 с`)** | Google Flow (`omni-1.2-flash` + `extend`) | **`180–300` кр. Ultra** (~**1%** от `25 000`/мес; при отладке до ~`630` кр.) |
| **Голос Павла (`Drama 3` + `V2V`)** | `Fish Audio Drama 3` + `InfiniteTalk` (`Modal acc2`) | Бюджет `Modal acc2` (~\$0.2–0.8 за ролик) |
| **Командный QA (`2× Argon`)** | `agy-worker` (`w1` + `w8`, Google AI Pro) | **`0 ₽`** (в квоте подписки, ~2–4 мин на раунд) |
| **STT-гейт + тайминги** | `Vibi Scribe v2` | Микро-расход баланса (или **`0 ₽`**, если переключить на Whisper `127.0.0.1:9000` на VPS) |
| **Монтаж, кроп, Telegram** | Hostinger VPS (`ffmpeg` + Telethon) | **`0 ₽`** |

---

## Smoke tests
- `python3 -m py_compile ~/.agents/skills/flow-avatar-reels/scripts/*.py` → `exit 0`.
- `python3 ~/.agents/skills/flow-avatar-reels/scripts/revoice_pavel.py --help` / `build_subs_and_final.py --help` / `run_argon_pair.py --help` → чистый вывод флагов без секретов.
- Боевой прогон `pavel_vibecoding_v3_r2` (12.12.2026): 2 раунда Argon QA (`w8: PASS`, `w1: 0 critical`), `1080×1920`, `59.53 s`, `-14.6 LUFS`, доставлено в Telegram `message_id: 1242017`.
- Финальная переозвучка в настоящий голос Павла (`pavel_vibecoding_v3_realvoice.mp4`, 12.12.2026): 6 чанков через `revoice_pavel` (поймал и перегнал `+5451 мс` на `real_p2a` с `--no-align`), прослушаны все 4 среза `0–60 с`, ремукс `-c:v copy`, `1080×1920`, `30 fps`, `59.53 с`, `-14.0 LUFS`, `True peak: -3.0 dBFS`, доставлено в Telegram `message_id: 1242173`.

## Red flags
- Использовать `/root/work/seedtts/ad_pavel.mp3` (синтетический голос OpenRouter, не голос Павла!) или телефонный 16 кГц `ref_pavel_real.wav`.
- Пропускать `Vibi STT` с `ratio=1.0` без прослушивания хвостов ушами (`Vibi` сглаживает заикания).
- Запускать два `agy-worker` на один `-d <dir>` (`exit 75`) или без запрета на массовые контакт-листы (`exit_code: 3`).
- Нарезать субтитры по `gap > 0.25s` после RMS-подрезки (даёт 1-словные мигающие сироты).

## Грабли / Уроки
- При `active_tokens: 0` в `flow2api` обновлять cookie через `f2a.sh tunnel && connect_account.sh all` и удалять `/tmp/f2a_accounts.json`, а не уходить в `vids2api` нарезку. _(Antigravity · модель не указана харнессом · 12.12.2026)_
- **Дрейф громкости при однопроходном `loudnorm` + `apad`:** на выходе ремукса `ebur128` показал `-15.3 LUFS` вместо целевых `-14.0 LUFS` из-за тишины `apad` в хвосте и однопроходного режима → всегда снимать контрольный `ebur128=peak=true` уже на финальном MP4 и при необходимости дотягивать `--gain-db` (например `+1.3 dB`) до точных `-14.0 LUFS`. _(Antigravity · Gemini 4 Neon (XHigh) · 13.12.2026)_
- **Скрытые повторы/заикания Flow маскируются `Vibi Scribe v2` в аномально длинные токены (`>0.95 с`):** Flow в `cam1_step2` запнулся (`«размытый за- размытый запрос»`, `«хруп- хрупкий»`), но Vibi сгладил текст в чистый `ratio=1.0`, схлопнув повтор в один токен `1.48 с` → в гейте ловить аномальную длительность слов (`>0.95 с`) и обязательно отслушивать хвост каждого нового `extend`-блока ушами (или гнать 2 параллельных дубля и выбирать чистый на слух) ДО сборки. _(Antigravity · Gemini 4 Neon (High) · 13.12.2026)_
- **Надёжный 4K-конвейер (`2160×3840 @ 30 fps`) без преэмпшена H100:** `SeedVR2 3B` на 10× `H100` (`acc2`) упирается в очередь/преэмпшен H100 и жжёт квоту, тогда как **`RealESRGAN_x2plus` FP16 (`spandrel`, 10× `L4` на `acc1`, `~9.5 мин`) + точная подрезка кадров перед склейкой + 24 контейнера `Modal acc1` (`--scale 2 --crf=15`, `public_4k/`, `~136 с`)** даёт честный `2160×3840 @ 29 Мбит/с` с 100% сохранением канонических глаз и цвета фона без диффузионных галлюцинаций. _(Antigravity · Gemini 4 Neon (High) · 13.12.2026)_
- **`vids2api` `mode: animate` (`1080×1920`) падает с `upstream_http_500 / status=unknown` на тяжёлых PNG (>3 МБ) и кладёт звезду Gemini в правый нижний угол:** сырой PNG (~4.1 Мб в base64) уводит запрос в бесконечный поллинг `status=unknown` → перед отправкой ресайзить реф в `1080×1920` JPEG (~230 КБ, `~310K` base64), прерывать поллинг сразу на `status=="unknown"`, а звезду (`x≈864..935, y≈1704..1775`) затирать мягким патчем (+10 px запас по ядру) из чистого исходного рефа с подгонкой яркости по рамке. _(Antigravity · модель не указана харнессом · 14.12.2026)_
- **Ложные отказы STT-гейта на паузах со знаками препинания:** `Vibi Scribe v2` приклеивает паузу после запятой/точки к длительности предшествующего слова (`компьютер,=1.24 с`, `бесплатно.=1.14 с`), что срабатывает как `long_word_stutter > 0.95 с` и сжигает кредиты Flow впустую → для токенов со знаками препинания в конце проверять запись ушами (`read_file`) или учитывать паузу до следующего слова перед перезапуском шага. _(Antigravity · модель не указана харнессом · 14.12.2026)_
- **Слипание слов караоке-субтитров и z-order перебивок в Remotion 4K (`--scale 2`):** при `gap: "8px 15px"`, `10px` stroke и `scale(1.06)` длинные русские слова слипаются (`монтируютролики`), а плашки без обрезки конца залезают поверх перебивок швов → задавать `gap: "12px 26px"`, `WebkitTextStroke: "8px"`, `scale(1.03)` и `padding: "0 4px"`, а полноэкранные перебивки швов (`~9 с`, `~19 с`, `~38 с`) держать строго на верхнем z-index (выше всех плашек и субтитров) с обрезкой предыдущих плашек до старта перебивки. _(Antigravity · модель не указана харнессом · 14.12.2026)_
- **Пропажа локальных весов RVC на VPS после очистки диска и лимит `Modal acc2`:** при запуске `build_rvc_audio.py` без префлайта выяснилось, что `/root/work/applio/Applio` и `pavel2_200e_22000s.pth` отсутствуют на VPS, а `Modal acc2` упёрся в биллинг-лимит → перед этапом озвучки проверять наличие `/root/work/applio/Applio` и `pavel2`, и при отсутствии сразу запускать документированный резерв **Seed-VC v1 (`f0auto`, `44.1 kHz` BigVGAN v2)** на активном `Modal acc1` (`WavLM-SV = 0.9845`, `I = -14.0 LUFS`). _(Antigravity · Gemini 4 Neon (High) · 14.12.2026)_
- **Лимит `-t 1800` у внешнего `agy-worker` на полном 6-сценном `NativeFlow4K` + обратные кавычки в `zsh`:** полный прогон (6 рефов → 6×10 с видео → 6×4K апскейл → S2S → Remotion 4K → 2× Argon QA → Telegram) занимает ~45–55 мин и рвётся по `-t 1800`, а инлайн-промпт с обратными кавычками в двойных кавычках `zsh` исполняется как command substitution → для длинного `NativeFlow4K` ставить `-t 3600` (либо делить на 2 этапа) и ВСЕГДА передавать промпт через `cat <<'EOF' > prompt.txt` и `"$(cat prompt.txt)"`. _(Antigravity · Gemini 4 Neon (High) · 14.12.2026)_
- **Бесшовные переходы между камерами (`CAM1 → CAM2 → CAM3 → CAM1`) через Omni V2V без потери липсинка и без швов 4K-апскейла:** нарезать `5 с + 5 с` вокруг стыка **уже с готовой речью (`ElevenLabs STS` внутри MP4)**, прогонять через `flow_edit_video` по формуле `v5_beat_timeline_arc` (для `CAM2↔CAM3` **`v2zoom` может оставлять жёсткую склейку или чёрный квадрат в левом верхнем углу** → обязательно проверять не только `frame0/frame239 SSIM >= 0.90`, но и **минимальный межкадровый `SSIM` в середине `frames 85..155`** + визуальные 24fps-кадры до 4K-апскейла!). _(Antigravity · модель не указана харнессом · 16.12.2026)_
- **Мерцание B-roll и субтитров на 1 кадр в Remotion 4K (`DynamicReels4K.tsx` + `--concurrency=8` на `Modal`):** `useEffect` + `fetch("job_manifest.json")` с таймаутом `5000ms → DEFAULT_MANIFEST` при одновременном декодировании нескольких 4K `<OffthreadVideo>` (`hermes_aroll_4k.mp4` + `broll*.mp4`) на `--concurrency=8` приводит к срабатыванию `DEFAULT_MANIFEST` на медленных вкладках внутри чанка (кадры `1072..1121` и каждый 8-й кадр `466, 474, 482, 490`: исчезают титры и B-roll) → **обязательно:** (1) B-roll перебивки запекать в `ffmpeg` в единый чистый `4K`-фон без конкурирующих `<BrollLayer>` `<OffthreadVideo>`; (2) передавать `manifest` синхронно из `Root.tsx calculateMetadata → props` без per-tab `fetch()` и без тихого отката на `DEFAULT_MANIFEST`; (3) ставить `--concurrency=4` при `--scale=2`; (4) прогонять покадровый 24fps детектор осцилляций (`d01/d12/d02`) по всему финальному MP4 и 0.1с контакт-лист через `read_file`. _(Antigravity · модель не указана харнессом · 16.12.2026)_
- **Скрытый сдвиг липсинка `-260 ms` в середине V2V-мостов (`dolly-arc`) и ремонт через HeyGen `create_lipsync` + 4K-маску рта (проверено 17.12.2026 на `seam1`):** Omni V2V при активном движении камеры (`dolly-arc` на `[3.2–6.8s]`) может смещать внутреннюю речь и губы на `200–300 ms` (`~6.5 кадров` в `seam1_v5arc_v2v.mp4`) даже при `SSIM >= 0.90` → **обязательно** снимать 20мс кросс-корреляцию огибающей аудио (`src` vs `v2v` по окнам 2 с) ДО 4K-сборки. При сдвиге `> ±100 ms` прогнать проблемный 10-с мост через **HeyGen `create_lipsync`** (`mode: "precision"`, через `heygen-director` Pro-кредиты = `1 кр./10 с`, предварительно вклеив родное V2V-аудио к немому 4K через `-c:v copy -c:a copy`), а для возврата нативной 4K-резкости глаз/лба скомпозитить только область рта через `ffmpeg` difference-guided `rgb24` `maskedmerge` + `cas=0.30` (строго в `rgb24`, иначе в `yuv420p` вылезает цветовой сдвиг UV). _(Antigravity · модель не указана харнессом · 17.12.2026)_

---

## Авторство и история правок
| Дата | Харнесс · модель | Что сделано |
|---|---|---|
| 17.12.2026 | Antigravity · модель не указана харнессом | Добавлен урок по диагностике сдвига липсинка `-260 ms` на V2V-мостах (20мс огибающая до 4K) и ремонту 10-с 4K-моста через HeyGen `create_lipsync` (`precision`, `1` Pro-кредит) + 4K-композит маски рта в `rgb24` (`pavel_hermes_agents_50s_4K_MASTER_v3.mp4`) |
| 16.12.2026 | Antigravity · модель не указана харнессом | Поставлен **ElevenLabs STS (`<YOUR_ELEVENLABS_VOICE_ID>`)** на 1-е место везде; зафиксированы грабли мерцания Remotion 4K (`DEFAULT_MANIFEST` race + конкурирующие `<OffthreadVideo>`) и ложно-пройденного шва `v2zoom` без проверки середины стыка `frames 85..155` |
|---|---|---|
| 12.12.2026 | Antigravity · модель не указана харнессом | Создан скилл `flow-avatar-reels` (`SKILL.md` + переиспользуемые `scripts/generate_chains.py`, `scripts/build_subs_and_final.py`, `scripts/run_argon_pair.py`) по итогам боевой сборки и командного QA `v3_r2` |
| 12.12.2026 | Antigravity · модель не указана харнессом | Зафиксирован утверждённый Павлом живой эталон голоса `/opt/video-skills/refs/pavel_voice_real_canonical_10s.wav` (`sha256: 69ecbe50…`, исходник `1231552_pavel_voice.oga` + `1225686_pavel_voice.oga`) |
| 13.12.2026 | Antigravity · Gemini 4 Neon (XHigh) | Добавлен скрипт 6-чанковой переозвучки `scripts/revoice_pavel.py` (авто-RMS-паузы и защита `--no-align`), раздел экономики, итоги прогона `v3_realvoice` (`message_id: 1242173`, `-14.0 LUFS`) и 2 урока в «Грабли / Уроки» |
| 13.12.2026 | Antigravity · Gemini 4 Neon (XHigh) | Вычищен устаревший бесплатный HF VC; стандарт голоса Павла переведён на Fish Audio Drama 3 (`Modal acc2 H100`) + V2V lip-sync (`infinitetalk-v2v-modal`) и официальный ElevenLabs PVC |
| 13.12.2026 | Antigravity · Gemini 4 Neon (High) | Закреплён утверждённый Павлом канонический конвейер: триада `pavel_master_scene1_front_varA.png` + `pavel_master_scene2_dynamic34.png`, `identity_lock` на серо-зелёные глаза с «солнышком», color-match `CAM2→CAM1` (`0–1 RGB`), очистка альфы масок и главный S2S-стандарт **Personal RVC v2 (`pavel2_200e_22000s.pth`, `WavLM-SV 0.9881`, `message_id: 1242820`)** |
| 13.12.2026 | Antigravity · Gemini 4 Neon (High) | Зафиксированы уроки по детекции скрытых повторов Flow (аномально длинные слова STT `>0.95 с` + обязательная прослушка дублей) и боевому 4K-пайплайну `RealESRGAN_x2plus` (`10× L4`) + нативный Remotion `--scale 2` (`24 контейнера Modal acc1`, `2160×3840`, `message_id: 1242896–1242897`) |
| 14.12.2026 | Antigravity · Gemini 4 Neon (High) | Утверждён Павлом («вот тепреь ТОП!») и закреплён **Золотой стандарт №1 — Нативный Google Flow 4K**: `4×13–15 с` одиночных шотов с 3 канонических камер (`CAM1/CAM2/CAM3`) + `3–4×4 с` B-roll + нативный API-апскейл `omni-1.2-flash-upscale-4k-portrait` (`veo_3_1_upsampler_4k`, 5,2× резче RealESRGAN) + `Personal RVC v2` + `Remotion 4K @ 24 fps` (`2160×3840`, `26.9 Mbps`, `message_id: 1242932–1242933`); добавлены скрипты `scripts/native4k/` |
| 14.12.2026 | Antigravity · модель не указана харнессом | Добавлены 3 урока в «Грабли / Уроки» по итогам продакшена 4K-рекламы HC7 (`message_id: 1242967`): `vids2api` JPEG 230 КБ + патч звезды Gemini, ложные отказы STT-гейта на знаках препинания, интервалы караоке-субтитров и z-order перебивок швов в Remotion 4K |
| 14.12.2026 | Antigravity · Gemini 4 Neon (High) | Добавлены 2 урока в «Грабли / Уроки» по итогам 6-сценного лайфстайл-ролика `NativeFlow4K` (`message_id: 1243034 / 1243036`): префлайт наличия весов RVC / переход на `Seed-VC v1` (`Modal acc1`) и таймаут `-t 3600` + `<<'EOF'` при передаче промпта внешнему `agy-worker` |
| 16.12.2026 | Antigravity · Gemini 4 Hydrogen (High) | Добавлен проверенный рецепт бесшовных 4K-стыков между камерами через Omni V2V со звуком (`flow_edit_video` с `RVC v2` в MP4 → `pre-4K` SSIM-гейт → `flow_upscale_video 4k` → единый ремукс аудио) |
| 16.12.2026 | Antigravity · Gemini 4 Hydrogen (High) | Добавлен полный production-воркфлоу от идеи до 60-с 4K-ролика под ключ [docs/end-to-end-60s-workflow.md](docs/end-to-end-60s-workflow.md) (720p → аудит/V2V-ремонт `-an` → RVC v2 → V2V-стыки со звуком + `pre-4K SSIM` → 4K + Remotion) |
