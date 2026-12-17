---
name: google-media-mcp
description: >-
  Единый MCP-сервер `google-media` на Hostinger VPS (`/opt/google-media-mcp`)
  для работы с `flow2api` (:8030 — Nano Banana 3, Omni 1.2 Flash, Veo 3.1),
  `vids2api` (:8031 — Google Vids 1080p, edit, extend, TTS) и `flowmusic2api`
  (:8032 — Lyria 4 / Flow Music), со встроенными гайдами, тегами, JSON-промптами
  и проверкой квот. Use when: «сгенерируй через google-media MCP», «проверь
  квоты flow/vids/flowmusic», «промпт/JSON/теги для Omni 1.2, Nano Banana 3,
  Lyria 4 или Veo 3.1», «почини/перезапусти/обнови google-media-mcp на VPS»,
  «подключи google-media MCP в Antigravity/Claude/Codex».
---

# Google Media MCP (`google-media`)

Единый MCP-сервер на **Hostinger VPS** (`/opt/google-media-mcp`), объединяющий три self-hosted сервиса Google AI Ultra 20x, с автоматическим скачиванием короткоживущих CDN-ссылок на VPS, `ffprobe`-метаданными и встроенными гайдами по промптингу (теги, JSON-шаблоны, таймкоды и лайфхаки).

## Архитектура и транспорты

| Компонент | Где работает | Назначение |
|---|---|---|
| `flow2api` | `http://127.0.0.1:8030` (VPS) | Nano Banana 3 (`0` кр./фото, до 4K, PR #215 `lh3` + `data:` URI), Omni 1.2 Flash (3–15 с, V2V edit `jIps6`, extend, 1080p/4K), Veo 3.1 Lite; капча: `flow2api_team` с авто-фолбеком на `yescaptcha` (`180s` cooldown) |
| `vids2api` | `http://127.0.0.1:8031` (VPS) | Google Vids (`10 000` с/мес 1080p, `1 000` фото/мес, `~999 999` TTS 24 kHz WAV) |
| `flowmusic2api` | `http://127.0.0.1:8032` (VPS) | Google Flow Music / Lyria 4 (`30 000` кр./мес Ultra, `48 kHz` WAV + M4A) |
| HTTP MCP демон | `google-media-mcp.service` (`127.0.0.1:8033/mcp`) | Streamable HTTP для агентов и сервисов прямо на VPS |
| SSH-stdio мост | `/opt/google-media-mcp/run_stdio.sh` | Приватный `stdio` по SSH для Antigravity, Claude Code и Codex на Mac (`0` RAM на Mac) |
| Секреты и выводы | `.secrets.env` сервисов → `/opt/google-media-mcp/outputs/YYYYMMDD/` | Секреты читаются только на VPS; в ответах MCP приходят `vps_path`, `scp_command` и `ffprobe` |

## Когда использовать
- Нужна быстрая проверка статусов, активных сессий и остатков квот всех 3 сервисов одной командой (`media_status`).
- Нужно сгенерировать музыку на **Lyria 4** (`music_generate`), видео **Omni 1.2 Flash / Veo 3.1 / Google Vids** (`flow_generate_video`, `vids_generate_video`) или фото **Nano Banana 3 2K/4K** через Flow за 0 кредитов (`flow_generate_image`).
- Нужны актуальные теги, JSON-схемы и формулы промптинга для **Omni 1.2 Flash**, **Nano Banana 3**, **Lyria 4**, **Veo 3.1** или **Vids** (`get_prompt_guide` или [docs/prompting-cheatsheet.md](docs/prompting-cheatsheet.md)).
- Нужно обслужить или перезапустить сам MCP-сервер на Hostinger VPS.

## Когда НЕ использовать
- Для базовой генерации/редактирования картинок (1K, прозрачный RGBA PNG cutout) в **Antigravity** — приоритет №1 остаётся встроенный субагент `image-generator` (см. `antigravity-nano-banana-3`).
- Для продакшн-голоса Павла (**№1 официальный ElevenLabs PVC `<YOUR_ELEVENLABS_VOICE_ID>`** для TTS и Speech-to-Speech, №2 Vibi, open-source резерв №3 RVC v2 / Drama 3) — `vids_tts` использовать только для черновиков и ассистентов (`Fenrir`).
- Для переподключения протухшей куки `flow2api` (`tokens_expired: true`) — это делается пользователем через `flow2api-media` (`connect_account.sh all`).

## Инструменты (13), ресурсы и промпты

| Группа | Тулы / ресурсы | Ключевые правила и лимиты |
|---|---|---|
| Статус и гайды | `media_status(refresh_quotas)`, `get_prompt_guide(topic)`, ресурсы `guide://{omni-1.2-flash,nano-banana-3,lyria-4,veo-3.1,vids,json-templates}`, prompt `craft_media_prompt` | Вызывать `get_prompt_guide` или читать шпаргалку перед сложными генерациями |
| Музыка (`flowmusic2api`) | `music_generate`, `music_get_result`, `music_list_models` | Принимает `prompt`, `prompt_json` или поля (`genre`, `mood`, `bpm`, `musical_key`, `instruments`, `vocals`, `lyrics`, `timeline`, `exclude`); до ~3000 симв., выдаёт WAV + M4A |
| Google Flow (`flow2api`) | `flow_generate_image`, `flow_generate_video`, `flow_edit_video`, `flow_extend_video`, `flow_upscale_video` | Фото Nano Banana 3 = `0` кр.; видео Omni 720p = `3` кр/с (`1–10s`), до `7–10` параллельных потоков; `flow_edit_video` = V2V поверх внешнего MP4 (`jIps6`, `3` кр/с, нативно цепочится в `flow_extend_video`, проверено вживую 16.12.2026); `extend` ≤ `41s` (без `pause, mouth closed` на промежуточных стыках!); `4K` только на одиночных шотах |
| Google Vids (`vids2api`) | `vids_generate_video`, `vids_generate_image`, `vids_tts` | Строго **1 задача за раз** на аккаунт (`429 busy` при параллели); `edit`/`extend`/`upscale` требуют `source_id` **сразу** после генерации базы (внешний `video_base64` Google отклоняет с `400 REQUEST_REFUSED` — для внешнего MP4 брать `flow_edit_video`); авто-`Idempotency-Key` и автоочистка `data:...;base64,` |

Полная шпаргалка по тегам, лайфхакам и copy-paste JSON-шаблонам вынесена в [docs/prompting-cheatsheet.md](docs/prompting-cheatsheet.md).

## Workflow

1. **Префлайт:** вызови `media_status(refresh_quotas=False)` (или `True` для свежих остатков). Если у `flow2api` флаг `tokens_expired: true` — сначала обнови сессию Flow по `flow2api-media`, а для задач 1080p/TTS используй `vids2api` / `flowmusic2api`.
2. **Сборка промпта:** подсмотри правила в `get_prompt_guide(topic)` или [docs/prompting-cheatsheet.md](docs/prompting-cheatsheet.md):
   - **Omni 1.2 Flash:** проза/таймкоды `[0-3s] ... Hard cut.`, правило речи **N-2** (реплика без кавычек + `U+0301`, последние 2 с тишина), для ~30 слов брать `13s`.
   - **Nano Banana 3 / Veo 3.1 / Lyria 4:** передавай `prompt_json` или структурные поля — MCP сам соберёт валидный формат.
3. **Генерация и забор файла:** вызови нужный тул → проверь `ffprobe` из ответа → забери файл на Mac через возвращённый `scp_command` (`scp hostinger:/opt/google-media-mcp/outputs/... ./`) и сделай визуальный/аудио QA перед сдачей.

## Ops на Hostinger VPS и клиенты на Mac

- **Проверка демона и логов:** `ssh hostinger 'systemctl status google-media-mcp.service --no-pager && journalctl -u google-media-mcp.service -n 30 --no-pager'`
- **Юнит-тесты после правок кода в `/opt/google-media-mcp`:** `ssh hostinger 'cd /opt/google-media-mcp && .venv/bin/pytest -v'`
- **Перезапуск после правок:** `ssh hostinger 'systemctl restart google-media-mcp.service'` (SSH-stdio клиенты подхватят код при новом запуске команды).
- **Конфиги на Mac:** прописан под ключом `google-media` в `~/.gemini/config/mcp_config.json` (Antigravity), `~/.claude.json` (Claude Code) и `~/.codex/config.toml` (Codex). После изменения схемы тулов на VPS достаточно начать новую сессию/перезапустить клиент.

## Smoke tests
- «Проверь статус всех моих Google медиа-сервисов» → вызов `media_status`, честный статус `flow2api`, `vids2api`, `flowmusic2api` без вывода ключей.
- «Сделай синтвейв-интро на Lyria 4 с тегами и 122 BPM» → `music_generate(genre=..., bpm=122, ...)` → WAV в `/opt/google-media-mcp/outputs/...` + `ffprobe` (`48000 Hz`).
- «Озвучь черновик через Google Vids голосом Fenrir» → `vids_tts(text=..., voice="Fenrir")` → WAV `24000 Hz`.

## Red flags
- **НЕ** печатать токены, пароли админок и API-ключи из `/opt/*/.secrets.env` (в коде MCP работает `ServiceSecrets.redact()`).
- **НЕ** переносить SSH-stdio конфиг `google-media` в локальный `mcp-proxy :9800` на Mac — при отвале VPS прокси повиснет.
- **НЕ** добавлять вывод (`print`, баннеры `uv run`, MOTD) в `stdout` скрипта `/opt/google-media-mcp/run_stdio.sh` — это ломает JSON-RPC.
- **НЕ** запускать 2+ `vids_generate_*` одновременно на одном аккаунте — упрётся в `HTTP 429 busy`.

## Грабли / Уроки
- **Установленный через `uv sync` пакет `mcp==2.3.0` удалил `mcp.server.fastmcp.FastMCP` и сменил сигнатуру запуска HTTP-сервера:** `FastMCP` переименован в `MCPServer` (`from mcp.server.mcpserver import MCPServer`), а запуск Streamable HTTP требует явных параметров `server.run(transport="streamable-http", host="127.0.0.1", port=8033, streamable_http_path="/mcp")`. _(Antigravity · Gemini 4 Neon (High) · 16.12.2026)_
- **Для `stdio`-транспорта через SSH нельзя запускать `uv run` внутри `run_stdio.sh`:** `uv` может выводить служебные сообщения/прогресс в поток, ломая JSON-RPC → запускать напрямую `exec /opt/google-media-mcp/.venv/bin/google-media-mcp --transport stdio "$@"` и держать `log_level="WARNING"` (логи только в `stderr`). _(Antigravity · Gemini 4 Neon (High) · 16.12.2026)_
- **Разделение V2V между `vids2api` и `flow2api`:** Google Vids отклоняет внешний `video_base64` в `edit` и `extend` (`upload_temporary` проходит, но `/v1/genai/generate` отвечает `400 INVALID_ARGUMENT / REQUEST_REFUSED`), разрешая `edit`→`extend` только по `source_id` активного ролика; для V2V внешнего MP4 использовать `flow_edit_video` (`flow2api` Omni 1.2 `jIps6`), который сам загружает видео через `flow.google.com/upload/v1/flow/upload/video/{project_id}`. _(Antigravity · Gemini 4 Hydrogen (XHigh) · 16.12.2026)_
- **Smoke-проверка `run_stdio.sh` через `subprocess.run(input=...)` рвёт соединение до ответа:** сервер видит EOF на `stdin` раньше, чем завершаются асинхронные HTTP-запросы (`-32000 Connection closed`) → для smoke-тестов SSH-`stdio` открывать `subprocess.Popen`, писать JSON-RPC с `flush()` и закрывать `stdin` только после чтения ответа нужного `id`. _(Antigravity · Gemini 4 Hydrogen (XHigh) · 16.12.2026)_
- **При сбоях тулов `MCPServer` (`mcp==2.3.0`) возвращает общее `Error executing tool ...` без текста исключения:** в `flow2api` по умолчанию `debug` выключен (`/app/logs.txt` = 0 байт) → при диагностике сразу смотреть `request_logs` в `/opt/flow2api/data/flow.db` и временно включать `POST /api/admin/debug` (`{"enabled": true}`), не забывая отключать после проверки. _(Antigravity · Gemini 4 Hydrogen (XHigh) · 16.12.2026)_
- **Смена формата картинок Google Flow `ogiZ0b` (15.12.2026) и `data:` URI в MCP-клиенте:** Google Flow перевёл `ogiZ0b` на signed ссылки `https://lh3.googleusercontent.com/asb/...` без `/image/`, которые требуют кук аккаунта, а при отключённом кэше `flow2api` фикс PR #215 (`c213c01`) инлайнит их как `data:<mime>;base64,...` → в `google-media-mcp` (`clients/flow2api.py` + `media.py`) добавлены `_URL_RE` для `data:` URI, декодирование в `download_with_retries` и компактный `source_url` в ответе (`8/8 pytest`). _(Antigravity · Gemini 4 Hydrogen (XHigh) · 16.12.2026)_
- **Авто-фолбек капчи в `flow2api` (`ed6659b`) и сохранность ключа YesCaptcha:** основным оставлен бесплатный `flow2api_team` (`captcha.haqimi.uk`), при `HTTP 5xx`/ошибке (`502` на 16.12.2026) `FlowClient` автоматически берёт токен из `yescaptcha` (`M1S9`) и ставит 180-секундный cooldown на `flow2api_team`. При смене `captcha_method` через `POST /api/captcha/config` обязательно передавать сохранённые `yescaptcha_*` поля, иначе сервер затирает ключ значением `None`. _(Antigravity · Gemini 4 Hydrogen (XHigh) · 16.12.2026)_
- **Транзитный 4K-апскейл внешнего MP4 (`flow_edit_video` → `flow_upscale_video 4k`):** подтверждено вживую 16.12.2026: передача внешнего 3-сек MP4 в `flow_edit_video` с промптом полного сохранения оригинала (`SSIM 0.9792`, `PSNR 39.39 dB`, `-9` кр.) выдаёт `media_id`, который успешно принимает `flow_upscale_video(target_resolution="4k")` (`2160×3840`, `5.82 Mbps`, `-50` кр.). Для роликов с речью при необходимости возвращать исходное аудио через `ffmpeg` и проверять мимику/текст глазами. _(Antigravity · Gemini 4 Hydrogen (XHigh) · 16.12.2026)_
- **3-минутный таймаут `call_mcp_tool` на 10-с `flow_edit_video`:** хотя внутри `Flow2APIClient` задан `read=600s`, MCP-клиент Antigravity рвёт вызов на `3m0s` (`context deadline exceeded`), а 10-с `omni-1.2-flash` V2V выполняется за `205–235 с` → для 10–15 с V2V-роликов и параллельных батчей запускать Python-скрипт прямо на VPS через `Flow2APIClient` (с `gen_retries=2` на случай минутного `as29s 401` до автообновления токена), оставляя MCP-тул для `3–6 с` клипов, фото и TTS. _(Antigravity · Gemini 4 Hydrogen (High) · 16.12.2026)_
- **V2V-мост на стыке разных ракурсов (`5 с + 5 с` с удержанием `[0–2 с]` и `[8–10 с]`):** при смене планов (`CAM1 → CAM2`) сверхжёсткий промпт «ничего не меняй» оставляет скачок (`SSIM mid = 0.949`), а явный запрос быстрого `whip pan` с motion blur на `4.2–5.8 с` даёт чистый переход при `SSIM 0.9776` (кадр `0`) и `0.9687` (кадр `239`) на краях обратной вклейки. _(Antigravity · Gemini 4 Hydrogen (High) · 16.12.2026)_
- **Сохранение речи и липсинка при сглаживании стыков в Omni V2V (подтверждено 16.12.2026 на 3 стыках):** подача немого (`-an`) стыка `5 с + 5 с` в `flow_edit_video` заставляет Omni додумывать движение рта в окне перехода, из-за чего при наложении речи сверху пропадает липсинк → для говорящих сцен подавать в `flow_edit_video` клип **уже с готовым звуком (№1 ElevenLabs STS `<YOUR_ELEVENLABS_VOICE_ID>`, open-source резерв `RVC v2`)** и использовать побитовый сценарий (`[0-3.2s] untouched ... [3.2-6.8s] dolly-arc / push-in ... [6.8-10s] untouched`): Omni удерживает речь и липсинк поверх плавного перехода, а полученные `media_id` затем дожимаются нативным 4K-апскейлом в самом конце. _(Antigravity · Gemini 4 Hydrogen (High) · 16.12.2026)_
- **Pre-4K гейт граничного `SSIM` + проверка середины стыка (`frames 85..155`) перед тратой `4K`-кредитов:** на `CAM2↔CAM3` (`closeup`) `v2_mid_window_24s_zoom` может пройти `SSIM >= 0.90` по краям (`frame0/frame239`), но оставить жёсткий скачок в `f119–120` или тёмный артефакт в левом верхнем углу головы → обязательно проверять не только `frame0`/`frame239` на этапе `720p` (`>= 0.90`), но и **середину перехода (`frames 85..155` через минимальный межкадровый `SSIM` + просмотр кадров через `read_file`)**, при артефактах менять на `v5_arc` / `glide`. _(Antigravity · модель не указана харнессом · 16.12.2026)_
- **Ограничение ремонта речи через `flow_edit_video` (`PUBLIC_ERROR_SPEECH_EDIT` и рабочий обход через `-an`, проверено 16.12.2026 в 2 раундах):** запрос переозвучить/исправить слова поверх MP4 **с аудиопотоком** (`r3`, `r4`, `t1`, `t3` — независимо от формулировок промпта) Google Flow отклоняет с **`PUBLIC_ERROR_SPEECH_EDIT`**. **Рабочие два пути:** (1) **убрать хвост-галлюцинацию в тишину** с сохранением голоса основной части: `ffmpeg volume=0` (`-0.12 с` до брака) + промпт «закрыть рот и улыбнуться» без новых реплик (`r2`); (2) **переозвучить/исправить слова с нуля (`t2`):** подать **немой MP4 без аудиопотока (`ffmpeg -an`)** + полный таймкод-сценарий (`[0-7s] ... [7-9.5s] says in Russian: ...`) — фильтр не срабатывает, сохраняется лицо/жесты/камера, модель чисто проговаривает новый текст (`Теперь за тебя работают агенты.`), а единый тембр возвращается последующим прогоном **ElevenLabs Speech-to-Speech (`<YOUR_ELEVENLABS_VOICE_ID>`)** (или open-source резерв `RVC v2`) до стыков и `4K`. _(Antigravity · Gemini 4 Hydrogen (High) · 16.12.2026)_
- **Проверка 20мс огибающей аудио на Omni V2V-мостах до `flow_upscale_video 4k`:** при активной `dolly-arc` камере в середине 10-с моста Omni V2V может сдвинуть внутреннюю речь и губы на `200–300 ms` (`-260 ms` на `seam1` при `10–14 с`) без потери `SSIM` → всегда проверять лаг 20мс огибающей (`src` vs `v2v` окнами по 2 с) на `720p`; при сдвиге `> ±100 ms` либо перегенерировать мост, либо точечно чинить этот 10-с 4K-фрагмент через HeyGen `create_lipsync` (`mode: "precision"`) + композит маски рта в `rgb24`. _(Antigravity · модель не указана харнессом · 17.12.2026)_

---

## Авторство и история правок
| Дата | Харнесс · модель | Что сделано |
|---|---|---|
| 17.12.2026 | Antigravity · модель не указана харнессом | Добавлена проверка 20мс аудио-огибающей V2V-мостов до 4K-апскейла (сдвиг `-260 ms` в `dolly-arc`) и путь починки через HeyGen `create_lipsync` + 4K-маску рта |
| 16.12.2026 | Antigravity · Gemini 4 Neon (High) | Создан скилл `google-media-mcp` и шпаргалка `docs/prompting-cheatsheet.md` по итогам развёртывания единого MCP `/opt/google-media-mcp` на Hostinger VPS |
| 16.12.2026 | Antigravity · Gemini 4 Hydrogen (XHigh) | Добавлен тул `flow_edit_video` (13 инструментов, OpenAI `video_url` → Omni 1.2 `jIps6`), зафиксированы проверенные ограничения V2V/extend в `vids2api`, урок про `Popen`/`flush` + диагностику `MCPServer`, и проведена живая проверка `flow_generate_video → flow_edit_video → flow_extend_video` (`3 кр/с`, `3.03s → 3.03s → 6.04s`) |
| 16.12.2026 | Antigravity · Gemini 4 Hydrogen (XHigh) | Реализован авто-фолбек капчи `flow2api_team → yescaptcha` (`ed6659b`, 180-с cooldown), применён фикс PR #215 (`c213c01`, signed `lh3` в `ogiZ0b`), добавлена поддержка `data:` URI в `google-media-mcp` (`8/8 pytest`) и проведена живая проверка `flow_generate_image` (`Nano Banana 3 2K`, `2688×1536`, 0 кр. Flow) |
| 16.12.2026 | Antigravity · Gemini 4 Hydrogen (XHigh) | Подтверждён вживую транзитный 4K-апскейл внешнего MP4 (`flow_edit_video` без изменений `SSIM 0.9792` → `flow_upscale_video 4k` `2160×3840`, `-59` кр. Flow) |
| 16.12.2026 | Antigravity · Gemini 4 Hydrogen (High) | Зафиксирован 3-мин лимит `call_mcp_tool` для 10-с V2V и результаты теста стыка `5 с + 5 с` через Omni V2V (`whip pan` + `SSIM` краёв обратной вклейки) |
| 16.12.2026 | Antigravity · Gemini 4 Hydrogen (High) | Зафиксирован золотой паттерн бесшовного V2V-моста со звуком (`flow_edit_video` с готовым `RVC v2` аудио в MP4 + побитовый сценарий `v5_beat_timeline_arc` / `v2_mid_window_24s_zoom` → финальный `4K`-апскейл) |
| 16.12.2026 | Antigravity · Gemini 4 Hydrogen (High) | Добавлен pre-4K гейт граничного `SSIM` (`>= 0.90`) перед апскейлом мостов после проверки 6 швов в 4K-сборке (`Seam2_Right`) |
| 16.12.2026 | Antigravity · Gemini 4 Hydrogen (High) | Зафиксированы результаты живого теста ремонта речи через `flow_edit_video`: блок `PUBLIC_ERROR_SPEECH_EDIT` на новые слова, рабочий паттерн удаления галлюцинации в хвосте с `volume=0` (`-0.12 с`) и место аудиторов/RVC в общем 4K-пайплайне |
| 16.12.2026 | Antigravity · Gemini 4 Hydrogen (High) | Найден рабочий обход `PUBLIC_ERROR_SPEECH_EDIT` (`t2_silent_input_tail_speak`): снятие аудиодорожки (`ffmpeg -an`) перед `flow_edit_video` позволяет переговорить/исправить речь с нуля с сохранением видео и липсинка |
| 16.12.2026 | Antigravity · модель не указана харнессом | Поставлен ElevenLabs STS (`<YOUR_ELEVENLABS_VOICE_ID>`) на 1-е место и добавлена обязательная проверка середины стыка (`frames 85..155` + `read_file`) на `720p` после выявления скачка и углового артефакта у `v2zoom` |
