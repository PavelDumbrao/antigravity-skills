# flow2api — референс

## Деплой Павла
- **VPS:** `ssh hostinger` (Франция — Flow оттуда доступен; из РФ Flow geo-restricted).
- **Путь:** `/opt/flow2api`, Docker `docker-compose.headed.yml` + `docker-compose.override.yml` (mem_limit 4g).
- **Порт:** только `127.0.0.1:8030` (наружу закрыт). С мака — SSH-туннель (`f2a.sh tunnel`).
- **Секреты:** `/opt/flow2api/.secrets.env` (chmod 600): `FLOW2API_API_KEY`, `FLOW2API_ADMIN_PASSWORD`, `FLOW2API_PLUGIN_TOKEN`. Не печатать. `f2a.sh env` тянет их в локальный `f2a.env`.
- **Обновление / ветка на VPS (16.12.2026):** `custom/pr203-pr204` (`c213c01`, поверх `main` `43faf71` + PR #203 Nano Banana 3 + PR #204 Omni extend + `p0UkFb` 1080p/4K upsample + PR #214 Omni V2V edit `jIps6` + авто-фолбек капчи `flow2api_team → yescaptcha` `ed6659b` + PR #215 signed `lh3` `ogiZ0b` `c213c01`). Сборка: `cd /opt/flow2api && docker compose -f docker-compose.headed.yml -f docker-compose.override.yml up -d --build`. Быстрый откат на чистый `main`: `git checkout main && docker compose -f docker-compose.headed.yml -f docker-compose.override.yml up -d --build`.

## Эндпоинты
- OpenAI-совместимый: `POST /v1/chat/completions` (всегда `stream:true`). Авторизация `Authorization: Bearer <API_KEY>`.
- Gemini-формат: `POST /models/{model}:generateContent` (и `:streamGenerateContent?alt=sse`), авторизация `x-goog-api-key` или `?key=`.
- `GET /v1/models` — список моделей. `GET /health` — статус + счётчики токенов. `GET /api/tokens` (admin) — email, credits, at_expired, ban_reason.
- Админка: `POST /api/admin/login` {username,password} → `{token}`; `POST /api/captcha/config` {captcha_method}; `POST /api/tokens/import`; `POST /api/tokens/{id}/refresh-credits`.

## Модели (на 2026-12-10: +Nano Banana 3 и Omni native extend)
### Фото (Nano Banana)
- `gemini-nano-banana-3-{landscape,portrait,square,four-three,three-four}[-2k|-4k]` + алиас `gemini-nano-banana-3` (**Nano Banana 3**, `BELUGA_THINKING_MED`, PR #203). Проверено 10.12.2026 (`-landscape-2k`): реальный вывод `2688×1536` JPEG, расход `0` кредитов.
- `gemini-3.1-flash-image-{landscape,portrait,square,four-three,three-four}[-2k|-4k]` — Nano Banana 2.1.
- `gemini-3.1-flash-lite-image-*` — Nano Banana 2 Lite. Также `gemini-3.1-flash-image` + `aspectRatio`/`imageSize`.
- Поддержка image-to-image (передать `image_url`).
### Видео
- **`omni-1.2-flash-{3..15}s-{landscape,portrait}`** — основная, текст→видео и реф-картинка→видео (1–3 картинки), **нативный звук**. Free: 3–10с; 11–15с нужна подписка Google AI Plus/Pro/Ultra.
- **`omni-1.2-flash-extend-{3..10}s-{landscape,portrait}`** — нативное продление (PR #204, `fZytfe`, привязка `video_media_id → (token_id, project_id)` от `code=[5] NOT_FOUND`). Передавать `extend://<MEDIA_ID>` (`--extend <MEDIA_ID>` в `generate.py`). Проверено 10.12.2026: `4s` (`4.03с`, `12` кр.) + `extend-4s` → цельный `8.04с` MP4 `1280×720` AAC 48 kHz (`+12` кр.).
- **`omni-1.2-flash-{3..15}s-{landscape,portrait}-{1080p,4k}`** и **`omni-1.2-flash-upscale-{1080p,4k}-{landscape,portrait}`** (добавлено 11.12.2026, RPC `p0UkFb`, привязка `_VIDEO_MEDIA_ORIGINS`, авто-перебор `model_key`: `"" → veo_3_1_upsampler_* → macaron_cookie_upsampler_*`). Для отдельного апскейла передавать `upsample://<MEDIA_ID>` (`--upsample <MEDIA_ID>` или `--upscale 1080p` в `generate.py` с каскадом `Flow p0UkFb → FlashVSR ZeroGPU → ffmpeg lanczos`). Юнит-тесты `27/27 OK`, ждёт живой проверки на свежей сессии Flow.
- `veo-3.1-{lite,fast,quality}-{4,6,8}s-{landscape,portrait}` — текст→видео.
- `veo-3.1-{lite,fast,quality}-i2v-{4,6}s-*` — первый/первый+последний кадр.
- `veo-3.1-{lite,fast}-r2v-8s-*` — до 3 реф-картинок.
- `veo-3.1-{lite,fast,quality}-extend-8s-*` — продолжение видео.

## Как устроено подключение аккаунта
- Flow принимает **браузерную сессию**: нужны `OSID`/`__Secure-OSID` на host `flow.google.com` + мастер-куки `.google.com` (SID/HSID/SSID/APISID/SAPISID/__Secure-1PSID/__Secure-3PSID). `OSID` появляется только после реального открытия `flow.google.com/projects` в браузере.
- `extract_cookies.py` / `extract_all.py` сканируют Chromium-браузеры (Chrome/Comet/Brave/Edge/Arc/Chromium/Vivaldi), находят профиль с живой сессией Flow, расшифровывают cookie (ключ `<Browser> Safe Storage` из Keychain → пользователь жмёт Allow) в формат extension-payload, грузят в `/api/tokens/import` (email определяется автоматически).

## Капча
- **`flow2api_team` + авто-фолбек на `yescaptcha` (боевая конфигурация с 16.12.2026, `ed6659b`):** основным включён бесплатный `flow2api_team` (`https://captcha.haqimi.uk`), а при ошибке / `HTTP >= 500` (на 16.12.2026 `haqimi.uk` отдаёт `HTTP 502`) `FlowClient` автоматически переходит на настроенный платный канал (`yescaptcha`, `RecaptchaV3TaskProxylessM1S9`, `35` pts/токен, ключ хранится в `flow.db`) и переводит `flow2api_team` на 180-секундный cooldown (повторные запросы в окне 180 с идут сразу в `yescaptcha`, затем `flow2api_team` проверяется снова). ⚠️ При обновлении `POST /api/captcha/config` админка затирает непереданные поля `None`, поэтому вместе с `captcha_method` передавать сохранённые `yescaptcha_*` поля. И всё же `flow2api_team` шлёт cookie активного аккаунта на `captcha.haqimi.uk`, если она доступна — для сторонних/чужих пулов предлагать `personal`.
- `personal` / `browser` — встроенный Chromium в контейнере (бесплатно, cookie не уходят наружу), но на Hostinger VPS (16.12.2026) `personal` (`nodriver`) блокируется новым CSP Flow `require-trusted-types-for 'script'`, а `browser` падает с `total execute timeout` с датацентрового IP.
- Сторонние платные: `yescaptcha` (подключён и проверен с `RecaptchaV3TaskProxylessM1S9`), `capsolver` / `captcharun` / `twocaptcha` / `capmonster` / `ezcaptcha`. Авто-фолбек работает для любого основного режима (`flow2api_team`/`personal`/`browser`), если в БД задан ключ стороннего солвера.

## Кредиты (бонусы Flow)
- Поле `credits` в `/api/tokens` = бонусы Google Flow аккаунта. Видны и в UI Flow («N бонусов Google Flow»).
- Сбрасываются периодически (месячный цикл), **у каждого аккаунта своя дата**, видна в Flow («Лимит сбросится …»). Пример: <your-google-account> → 2 дек 12:35.
- **Стоимость (чистый замер 2026-11-19 на free-аккаунте):** 6-сек видео Omni 1.2 Flash 720p = **18 кредитов** (936→918) ≈ **3 кредита/сек**. **Фото (Nano Banana 2.1 / Nano Banana 3 2K) = 0 кредитов** (подтверждено 10.12.2026: `25050→25050`). **Omni native extend 4s 720p** (10.12.2026): **12 кредитов** (`25038→25026`, ровно `3 кр./добавленную сек`). Счётчик может лагать — мерить до/после одной генерации с `refresh-credits`.
- **Официальные тарифы и прайсы Flow (`support.google.com/flow/answer/16526234`, сверено 10.12.2026):**
  - Тарифы: Free 50/день; Plus +200/мес; Pro +1 000/мес; Ultra $100 +10 000/мес; **Ultra 20x $200 +25 000/мес** (+50/день, не переносятся).
  - Omni 1.2 Flash: 360p/720p (1–10с) = 1 / 3 кр/с; (11–15с сверх 10с) = 2 / 6 кр/с; extend = 1 / 3 кр/с.
  - Upscale: 720p/1080p = 0 кр (1–10с) / +1 кр/с свыше 10с; 4K (только Ultra) = 50 кр (1–10с) + 5 кр/с свыше 10с.
  - Veo 3.1 Lite (4/6/8с, 720p) = 5 кр (Ultra) / 10 кр (остальным), **Lower Priority (Ultra 20x) = 0 кр**. Veo 3.1 Fast и Quality выведены из официального Flow в декабре 2026.

## 1080p / 4K видео
- flow2api это **умеет** через upsample-модели (legacy-имена, не в `/v1/models`): `veo_3_1_t2v_landscape_1080p`, `veo_3_1_t2v_{4,6,8}s_1080p` (+ `_portrait_`), `veo_3_1_t2v_landscape_4k`, i2v-варианты `veo_3_1_i2v_s_*_1080p`. Механика: сначала генерит обычным Veo 3.1, потом шлёт upstream-запрос апскейла до 1080P/4K. **Omni даёт только 720p — 1080p только через Veo.**
- ⚠️ **Апскейл до 720p/1080p в Flow доступен ТОЛЬКО подписчикам Google AI Plus/Pro/Ultra (4K — только Ultra).** На бесплатном аккаунте upstream-апскейл отклоняется.
- **Ограничение входа для апскейла (и обход через транзитный V2V):** напрямую `upsample_video` (`p0UkFb`) принимает `video_media_id` ролика внутри Flow (`<=15s`, без 20–30с `extend`-цепочек). Чтобы апскейлить **произвольный внешний MP4 с диска** (`3–10 с`), прогони его через `flow_edit_video` (`jIps6`) с промптом сохранения оригинала без изменений (`SSIM 0.9792`, `3 кр./с`) и передай возвращённый `media_id` в `flow_upscale_video` (`4K` или `1080p`). Тариф Ultra: 1080p = `0` кр. (1–10 с) и `+1` кр./с свыше 10 с; 4K = `50` кр. (1–10 с) и `+5` кр./с свыше 10 с. Для говорящих голов/текста проверяй мимику глазами и при необходимости возвращай оригинальное аудио через `ffmpeg`.
- Итог для 1080p: нужна подписка Google AI (минимум Plus) на аккаунте Flow. Источник: support.google.com/flow/answer/16526234.
- **Примечание к тесту от 2026-11-19:** отказ `veo_3_1_t2v_landscape_4s_1080p` (`PUBLIC_ERROR_MODEL_ACCESS_DENIED`) относился к периоду free-аккаунта `<your-google-account>`; с декабря 2026 аккаунт на **Ultra 20x**, поэтому 1080p/4K и 11–15с открыты.

## Гейты и грабли
1. **Геоблок Flow** — сервис должен быть там, где Flow доступен (VPS во Франции). Из РФ напрямую — через VPN.
2. **Подписанные CDN-ссылки короткоживущие** — в ответе markdown `![](URL)` (фото) или `<video src='URL'>` (видео); URL **без расширения** и с query-подписью. Качать сразу. Обрезать кавычки/`<>` (иначе 403). `generate.py` это уже делает.
3. **env для python** — экспортировать (`set -a; . f2a.env; set +a`), иначе `os.environ[...]` падает.
4. **Мультилогин не поддерживается** — flow2api ходит на flow.google.com без `/u/N`, видит только аккаунт по умолчанию. Для пула — по отдельному профилю браузера на аккаунт.
5. **Авто-режим Claude блокирует чтение cookie-базы браузера** («Unauthorized Access»). Скрипты `extract_*`/`connect_account.sh` запускает сам пользователь; обходить защиту другим инструментом нельзя.
6. Видео генерится ~40–60с, таймаут до 1500с. `health.tokens_expiring_within_1h` — AT истекает, обновляется автоматически при запросах.

## v2v (video-to-video)
- **Поддерживается в обоих сервисах с разделением по входу (проверено вживую 16.12.2026):**
  - **`flow2api` (внешний MP4 + реф-фото, PR #214 `62cac09`):** `Omni 1.2 Flash` V2V edit (`jIps6` / `macaron_cookie_edit`) + загрузка через `flow.google.com/upload/v1/flow/upload/video/{project_id}` (`as29s`) + OpenAI `video_url` / `data:video/` и MCP-тул `flow_edit_video`. Проверено вживую `3s → edit 3s → extend 3s` (`3 кр./с`, `3.03s → 3.03s → 6.04s` `720×1280`), а также связка **внешний MP4 → `flow_edit_video` (промпт без изменений, `SSIM 0.9792`, `-9` кр.) → `flow_upscale_video 4k` (`2160×3840`, `5.82 Mbps`, `-50` кр.)** для нативного 4K-апскейла коротких клипов (`<=10-15 с`).
  - **`vids2api` (только внутри активного Vids-документа):** `mode: "edit"` по `source_id` свежего ролика Vids (проверено вживую `3s → edit 3s → extend 3s` 1080p/720p); внешний `video_base64` Google Vids отклоняет с `HTTP 400 INVALID_ARGUMENT / REQUEST_REFUSED`.

## Протухшая сессия / «нет доступного токена»
- Симптом: генерация даёт `没有可用的Token…` (503), токен `is_active:false`, `refresh-at` → `Flow 页面未返回已登录账号，请重新同步 Google Cookies`.
- Причина: cookie-сессия Flow устарела/сбилась (Google ротирует `__Secure-1PSIDTS/3PSIDTS` каждые несколько минут; мультилогин в том же профиле ускоряет). Банальный `refresh-at` не спасает — нужны свежие cookie. Ручной снимок живёт недолго (минуты-часы), после чего ВСЕ генерации (включая 720p) падают с `没有可用的Token…` и 0 кредитов (проверено 2026-11-19: подряд 720p и 1080p на одном токене — обе упали одинаково, значит затык в сессии, НЕ в разрешении/подписке).
- Быстрый фикс (на один сеанс): в браузере под нужным аккаунтом (default/u0) перезагрузить `flow.google.com/projects`, затем `connect_account.sh one` + при надобности `/api/tokens/{id}/enable`. Держится недолго.
- **Устойчивый фикс (для долгой работы):** официальное расширение **Flow2API-Token-Updater** (`~/Applications/flow2api-token-updater`, github TheSmallHanCat/Flow2API-Token-Updater) — авто-ресинк свежих cookie каждые 60 мин из живого браузера на эндпоинт `/api/plugin/update-token` (plugin-токен в `.secrets.env`). Либо капча-режим `personal`/`browser` (flow2api держит свой managed-браузер). Без одного из этих — аккаунт будет периодически отваливаться.

## Смежные проекты (изучено 2026-11-19)
Линейка реверс-пулов автора TheSmallHanCat + сторонние — закрывают пробелы Flow (v2v, 1080p, стабильность):
- **vids2api** (★25, github TheSmallHanCat/vids2api) — реверс Google Vids (ТОТ ЖЕ тип Google-аккаунта), OpenAI-стиль, **без капчи**. `vids-video` режимы: text/animate(i2v)/ingredients/**edit(v2v)**/**extend**/**upscale→1080p**; 720p/1080p; `vids-speech` TTS 30 голосов; говорящий аватар из фото ~30с. Квота Vids отдельная от Flow. → закрывает v2v и 1080p без подписки Google (проверить лимиты аккаунта).
- **muyouzhi6/flow2api-host-agent** (★55) — companion для flow2api на Linux-VPS: свой non-root Chromium, авто-логин (noVNC), авто-рефреш токенов, systemd, Web UI, write-after-verify (читает БД flow2api), ежедневный self-restart. Заменяет связку «расширение+туннель» на самоподдерживающийся сервис. `flow2api_url`+`connection_token` в agent.toml.
- **sora2api** (★1230, активный) — реверс Sora: t2v/i2v/**Remix(v2v)**/cameo-персонажи/раскадровки. Нужны аккаунты Sora. Топ по качеству и настоящему v2v.
- **grok2api** (★33 TheSmallHanCat / активный upstream chenyme/grok2api) — Grok: чат, картинки, видео+суперразрешение. **suno2api** — музыка Suno. **new-api** — агрегатор LLM.

## vids2api: подключение аккаунта (статус 2026-11-19, УСТАРЕЛО — см. «РЕШЕНО» ниже)
Развёрнут на VPS /opt/vids2api, Docker, порт 127.0.0.1:8031 (API) + 127.0.0.1:8690 (noVNC-логин). Секьюрный конфиг (случайные api_key/admin). Код чистый. Модели: vids-image, vids-video (режимы text/animate/ingredients/edit(v2v)/extend/upscale→1080p), vids-speech (TTS, аватары). Доступ к Google Vids у <your-google-account> подтверждён (редактор, Аватар, v2v, 1080p).
**Подключение аккаунта НЕ завершено.** Причина: vids2api жёстко ходит как authuser=0, а профили Comet Павла в мультилогине — <your-google-account> не первый аккаунт → document_required (авто-поиск по home /videos/?authuser=0) или invalid_editor_url / "Unexpected Vids document initialization" (прямой editor_url, VidsClient переписывает на authuser=0). Та же беда мультилогина, что у flow2api, но строже.
Способы, что НЕ сработали: расширение Vids2API Pool Pusher в Comet (не читает httpOnly SID/HSID через chrome.cookies API + баг permissions.request из service worker — баг починен в ~/Applications/vids2api-pool-pusher); прямой импорт кук через /api/extension/push (прошёл auth, упёрся в authuser=0).
**Что нужно:** сессия с ЕДИНСТВЕННЫМ аккаунтом <your-google-account> (тогда он authuser=0) → noVNC-вход в контейнере (POST /api/accounts/server-login, noVNC 8690, браузер логинится нативно). Блокер: Павел забыл пароль Google. После восстановления — один чистый noVNC-вход подключит.
Скрипты на будущее: extract_google_cookies.py (читает docs.google.com куки из базы браузера напрямую, обходит ограничение chrome.cookies API), connect_vids.sh (перебор профилей + push), push-токен в vids env-файле.

## vids2api: ИТОГ 2026-11-19 — парсер несовместим с текущим Google Vids
Доказано: чистый одно-аккаунтный вход через noVNC-браузер контейнера (свежий браузер = authuser=0, <your-google-account> единственный) → всё равно `导入失败: Unexpected Vids document initialization` (ошибка разбора страницы Vids в VidsClient, НЕ ошибка авторизации). Значит дело не в authuser/мультилогине, а в том, что reverse-парсер vids2api (проект от 2026-11-08, один коммит) несовместим с актуальной вёрсткой Google Vids. Чинить = переписывать реверс-движок под движущуюся цель. ВЫВОД: vids2api как прослойку не использовать. Google Vids (аватары, 1080p, v2v-edit, TTS) у <your-google-account> работает — использовать напрямую в браузере; API-генерация фото/видео — через рабочий flow2api; v2v → infinitetalk-v2v-modal/video-outfit-swap/omni-video-edit; 1080p видео → FlashVSR поверх 720p.

## vids2api: РЕШЕНО 2026-11-19 — работает! (патч parts→chunk)
Предыдущий «итог» про несовместимость УСТАРЕЛ. Корневая причина была найдена дампом: Google Vids сменил формат bootstrap-модели документа.
- Старый формат (ждёт vids2api): `{"chunk":[команды],"revision":N}`.
- **Новый формат Google:** `{"parts":[{"commands":[команды]}],"revision":N}` — команды те же (начинаются с int), но завёрнуты в `parts[].commands`, ключа `chunk` нет.
**Фикс:** в `src/services/vids/client.py` → `parse_model_chunk`, перед валидацией `if (...)`: если у model нет `chunk`, но есть `parts` — расплющить `parts[].commands` в `model["chunk"]`. Скрипт патча: `scripts/vids2api_patch_parts_to_chunk.py` (идемпотентный). Применяется на VPS: `python3 patch.py && docker compose restart`. Код правится через mount `./src:/app/src` в docker-compose.yml (persist на хосте; при свежем git-clone повторно применить патч).
**Подключение аккаунта (рабочее):** `connect_vids.sh "<editor_url ПРОСТОГО/пустого Vids-документа>"`. Берётся профиль-владелец документа (у Павла Comet/Default = <your-google-account>, authuser=0). ⚠️ Контент-документ (с видео/сценами) даёт «Multiple Vids document chunks are not supported» — нужен ПРОСТОЙ одно-чанковый документ (свежесозданный/пустой). Профиль не-владельца → `bootstrap_failed`.
**Проверено 2026-11-19:** аккаунт импортирован (account_id 1), квоты Vids: image 30, **video 500 (465 осталось)**, speech ~999999. Текст→картинка (`POST /v1/images/generations`, model `vids-image`, нужен заголовок `Idempotency-Key`) вернула JPEG 1376×768. Видео-квота Vids больше бонусов Flow и отдельная от них.

## vids2api: ВТОРОЙ фикс 2026-11-19 — media host + полная схема API (видео РАБОТАЕТ end-to-end)
После parts→chunk видео генерилось у Google, но не скачивалось: `download_failed: Unexpected Vids media URL`. Google сменил host CDN готового MP4.
- `video_results()` в client.py тащит ссылку из `node[25][2]` → `clip[4]` (https) — ссылка валидная, но её **host не в белом списке** `download_video()` (client.py ~1534): раньше пускал только `contribution-rt.usercontent.google.com` и `*.googleusercontent.com`. Новый host — `*.usercontent.google.com` (как contribution-rt / work.fife, но другой поддомен).
- **Фикс:** добавить `or host.endswith(".usercontent.google.com")` в ОБА белых списка — `download_video()` (~1534) и `_download_media()` (~1479). Скрипт: `scripts/vids2api_patch_media_host.py` (идемпотентный; плюс дамп реального url в `/tmp/vids_url_debug.txt` на случай промаха). Применять: `python3 patch.py && docker restart vids2api`.
- Оба патча живут в mounted `./src:/app/src`, переживают рестарт контейнера, но НЕ переживают git-clone/pull — применять ОБА заново (parts→chunk + media host), иначе видео не скачивается.

### Полная схема POST /v1/videos (JSON) — выверено по routes.py
Обязателен заголовок `Idempotency-Key: <1..200 символов>` на ВСЕХ генерациях (иначе 400 `idempotency_required`). Тело JSON:
- `prompt` (str, ОБЯЗАТЕЛЕН всегда, даже для upscale)
- `model`: `"vids-video"`
- `mode`: `text | animate | ingredients | edit | extend | upscale`
- `seconds` (int 3..15), `size` (`1280x720|720x1280|1920x1080|1080x1920`), `shot_mode` (`auto|long_take|montage`)
- `source_id`: id прошлой генерации (edit/extend берут из него исходное видео)
- `image_base64` (1 фото → animate), `images_base64` (список → ingredients/edit), `video_base64` (MP4 ≤50 МБ)
- **КРИТИЧНО: base64 БЕЗ префикса `data:image/...;base64,`** — сервер делает `b64decode(validate=True)`; префикс → 400 `invalid_image`. Входные фото: PNG/JPEG/WebP ≤10 МБ.
- Ответ: 200 (часто сразу `completed`) или 202 → poll `GET /v1/videos/{id}` до `status=completed` → скачать `GET {content_url}`.
- Речь: `POST /v1/audio/speech` `{model:"vids-speech", input, voice:"Puck"}` + Idempotency-Key → если не готово, 202 с `vids_receipt` → poll `GET /v1/vids/generations/{id}` → `GET /v1/vids/generations/{id}/content`. Часто отдаёт WAV сразу.
- Картинки-edit: `POST /v1/images/edits` — это **multipart** (UploadFile image + prompt), НЕ JSON (JSON даёт 422).

### ЧТО РАБОТАЕТ для <your-google-account> (проверено 2026-11-19, реальные файлы скачаны и прогнаны ffprobe)
| Режим | Статус | Детали |
|---|---|---|
| image (text→картинка) | ✅ | `/v1/images/generations`, JPEG ~1376×768 |
| video text→video 720p | ✅ | h264 1280×720, 24fps, звук AAC |
| video text→video 1080p | ✅ | h264 1920×1080, 24fps, звук AAC (5с = 5.3 МБ) |
| animate (1 фото→видео) | ✅ | `mode:animate` + `image_base64` (raw) |
| ingredients (много фото→видео) | ✅ | `mode:ingredients` + `images_base64`, до 7 фото |
| edit / v2v | ✅ | `mode:edit` + `source_id` + `prompt`; в UI Google Vids показывался «недоступным», через API РАБОТАЕТ (проверено 16.12.2026: 3s → 3s). ⚠️ Внешний `video_base64` в `edit` и `extend` загружается в `upload_temporary`, но отклоняется Google с `400 INVALID_ARGUMENT / REQUEST_REFUSED` без списания квоты — внешний MP4 вести в `flow2api` (`jIps6` / MCP `flow_edit_video`). |
| extend | ✅ | `mode:extend` + `source_id`; досняло 4с→7с (16.12.2026 также подтверждено сразу после `edit`: `source_id=edit` 3s → 6s). |
| speech (TTS) | ✅ | WAV, голос Puck, квота ~∞ |
| upscale (720p→1080p) | ✅ | `mode:upscale` + `source_id` + `prompt` + `seconds`=длина источника (round) + `size:1920x1080` (или `1080x1920`). ⚠️ **Апскейлить СРАЗУ после генерации источника, ничего не генерируя между** — любая новая генерация меняет активный Vids-документ, и `source_id` больше не резолвится → «download_failed: valid MP4 required». `video_base64` для upscale даёт `acceptance_unknown` — не использовать, только `source_id` свежего ролика. Проверено: 1280×720 → 1920×1080. |

Квота Vids (читается с самого Google через `refresh_quota`, отдельная от бонусов Flow): на текущем **Ultra 20x** аккаунте составляет **10 000 сек видео/мес, 1 000 фото/мес, речь ~999 999** (на Pro/обычных аккаунтах — **500 сек видео/мес, 30 фото/мес**). **Сброс — 1-го числа, но не в полночь по Москве:** 01.12.2026 в 03:38 МСК квота ещё не обновилась, а в 21:28 МСК уже сбросилась полностью. Квота общая на весь Google-аккаунт: её тратит и Google Vids в браузере. Всего через vids2api было 74 видео-запроса (15 — 19.11, 59 — 20.11), с 21.11 ни одного, а Google к 30.11 списал 496 — значит, около 425 единиц ушли мимо сервиса. Фото сошлось один к одному: 4 запроса = 4 единицы. Остаток смотреть только свежим `refresh_quota` (`scripts/vids2api_check.sh`), не по `video_count` в БД. **Списывается по СЕКУНДАМ видео** (исправлено 20.11.2026): ролик 15 с тратит 15 секунд квоты. ⚠️ Google списывает квоту за КАЖДУЮ принятую генерацию, даже если vids2api не смог скачать результат (во время отладки с багами так ушло ~85 из 500 при всего 8 успешно скачанных — `video_count`). Длина ролика: API принимает 3–15с (upscale 3–10с); длиннее — цепочкой `extend`. Генерация синхронно-быстрая (часто `completed` прямо в ответе на POST).
Тест-харнессы на VPS: `/tmp/test_video_modes.py` (base→upscale/edit/extend), `/tmp/test_round2.py` (upscale-vb/image/animate/ingredients/speech). Копии — в `scripts/` скилла.

### Речь (vids-speech) — детально (проверено 2026-11-19)
- **Голоса (PRESET_VOICES):** Puck, Kore, Charon, Aoede, Callirrhoe, Fenrir, Leda, Orus, Zephyr и ещё ~30 Gemini-TTS. Единственный параметр — `voice` (дефолт Puck); крутилки качества нет.
- **Качество:** выход 24 кГц, 16-бит, моно, несжатый PCM WAV — это и есть максимум, что отдаёт API (выше не поднять).
- **Длина:** минутная озвучка РАБОТАЕТ — 910 символов текста → ~60 с (проверено на 6 голосах: 59–63 с). Лимит входа 4096 символов (≈3–4 минуты речи за один запрос).
- **«Безлимит» — почти, но НЕ буквально:** счётчик speech = **999999**, списывается **по 1 за генерацию** (6 генераций → 999993, speech_count 1→7). То есть ~1 млн озвучек на цикл — практически безлимит для любого реального использования, но счётчик есть и уменьшается. Для русского продакшена основной канал всё равно официальный ElevenLabs (правило Павла); Vids-TTS — бесплатный бонус-канал.
- Один аккаунт = одна генерация за раз (busy-lock), поэтому «бесконечно» ограничено пропускной способностью, а не суммой.
- Харнесс: `scripts/vids2api_generate_voices.py` (6 голосов × 1 мин, последовательно, проверка счётчика до/после).
- **Выбор Павла (2026-11-19):** для ИИ-ассистента «Вася» — голос **Fenrir** (ровный, уверенный). Память: `vasya-voice-fenrir`.

### Пул аккаунтов, проверка и второй аккаунт (проверено 2026-12-01)
- **Устройство:** `src/services/account_manager.py` (импорт, сессии, refresh-quota, repair), `load_balancer.py` (по умолчанию выбор по остатку квоты, пустой аккаунт не берётся; режим «по очереди» — `/api/config/pool`), `keepalive.py` (держит сессии), `browser_profile.py` (свой профиль браузера на аккаунт: `data/browser_profiles/<id>`). Таблица `accounts`: статус, включение по видам (`image/video/speech_enabled`), квоты, `consecutive_error_count`, бан. Сессия хранится зашифрованной (`session_enc`, ключ `data/vids2api.key` — не читать и не выводить).
- **Две авторизации:** `/v1/*` — API-ключ (`Authorization: Bearer`, `x-goog-api-key` или `?key=`); `/api/accounts/*`, `/api/config/*`, `/api/stats` — только админ-сессия: `POST /api/admin/login {username,password}` → кука `admin_session` (токен живёт в памяти и пропадает при рестарте контейнера). API-ключ на админских путях даёт 401.
- **Эндпоинты аккаунтов:** `GET /api/accounts`, `POST /api/accounts/import` (куки), `POST /api/accounts/server-login` (+ `GET` статус, `/cancel`), `/{id}/enable|disable|start|test|refresh-quota|replace-cookies`, `PUT/DELETE /api/accounts/{id}`.
- **Проверка:** `scripts/vids2api_check.sh [--speech]` — контейнер, аккаунты из БД, свежая квота с Google по каждому, по `--speech` живой тест Fenrir. 01.12.2026: аккаунт 1 `ready`, 0 ошибок подряд, видео 500/500, фото 30/30, речь полная, Fenrir → HTTP 200, WAV 24 кГц.
- **Тест речи без `Idempotency-Key` → 400** (JSON-ошибка вместо WAV): это ошибка запроса, не аккаунта.
- **Второй аккаунт:** нужен Google-аккаунт с доступом к Google Vids и его 2FA. `POST /api/accounts/server-login` под админ-сессией → в noVNC (127.0.0.1:8690, пароль VNC в `data/vnc_secret`, через SSH-туннель) Павел сам входит в Google → появится account 2 со своим профилем. Один и тот же Google-аккаунт второй раз не добавится (`identity_hash` UNIQUE). Прокси не нужен: account 1 работает с IP VPS. Под пул брать вторичный аккаунт: сессия неофициальная, есть риск бана.
- Админка и noVNC слушают только 127.0.0.1, на Traefik открыты лишь `/v1/audio/speech` и `/v1/vids/generations`. Логин и пароль админки — в `admin_config` (по схеме по умолчанию `admin/admin`; проверить и сменить через `/api/admin/change-password`, если не меняли).

## Параллельная генерация (`flow2api` + `vids2api`, проверено 10.12.2026)
- **`flow2api` (параллельно на 1 аккаунте):** в БД `video_concurrency = -1` (безлимит), `_acquire_video_launch_gate` не ставит локальную очередь — все запросы уходят параллельно в Flow.
- **`vids2api` (строго 1 за раз на 1 аккаунт):** в `gateway.py` + `load_balancer.py` на каждый аккаунт стоит `asyncio.Lock` (`account.gateway.lock.locked()`) и закреплён 1 документ Google Vids (`expected_editor_url`), а `identity_hash UNIQUE` запрещает дубликат того же аккаунта. Второй одновременный запрос получает `429 busy` (`Retry-After: 60`) без списания квоты. Для параллельной работы нескольких Vids-задач либо ставить локальную очередь, либо добавлять ещё отдельные Google-аккаунты в пул (`server-login`).
- **Живые замеры (10.12.2026):**
  - Гибрид `3 × flow2api` + `1 × vids2api` (`1920x1080`, `3s`): **`4/4 OK` за `82.6 с`** при сумме `246.6 с`.
  - Стресс-тест `flow2api` на 1 Ultra-аккаунте (`omni-1.2-flash-3s-landscape`): `5` потоков → `4/5 OK` (`101.5 с`, `3.73x`, 1 отказ `reCAPTCHA token` без 429/бана); `7` потоков → **`7/7 OK` (`96.8 с`, `4.52x`, `-63` кр.)**; `10` потоков → **`10/10 OK` (`80.5 с`, `7.58x`, `41.3–80.5 с`, `-90` кр., без 429/бана)**; `20` потоков → **`18/20 OK` (`108.1 с`, `13.83x`, `48.9–108.1 с`, `sum=1495.0 с`, `-180` кр., без 429/бана; Google сгенерировал все 20, 2 сетевых/TLS обрыва с Мака: `UNEXPECTED_EOF_WHILE_READING` и `RemoteDisconnected`)**.
  - Эмпирический тест `vids2api` (2 одновременных `POST /v1/videos` через `0.5 с` на 1 аккаунт): запрос #1 → `200 OK` (`38.94 с`, `1920×1080`, `-3` сек), запрос #2 → `HTTP 429 busy` за `0.21 с` (`Retry-After: 60`, квота не списалась, `status: ready`). Для 2+ параллельных `1080p` в Vids нужны дополнительные аккаунты в пуле и/или Vertex AI / Gemini API (`$100/мес` GDP).
