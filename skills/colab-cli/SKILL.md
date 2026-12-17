---
name: colab-cli
description: Google Colab (у Павла Pro+ / Google AI Ultra, 2512 CU) как облачный рендер и GPU-канал для агентов — официальный Colab CLI на VPS (`colab run`, `colab new/exec/ssh/upload/download/usage`), а также REST API `colaboratory.googleapis.com`, удалённый MCP-сервер Colab, открытый `colab-mcp`, Antigravity CLI внутри Colab и режим визуализации. Use when нужно отрендерить Remotion на машине Colab, прогнать GPU-задачу (FlashVSR, InfiniteTalk, LongCat, апскейл, дообучение) на T4/L4/A100/G4/H100 или TPU за юниты подписки, проверить баланс и уровень, подключить Colab к агенту (MCP, API), запустить agy в Colab, сделать дашборд и поделиться ссылкой. Триггеры: «Colab», «колаб», «Colab Pro», «Colab Pro+», «compute units», «юниты Colab», «отрендери на Colab», «colab run», «Colab CLI», «Colab MCP», «Colab API», «Antigravity в Colab», «режим визуализации Colab».
---

# Colab — рендер и GPU за юниты подписки Google

Основной канал для агента — официальный Colab CLI (`github.com/googlecolab/google-colab-cli`, Apache-2.0, Linux/macOS) на Hostinger VPS. Он поднимает машину Colab, запускает код, перекидывает файлы и гасит машину. Платим юнитами Colab (compute units, CU). Другие каналы (REST API, MCP, Antigravity в Colab, визуализация) — в `references/agent-channels.md`, коротко в таблице ниже.

## Статус аккаунта: Google AI Ultra 20x / Pro+ активен (проверено 10.12.2026)
- `colab --auth=oauth2 usage` на VPS: **баланс 2,512.45 CU**, расход 0/ч, активных машин 0 (срок жизни юнитов — 90 дней).
- MCP `colab` (`get_subscription`, `list_runtime_specs`): тир переключился на **`SUBSCRIPTION_TIER_PRO_PLUS`**; открыты **все GPU и TPU (`eligible: true`)** — **H100**, **G4 (96 ГБ Blackwell)**, **A100 (Standard + High-RAM)**, **L4**, **T4 (Standard + High-RAM)**, **TPU V6E1 / V5E1**, **CPU High-RAM**.
- **Фоновое выполнение (до 24 часов)** теперь активно (закрытие вкладки браузера не рвёт ноутбук).
- Токен на VPS и MCP в Antigravity/Claude Code уже привязаны к этому аккаунту (OAuth в режиме Testing: переавторизация раз в 7 дней).

## Что даёт платный уровень (официально, сверено 09.12.2026)
Источники: https://colab.research.google.com/notebooks/pro.ipynb, https://research.google.com/colaboratory/faq.html, https://developers.googleblog.com/colab-is-now-part-of-your-google-ai-plan, release notes 16.09.2026.
- **Быстрые GPU** при наличии мощности (у нас H100, G4, A100, L4, T4). G4 = NVIDIA RTX Pro 6000 Blackwell, 96 ГБ VRAM, примерно в 1,5 раза быстрее A100-80G по BF16 (release notes 25.03.2026).
- Порядок по силе (для выбора `--gpu`): **G4** (96 ГБ, Blackwell) > **A100** (40/80 ГБ) > **L4** (24 ГБ) > **T4** (15 ГБ). G4 — самый сильный GPU, какой вообще есть в Colab; H100 (80 ГБ, доступен на нашем Pro+/Ultra) по VRAM меньше G4 (96 ГБ), но лидер по FP8/BF16-вычислениям. Для видео-моделей (InfiniteTalk, LongCat, FlashVSR) первым брать G4, запасной A100.
- **High-RAM машины** при наличии (`--high-mem`). Мощные GPU всегда идут с high-RAM.
- **Более долгие сессии**, чем на бесплатном уровне. В целом до 12 часов, зависит от наличия и расхода. Непрерывно до 24 часов — только Pro+. Простой гасит машину раньше.
- **Фонового выполнения** (блокнот работает после закрытия вкладки) на Pro **нет**: оно у Pro+ и Google AI Ultra. Для CLI это не мешает: машина живёт, пока ядро занято работой (README CLI: «activity-based liveness»), браузер не нужен. Сколько реально живёт долгий `colab run` на Pro, **не замерено**. На нашем Pro+/Ultra (с 10.12.2026) фоновое выполнение и до 24 ч активны.
- Юниты кончились → снова правила бесплатного уровня. Пополнение — Pay As You Go (`colab pay`).
- `google.colab.ai` — бесплатные популярные LLM прямо из блокнота у платных планов.

## Каналы управления Colab — что брать
| Задача | Канал |
|---|---|
| Рендер, GPU-задача, пакетный прогон из агента | **Colab CLI на VPS** (этот файл) |
| Свой сервис или n8n поднимает и гасит машину | REST API v1beta (нужен проект GCP) |
| Агенту в чате нужен GPU и запуск кода через MCP | удалённый MCP `https://colaboratory.googleapis.com/mcp` (OAuth, проект GCP) |
| Агент строит блокнот на глазах у Павла в браузере | открытый `colab-mcp` (stdio, локально) |
| Павел сам в блокноте, нужен помощник рядом | Antigravity CLI в Terminal Colab (`agy`, предустановлен с 16.09.2026) |
| Быстро показать график или дашборд людям | режим визуализации + «Copy link to fullscreen output» |

Подробно (инструменты, scopes, авторизация, подключение к Claude Code и ZCode, ограничения): `references/agent-channels.md`. **MCP `colab` уже подключён и проверен живьём (09.12.2026, «да» Павла):** Claude Code (`~/.claude.json`, user scope) и Antigravity (`~/.gemini/config/mcp_config.json`, токен в `~/.gemini/antigravity/mcp_oauth_tokens.json`, `get_subscription` → `SUBSCRIPTION_TIER_PRO_PLUS` (перепроверено 10.12.2026), `list_runtimes` → 0), OAuth-клиент `colab-mcp-agents` в проекте `<YOUR_COLAB_GCP_PROJECT>`, ключи в `~/.config/colab-mcp/`. Режим Testing — вход раз в 7 дней. Подробно: `references/agent-channels.md`, разд. 2а.

## Сколько юнитов в подписках
| План | CU в месяц | Особенности |
|---|---|---|
| Google AI Pro | 200 | быстрые ускорители, более долгие сессии |
| Google AI Ultra | 1000 | плюс премиум-GPU (H100) и фоновое выполнение |
| Colab Pro / Pro+ | 100 / 500 (по памяти, на 09.12 не сверено) | Pro+ — фоновое выполнение и до 24 ч |
| Colab Pay As You Go | 100 за $9.99 | без подписки |

Бонус Google AI раздают только в странах платного Colab (Colab → ⚙️ Настройки → Подписка). Подписки Colab и Google AI складываются (блог Google, 16.09.2026). Юниты сгорают через 90 дней. Проверка: `colab usage`.

## Расход юнитов в час (замеры сообществ, официальной таблицы нет)
| Машина | CU/ч | Часов из 200 |
|---|---|---|
| CPU стандарт (2 ядра, 12 ГБ) | 0.08 (замер 13.11) | ~2500 |
| CPU High-RAM (8 ядер, ~51 ГБ) | ~0.14 (замер 2024) | ~1400 |
| T4 | ~1.1–1.2 | ~170 |
| L4 | ~1.5–1.7 | ~125 |
| A100 40 ГБ / 80 ГБ | ~5.3 / ~7–7.5 | ~37 / ~27 |
| G4 | ~9 | ~22 |
| H100 | 5–18 | ~11–40 (из 200) |

Текущий баланс на 10.12.2026 — 2512.45 CU (таблица выше для ориентира на 200 CU); перед тяжёлым прогоном сверять фактический расход через `colab usage` на живой машине.

## Где запускать и установка
- **Только Hostinger VPS** (правило Павла: видео и тяжёлое на маке не гоняем). Рабочая папка: `/root/work/colab-test`. С мака: `ssh hostinger`.
- Установлено: `uv tool install google-colab-cli --with keyrings.alt`. Бинарь: `/root/.local/bin/colab` (в PATH его нет). На VPS обновлено до **0.8.1** (10.12.2026; проверять через `colab usage`, флага `--version` у `colab` нет). Обновление: `uv tool upgrade google-colab-cli`.

## Вход
На VPS нет `gcloud` и системного хранилища паролей, поэтому **`--auth=oauth2`**, токен в файле `/root/.local/share/python_keyring/keyring_pass.cfg` (600, не читать и не выводить).
1. Агент открывает вкладку терминала: `ssh -t hostinger /root/.local/bin/colab --auth=oauth2 usage`.
2. Павел открывает ссылку, входит в нужный аккаунт и вставляет код. Агент пароли и коды не вводит.
3. Дальше без вмешательства: `colab --auth=oauth2 <команда>` (флаг `--auth` ставится **до** команды). Сменить аккаунт: `colab logout`.

Альтернатива — ADC: `gcloud auth application-default login --scopes=openid,https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/colaboratory`, затем `colab --auth=adc …`.

**Несколько аккаунтов** (у каждого свои CU): `scripts/colab-acct.sh <acct> <команда>`. Каждому аккаунту своя папка токена (`XDG_DATA_HOME`) и свой файл сессий (`--config`). **С двумя аккаунтами ещё не запускали.**

## Команды CLI
| Задача | Команда |
|---|---|
| Разовая задача: машина → скрипт → выключение | `colab run [--gpu H100\|G4\|A100\|L4\|T4] [--tpu V6E1\|V5E1] [--high-mem] [--keep] --timeout 0 job.py args` |
| Долгая сессия | `colab new -s NAME [--gpu …]` → `upload` / `install` / `exec --timeout 0 -f job.py` / `download` → `colab stop -s NAME` |
| Пакеты на машину | `colab install -s NAME torch transformers` (через `uv`) |
| Shell | `colab ssh -s NAME -- cmd` (нужен ssh-ключ), иначе `echo '!cmd' \| colab exec` |
| Файлы на машине | `colab ls / rm / edit -s NAME PATH` |
| Лог сессии | `colab log -s NAME -o run.ipynb` (`.md`, `.txt`, `.jsonl`) |
| Баланс, уровень, оплата | `colab usage`, `scripts/colab_tier.py`, `colab pay` |
| Что запущено | `colab sessions`, `colab status -s NAME`, `colab url -s NAME` |
| Блокнот целиком | `colab exec -s NAME -f report.ipynb` (выводы пишутся обратно в блокнот) |

Встроенная справка Google: `colab skill` (скилл `colab-operator`) и `colab help <cmd>`.

## Подвохи (проверено на практике)
- **Опечатка в `--gpu` молча превращается в A100.** Это ~5 CU/ч, юниты уходят быстро.
- **`--timeout` — лимит тишины, по умолчанию 30 с.** Для долгих задач всегда `--timeout 0`.
- **Вывод `subprocess` сам не доходит** до CLI: `Popen` и печать строк с `flush=True`. Пример: `scripts/remotion_job.py`.
- **Загрузка файла одним запросом:** 109 МБ → `400 Bad Request`. Резать по 20 МБ (`split -b 20M`) и склеивать на машине.
- **Ubuntu 24.04** (на всех образах с 16.09.2026, Python 3.13): пакеты с `t64` — `libasound2t64`, `libatk1.0-0t64`, `libatk-bridge2.0-0t64`, `libcups2t64`.
- **CPU-ядра смотреть в `cat /sys/fs/cgroup/cpu.max`, а не `nproc`:** хост TPU показывает 24 ядра, а даёт 4.
- GPU не гарантирован даже на Pro (наличие мощности): запасной канал Modal / HF / Kaggle.
- **Нет свободной G4 → `503 Service Unavailable` на `/tun/m/assign` ровно через ~3 мин 14 с** (две попытки подряд 09.12.2026 ~23:45 МСК, вечер США). Очереди нет, юниты за отказ не списываются (баланс остался 200). Делать: автоповтор раз в 5–10 мин или цепочка G4 → A100 → L4; срочно — Modal. В ту же ночь (10.12 ~00:00 МСК) A100 тоже дала `503` через ~3 мин 17 с, а CPU и L4 выдались (L4 за ~2 мин) — значит канал и аккаунт исправны, это нехватка мощных карт, а не ошибка запроса.
- Всегда `colab stop` (в скриптах `trap … EXIT`): простаивающая машина тратит юниты. `--keep` оставляет машину — гасить руками.
- `colab auth` и `colab drivemount` интерактивны, агенту их не запускать.
- REST API и удалённый MCP с токеном CLI без проекта не работают: `403 … requires a quota project`. Решение (проверено 09.12.2026): проект `<YOUR_COLAB_GCP_PROJECT>` с включённым Colab API и заголовок `X-Goog-User-Project: <YOUR_COLAB_GCP_PROJECT>` → `subscription` отдаёт `SUBSCRIPTION_TIER_PRO`, `runtimespecs` и `runtimes` читаются.
- Удалённый MCP `colab` в Antigravity отдаёт `200` на `initialize`/`tools/list`, а `401 Unauthorized` — только на `tools/call` → перед вызовом `call_mcp_tool` проверяй `~/.gemini/antigravity/mcp_oauth_tokens.json`; для входа в GUI открывай **Plugins → Installed → MCP Servers** (секция свёрнута по умолчанию) → `colab` → **Authenticate** (после браузера вставка кода и **Submit**).
- Сразу после создания проекта тот же запрос даёт `403 Caller does not have required permission to use project` → права владельца расходятся около минуты, повторить через 1–2 минуты, роли не выдавать.
- В Cloud Console клик «Enable» у API перегружает страницу: скриншот в том же `browser_batch` падает с «Frame … was removed» → после клика, который уводит на другую страницу, делать скриншот отдельным вызовом.

## Бесплатный уровень: замеры 13.11.2026 (для справки)
- Одновременно на аккаунт: 3 CPU (2 ядра, 12 ГБ), 1 T4, 1 TPU v5e-1 (хост 4 ядра по cgroup, 47 ГБ). Выдача машины 5–6 с. Везде Node 22, ffmpeg 6.1, выход в интернет из США.
- Remotion 2K: 2 ядра — ~1,27 с на кадр; хост TPU — 0,24–0,31 с на кадр. Флаги Remotion и деление на куски один хост не ускоряют, GPU T4 Remotion не ускоряет. Ускорение — только больше машин. На Pro лимиты одновременных машин и High-RAM (8 ядер) **ещё не замерены** — перепроверить `scripts/colab_parallel_probe.sh` перед массовым рендером.
- Бесплатный CPU у Kaggle сильнее (5 сессий по 4 ядра и 31 ГБ, 2× T4 на 30 ч в неделю): скилл `kaggle-free-compute`.

## Рендер Remotion
Рецепт с замерами: `references/remotion-cpu-render.md`. Пример: `scripts/remotion_test.sh` + `scripts/remotion_job.py`.

## Видео-апскейл на Colab, HF и Modal (утверждённый стандарт Павла, 12.12.2026)
| Приоритет и задача | Модель и репо | Ресурс и маршрут | Кратность / Скорость / Заметки |
|---|---|---|---|
| **🥇 №1 — Быстрые ролики и рабочий поток** (4K 30fps, спокойные/чёткие кадры, логотипы) | **`RelayVSR`** (`kopper/RelayVSR`, `Apache-2.0`, `Upsampler/relayvsr`) | **Hugging Face ZeroGPU** (`xBers` PRO, 0 ₽) | **В 6× быстрее SeedVR2:** `2-Tile 5K→4K` для 9:16 (`2160×3840 @ 30fps`, ~5 мин / 209 с ZeroGPU) или 1-pass `scale="4x"` для 3:2/16:9 (~3 мин / 99 с). Лимит вызова ≤10 с (резать по `6.75–7.5 с`). |
| **🥈 №2 — Качественные ролики для соцсетей** (Reels / Shorts / YouTube, вытаскивание лиц, тёмный свет, motion blur) | **`SeedVR2-3B-FP8`** (`numz/ComfyUI-SeedVR2_VideoUpscaler` v2.5.24, `--color_correction lab`) | **1) Primary: Google Colab Pro+ GPU** (`H100` → `A100` → `L4`, НЕ `T4`) → **2) Fallback (ТОЛЬКО если Colab не сработал): `Modal.com`** (`MODAL_PROFILE=acc2`, `A100-80GB`, `/opt/seedvr2-modal/seedvr2_modal.py`) | **Эталонное качество лиц и de-blur.** На Colab L4: `1080×1920 @ 24fps` ~30 мин (`--dit_offload_device cpu --vae_offload_device cpu --vae_encode_tiled --vae_decode_tiled`). На Modal `A100-80GB` (без оффлоада, Volume `seedvr2-weights-cache`): `2160×1440 @ 24fps` ~14 мин (`$0.67` из `$30` бесплатных кредитов `acc2`). |
| Резервный 4K без диффузии (T4) | **`4x-ClearRealityV1` (`SPAN`)** / **`Real-ESRGAN v3 DNI`** (`spandrel` FP16) | Colab `T4` (0 ₽) | Честный 4K (`2160×3840 @ 30fps`) за ~7 мин на T4, 100% точность текста без дорисовок. |
| Резерв (свой приватный Space / 4K A100) | **`JunhaoZhuang/FlashVSR-v1.1`** / `xBers/flashvsr-plus-studio` | HF ZeroGPU / Colab A100 | Быстрый 1080p (~2 мин ZeroGPU) или 4K на A100 (`LCSA`), но на мелком тексте логотипов уступает `RelayVSR`/`SeedVR2`. |
| Только абстрактный B-roll (НЕ лица/бренды!) | **`Lightricks/LTX-2.5-22b-IC-LoRA-Pixel-Spatial-Upscaler`** (`Virwirl/ltx-2-5-pixel-video-upscaler`) | HF ZeroGPU (1 чанк ≤46 кадров) | Генеративный перерисовщик: подменяет реальные лица и ломает логотипы — для людей и брендов не использовать. |

## Smoke tests
- «Сколько у меня юнитов Colab?» → `ssh hostinger '/root/.local/bin/colab --auth=oauth2 usage'`.
- «Какие GPU мне доступны?» → `scripts/colab_tier.py` (`eligibleGpus`).
- «Отрендери кусок урока на Colab» → рецепт Remotion, части по 20 МБ, `--timeout 0`, `colab stop`, проверка кадра.
- «Прогони FlashVSR на Colab» → `colab run --gpu A100 --timeout 0`; при отказе L4 или G4, затем Modal/HF.
- «Подключи Colab MCP к Claude / Antigravity» → уже подключено, см. `references/agent-channels.md`, разд. 2а; если нужна повторная авторизация — в Claude: `claude mcp login colab` во вкладке терминала, в Antigravity: `Plugins → Installed → MCP Servers → colab → Authenticate`.

## Red flags
- Рендер или установка на маке.
- Сессия без `colab stop` или без `trap`; забытый `--keep`.
- `exec` или `run` без `--timeout 0` для долгой задачи.
- Расход взят из таблицы, а не из `colab usage`; H100/G4/A100 запущены без оценки юнитов.
- Агент вводит пароль или код входа вместо Павла; читает или выводит `keyring_pass.cfg`, client secret OAuth или токен рантайма.
- MCP Colab добавлен в `~/.claude.json` без «да» Павла.
- `agy` в Colab под аккаунтом из рабочего кольца `agy-worker`: тратит ту же квоту, аккаунт может уйти в блок на 7 дней.

## Грабли / Уроки
- **`create_runtime` на `L4` при уже активном `L4` рантайме → `FAILED_PRECONDITION`**: перед созданием нового рантайма через MCP `colab` проверяй `list_runtimes`; если нужный ускоритель уже занят другим рантаймом и трогать его нельзя, сразу падай на запасной тип (например `T4`) с новым `requestId`. _(Antigravity · модель не указана · 11.12.2026)_
- **Стандартный Colab T4 (`SHAPE_STANDARD`) имеет лишь 12 GiB CPU RAM без swap и pre-Ampere SM 7.5**: включение `offload_to_cpu=True` при одновременной загрузке тяжёлых моделей (например ACE-Step 1.5 DiT + LM) роняет ядро по CPU OOM (`The operation was aborted`), а `float16` даёт NaN-переполнение (`device-side assert` / `NaN latents`) → держать веса на GPU (`offload_to_cpu=False`, 15.3 GiB VRAM) и использовать `bfloat16` (эмуляция на T4) вместо `float16`. _(Antigravity · модель не указана · 11.12.2026)_
- **Массовый `FAILED_PRECONDITION` на `G4` / `H100` / `A100` / `L4` через MCP `colab` при пустом `list_runtimes`**: даже на `SUBSCRIPTION_TIER_PRO_PLUS` старшие GPU могут сразу отказать по региональной квоте/ёмкости, пока `T4` остаётся доступен, а параллельный агент в другом регионе (`us-central1`) может в это же время поднять `A100` → не тестировать диагностический `T4` при задаче под 96 ГБ VRAM, перепроверять `list_runtimes` перед новым циклом попыток и при отказе всех старших GPU сразу эскалировать координатору (или уходить в `colab` CLI / Modal). _(Antigravity · модель не указана · 11.12.2026)_
- **Отказ `G4` / `H100` / `A100 SHAPE_HIGHMEM` через MCP `colab` (`FAILED_PRECONDITION`) при свободном `A100 SHAPE_STANDARD` (40 ГБ)**: в fallback-цепочке не пропускай `A100 SHAPE_STANDARD` перед откатом на `L4`/`T4` (с отдельным UUID `requestId`). _(Antigravity · модель не указана · 11.12.2026)_
- **`ai-toolkit` на образе Colab (Python 3.13) падает на `pip install -r requirements.txt` из-за `scipy==1.12.0`**: ставь `pip install -r requirements_base.txt` поверх системного `scipy` (`1.16.x`); при обучении LoRA личности (`zimage`) не пиши постоянные физические черты в `.txt`-подписи, чтобы они привязывались к trigger-токену. _(Antigravity · модель не указана · 11.12.2026)_
- **MCP `colab` `execute_code` имеет клиентский таймаут 3 минуты (`context deadline exceeded` ровно на `3m0s`)**: длинные `time.sleep(180+)` внутри `execute_code` обрывают клиентский вызов → опрашивай фоновые процессы короткими интервалами `<= 90 с` и ограничивай `stdout` до `< 4500` символов, чтобы ответ не уходил во внешний дамп. _(Antigravity · модель не указана · 12.12.2026)_
- **`uv pip install` в активированном venv + `ai-toolkit` (`minimax_h3_image`, `convrot8`) на `torch 2.6` / `triton 3.2`**: `source venv/bin/activate` не переключает `uv` со системного Python 3.13 → передавай `--python /path/to/venv/bin/python` в `uv venv --python 3.11`; при `NameError` на вложенных `@triton.jit` и `list[torch.Tensor]` в `custom_op` меняй аннотации на `List[torch.Tensor]`, выноси вложенные `@triton.jit` в `globals()` и ставь `ROT_ACT_QUANT_MAX_K = 0` в `convrot_w4a8_quant.py`. _(Antigravity · модель не указана · 12.12.2026)_
- **Скачивание файлов по `connectionInfo.url` из MCP `colab` (`get_runtime` / `list_runtimes`) отдаёт `404 Not Found` на `/files/content/...`**: публичный `connectionInfo` MCP не проксирует файловый эндпоинт напрямую → забирай артефакты через туннельный клиент `colab_cli` на VPS (`Client(Prod(), get_credentials(state.client_oauth_config, provider=AuthProvider.OAUTH2), use_public_api=False).list_assignments()` → `GET {runtime_proxy_info.url}/files/content/...` с `params={"authuser": "0", "colab-runtime-proxy-token": runtime_proxy_info.token}`). _(Antigravity · Gemini 4 Carbon (High) · 12.12.2026)_
- **`ComfyUI-WanVideoWrapper` (`Wan 2.2 Animate 14B FP8`, `replace` mode) на Colab L4 (22.0 GiB VRAM) падает в `CUDA OOM` и сдвигает тайминг при наивном запуске**: `WanVideoClipVisionEncode` оставляет ~3.2 ГБ в VRAM даже после `unload_all_models()`, а `wananimate_loop` (`num_frames > frame_window_size`) возвращает 1-кортеж `({"video": ...},)` с ping-pong паддингом в хвосте → предрассчитывай `clip_embeds`/`text_embeds` отдельным подпроцессом в `.pt`, ставь `blocks_to_swap=14..16` (`use_non_blocking=True, prefetch_blocks=1`), бери `samples = res[0]` и отрезай строго первые кадры `out[:T]` (а не `out[-T:]`). _(Antigravity · Gemini 4 Carbon (High) · 12.12.2026)_
- **4K-апскейл видео на Colab T4 (`SM 7.5`, 15.6 ГБ VRAM, 12 ГБ RAM)**: `SeedVR2-3B` (эмуляция BF16 → ~25 с/кадр, `cudaMallocAsync` retries) и тяжёлые 23-блочные `RRDBNet` (`RealESRGAN_x4plus` / `4x-UltraSharp` → 0.17 fps, 45 мин на 450 кадров) на T4 непрактичны; оптимальный быстрый 4K-стек на T4 в нативном `FP16` через `spandrel` (подавать базовую сетку `720×1280` → 4× SR `2880×5120` → GPU `interpolate(area)` в `2160×3840` + прямой pipe в `ffmpeg`): **`4x-ClearRealityV1` (`SPAN`)** (живая текстура кожи/волос, ~7 мин на 450 кадров 4K с кодированием) и **`realesr-general-x4v3` + `wdn` 30% (`SRVGGNetCompact`)** (чистый шумодав + векторно-резкий текст, ~7 мин). Скачивание через `GET {connectionInfo.url}/files/content/<file>` с `X-Colab-Runtime-Proxy-Token` на `T4` отработало напрямую (`200 OK` на 45 МБ). _(Antigravity · Gemini 4 Neon (xhigh) · 12.12.2026)_
- **4 последовательных `FAILED_PRECONDITION` на старших GPU при занятом `A100` в `list_runtimes` + завершение хода без `schedule`**: если в `list_runtimes` уже активен `A100` чужой задачи, не перебирать 4 старших GPU — сразу уходить на HF ZeroGPU Space через `gradio_client` (где подходит по лимиту UI, например `1024 px`, за `0 CU`), а при фоновой сборке в Colab всегда вызывать `schedule(DurationSeconds=...)` перед окончанием хода, чтобы watchdog не сжигал время простоя. _(Antigravity · Gemini 4 Neon (High) · 12.12.2026)_
- **Вызов `colab:create_runtime` в MCP без обёртки `{"runtime": {"runtimeSpec": ...}}` ломает MCP-сессию (`server name colab failed to load: sending "tools/call": Bad Request`)**: перед созданием рантайма сверяйся со схемой `create_runtime.json`, передавай строго вложенный `runtime.runtimeSpec` + `requestId`, а при переходе MCP `colab` в `Bad Request` (или массовом `HTTP 503` на `G4`/`H100`/`A100` в CLI) — сразу переключайся на `/root/.local/bin/colab --auth=oauth2` на VPS или на `Modal` (`acc2`). _(Antigravity · модель не указана · 12.12.2026)_
- **Вызов `colab run -s <имя_живой_GPU_сессии>` стирает привязку к активному GPU**: `colab run` всегда поднимает временную CPU-машину и по завершении удаляет `<name>` из `~/.config/colab-cli/sessions.json`, оставляя саму A100/H100 висеть и тратить CU в облаке → для работы в уже поднятой сессии вызывай строго `colab exec --timeout 90 -s <name> -f script.py`. _(Antigravity · Gemini 4 Carbon (High) · 13.12.2026)_
- **`onnxruntime-gpu` (`FaceFusion 3.9`, `InsightFace`) на образе Colab с CUDA 13 (`torch 2.9+cu130`, Python 3.13) молча откатывается на CPU**: `requirements.txt` часто ставит CPU `onnxruntime` поверх `onnxruntime-gpu`, а `libonnxruntime_providers_cuda.so` требует одновременно CUDA 13 (`/usr/local/cuda/targets/x86_64-linux/lib`) и `libcudnn.so.9` из `/usr/local/lib/python3.13/dist-packages/nvidia/cudnn/lib` → удаляй оба пакета, ставь только `onnxruntime-gpu` и экспортируй оба пути в `LD_LIBRARY_PATH` (сокращает рендер `512×512` с 20 мин до <60 с на A100; детали в `viggle-remake-v2v-swap`). _(Antigravity · Gemini 4 Carbon (High) · 13.12.2026)_

## Авторство и история правок
| Дата | Харнесс · модель | Что сделано |
|---|---|---|
| до 11.12.2026 | не зафиксировано | Исходная версия скилла `colab-cli` |
| 11.12.2026 | Antigravity · модель не указана | Добавлены 2 урока в «Грабли / Уроки» по MCP `colab` (`L4` `FAILED_PRECONDITION` и CPU RAM / `float16`→`bfloat16` на `T4`) |
| 11.12.2026 | Antigravity · модель не указана | Добавлен урок в «Грабли / Уроки» про массовый `FAILED_PRECONDITION` на старших GPU и коллизию с параллельным рантаймом |
| 11.12.2026 | Antigravity · модель не указана | Добавлены 2 урока в «Грабли / Уроки»: `A100 SHAPE_STANDARD` в fallback и `ai-toolkit` (`requirements_base.txt` на Python 3.13 + подписи для LoRA) |
| 12.12.2026 | Antigravity · модель не указана | Добавлены 2 урока в «Грабли / Уроки»: 3-минутный клиентский таймаут `execute_code` / размер stdout и `uv pip --python` + патчи `convrot8` (`triton 3.2` / `torch 2.6`) для `minimax_h3_image` |
| 12.12.2026 | Antigravity · Gemini 4 Carbon (High) | Добавлены 2 урока в «Грабли / Уроки»: скачивание файлов с Colab через туннельный `runtime_proxy_info` вместо `connectionInfo` (404) и запуск `Wan 2.2 Animate 14B` на L4 без утечки CLIP VRAM и сдвига `wananimate_loop` |
| 12.12.2026 | Antigravity · Gemini 4 Neon (High) | Добавлен раздел по видео-апскейлерам (`FlashVSR-v1.1` LCSA vs `LTX-2.5 Pixel Spatial Upscaler` IC-LoRA vs `SeedVR2-3B`) с живыми замерами и ссылкой на HF Space |
| 12.12.2026 | Antigravity · Gemini 4 Neon (xhigh) | Добавлен замер и быстрый 4K-стек видео-апскейла на Colab T4 (`spandrel` FP16: `4x-ClearRealityV1` SPAN и `Real-ESRGAN v3 DNI` vs медленные `SeedVR2-3B`/RRDBNet) |
| 12.12.2026 | Antigravity · Gemini 4 Neon (High) | Добавлен урок в «Грабли / Уроки»: быстрый переход на HF ZeroGPU при занятом `A100` в `list_runtimes` и обязательный `schedule` при фоновых задачах Colab |
| 12.12.2026 | Antigravity · Gemini 4 Neon (xhigh) | Обновлена таблица видео-апскейла по утверждённому стандарту Павла от 12.12.2026: №1 `RelayVSR` (HF ZeroGPU), №2 `SeedVR2-3B v2.5` для соцсетей с обязательным фокусом на **Colab Pro+ GPU → fallback Modal.com** |
| 12.12.2026 | Antigravity · модель не указана | Добавлен урок в «Грабли / Уроки» по `colab:create_runtime` без вложенной обёртки `runtime.runtimeSpec` (`Bad Request` роняет MCP-сессию) и быстрому переходу на CLI/Modal |
| 13.12.2026 | Antigravity · Gemini 4 Carbon (High) | Добавлены 2 урока в «Грабли / Уроки»: запрет `colab run -s <живая_GPU_сессия>` (стирает `sessions.json`) и `LD_LIBRARY_PATH` для `onnxruntime-gpu` под CUDA 13 + cuDNN 9 (`FaceFusion 3.9`, скилл `viggle-remake-v2v-swap`) |
