# Каналы управления Colab для агентов (сверено 09.12.2026)

Шесть способов. Для работы агента основной — **Colab CLI на VPS** (см. `SKILL.md`). Остальные описаны здесь: что это, как подключить, когда брать.

| Канал | Что умеет | Где живёт | Когда брать |
|---|---|---|---|
| Colab CLI (`colab`) | машина → код → файлы → выключение, ssh, лог в `.ipynb` | VPS, `/root/.local/bin/colab` | **по умолчанию**: рендер, GPU-задачи, пакетные прогоны |
| REST API `colaboratory.googleapis.com` v1beta | создать, посмотреть и удалить рантайм, список доступных машин, уровень подписки. **Код не запускает** | любой HTTP-клиент | свой сервис или n8n, которому нужно поднять или погасить машину без CLI |
| Удалённый MCP `https://colaboratory.googleapis.com/mcp` | то же, что REST, плюс сессии ядра и `execute_code` | клиент MCP (Claude Code, claude.ai, Antigravity) | агенту в чате нужен GPU на пару шагов, а CLI под рукой нет |
| Открытый `colab-mcp` (GitHub) | локальный агент правит и запускает **открытый в браузере** блокнот | stdio-сервер на машине агента | Павел хочет видеть, как агент строит блокнот на экране |
| Antigravity CLI внутри Colab (`agy`) | агент на самой машине Colab: правит ячейки, ставит пакеты, гоняет скрипты | Terminal в Colab, браузер | Павел работает в блокноте руками и хочет помощника рядом |
| Режим визуализации + полноэкранная ссылка | дашборд из данных по запросу словами, ссылка на вывод одной ячейки | браузер, меню Gemini | быстро показать график или дашборд людям |

---

## 1. REST API (v1beta)

Источники: https://developers.google.com/colab/api/reference/rest, discovery `https://colaboratory.googleapis.com/$discovery/rest?version=v1beta` (ревизия 20261208).

Методы:
- `GET /v1beta/subscription` — уровень: `SUBSCRIPTION_TIER_FREE | _PRO | _PRO_PLUS`.
- `GET /v1beta/runtimespecs` — какие машины есть и доступны ли (`eligible`). Ключ машины: `variant` (CPU/GPU/TPU), `accelerator`, `shape` (`SHAPE_STANDARD | SHAPE_HIGHMEM`).
- `POST /v1beta/runtimes?runtimeId=…&requestId=<uuid>` — создать; `GET`/`DELETE /v1beta/runtimes/{id}`; `GET /v1beta/runtimes` — список.
- `GET /v1/operations/{name}`, `…:wait` — долгие операции.
- У рантайма есть `connectionInfo {url, token, expireTime}`, через него идут файлы (см. раздел MCP ниже).

Scopes: `https://www.googleapis.com/auth/colaboratory` (полный) и `https://www.googleapis.com/auth/colaboratory.readonly` (чтение).

**Обязателен проект Google Cloud (quota project).** Проверено 09.12.2026 на VPS: запрос с токеном Colab CLI (oauth2) вернул на все три GET-метода `403 PERMISSION_DENIED … requires a quota project`. Значит, нужен свой проект GCP с включённым API и заголовок `X-Goog-User-Project: <PROJECT_ID>` (или `gcloud auth application-default set-quota-project <PROJECT_ID>`). Включить API: `gcloud services enable colaboratory.googleapis.com --project=<PROJECT_ID>`. Нужна ли привязанная оплата к проекту, для Colab API отдельно не сказано. В общей инструкции по MCP Google просит «Verify that billing is enabled». **Вживую с проектом не проверено.**

## 2. Удалённый MCP-сервер Colab

Источник: https://developers.google.com/colab/api/reference/mcp. Эндпоинт: `https://colaboratory.googleapis.com/mcp` (HTTP). Это сервер Google, своего процесса на маке нет.

Инструменты:
- `list_runtime_specs` → `create_runtime` (новый UUID в `requestId`; `FAILED_PRECONDITION` = нет мощности, кончились юниты или слишком много машин), `list_runtimes`, `get_runtime`, `delete_runtime` (удаляет всё на машине без возврата; только по просьбе).
- `create_session` / `list_sessions` / `delete_session` — ядра Jupyter. Закрывать только свои сессии.
- `execute_code` — Python в ядре, отдаёт stdout/stderr/результат текстом (картинки не отдаёт). Обрыв через **600 с** (`DEADLINE_EXCEEDED`), но код продолжает работать: повтор того же вызова с тем же `session` и `executionId` подхватывает результат. Для каждого запуска новый UUID в `executionId`. Одна сессия выполняет по одному вызову: для параллели одна сессия на задачу.
- `get_subscription` — free / Pro / Pro+.
- Файлы не гонять через `execute_code` в base64. Нужен HTTP к `connectionInfo.url` с заголовком `X-Colab-Runtime-Proxy-Token: <token>`: скачать `GET {url}/files/content/x.mp4` (поддерживает `Range`), загрузить `PUT {url}/api/contents/content/x` JSON `{"type":"file","format":"base64","content":…}`, кусками до 50 МБ (`"chunk": 1, 2, …, -1`). Токен живёт около часа, потом снова `get_runtime`.

Авторизация (https://docs.cloud.google.com/mcp/authenticate-mcp, https://docs.cloud.google.com/mcp/configure-mcp-ai-application):
1. Проект Google Cloud, в нём `gcloud services enable colaboratory.googleapis.com`.
2. Google Auth Platform → Clients → Create client → тип **Web application**.
3. Scope: `https://www.googleapis.com/auth/colaboratory`.

Подключение к Claude Code (официальная инструкция Google для Claude Code, Claude Desktop и claude.ai одна):
- redirect URI клиента: `https://claude.ai/api/mcp/auth_callback`;
- в claude.ai → Настройки → Connectors → Add custom connector: URL `https://colaboratory.googleapis.com/mcp`, в Advanced settings Client ID и Client secret. Коннекторы claude.ai видны и в Claude Code Desktop.
- Вариант только для Claude Code (по справке `claude mcp add --help`, **вживую не проверено**): `claude mcp add --transport http -s user colab https://colaboratory.googleapis.com/mcp --client-id <ID> --client-secret --callback-port 8765`. Секрет CLI спросит сам или возьмёт из `MCP_CLIENT_SECRET`. В клиенте Google тогда добавить redirect `http://localhost:8765/callback`.
- Где взять quota project для MCP-клиента, в инструкции Google не сказано. Если сервер ответит тем же 403, что REST, нужен заголовок `X-Goog-User-Project: <PROJECT_ID>` (`-H` у `claude mcp add`). **Не проверено.**

ZCode, Antigravity, Codex и другие клиенты: годится любой клиент MCP с транспортом HTTP и OAuth. Если клиент умеет только заголовки, можно подставить `Authorization: Bearer <access token>` от ADC (`gcloud auth application-default login --scopes=openid,https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/colaboratory`, затем `gcloud auth application-default print-access-token`). Такой токен живёт около часа, для постоянной работы это неудобно. **Для ZCode вживую не проверено.**

**Правило Павла:** в `~/.claude.json` и другие конфиги MCP ничего не добавлять без его отдельного «да». Мак на 8 ГБ, MCP идут через `mcp-proxy`, порядок — в скилле `mac-mcp-proxy-ops`. Удалённый HTTP-сервер память не ест, но правило то же.

### 2а. Как подключено у Павла (09.12.2026, аккаунт <your-google-account>)

- Проект GCP `<YOUR_COLAB_GCP_PROJECT>` («Colab Agents»), Colab API включён. Google Auth Platform: тип External, режим **Testing**, тестовый пользователь <your-google-account>.
- Публикация («In production») не сделана: Google требует домашнюю страницу, ссылку на политику конфиденциальности и подтверждённые домены. Следствие режима Testing: refresh-токен живёт **7 дней**, потом вход повторить (Claude Code: `claude mcp login colab` в интерактивном терминале; Antigravity: `Plugins → Installed → MCP Servers → colab → Authenticate`).
- OAuth-клиент `colab-mcp-agents` (Web application, отмечено «Use this client for an AI-powered agent» — Google советует это для MCP-инструментов). Адреса возврата: `http://localhost:8765/callback`, `http://127.0.0.1:8765/callback` (Claude Code, у разных версий разный), `https://claude.ai/api/mcp/auth_callback` (claude.ai / Desktop), `https://antigravity.google/oauth-callback` (Antigravity).
- ID и секрет клиента: `~/.config/colab-mcp/colab-mcp.env` (`COLAB_OAUTH_CLIENT_ID`, `COLAB_OAUTH_CLIENT_SECRET`, `COLAB_GCP_PROJECT`, `COLAB_MCP_URL`) и JSON `~/.config/colab-mcp/client_secret.json`, права 600. Значения не печатать.
- Claude Code (user scope, `~/.claude.json`, бэкап `~/.claude.json.bak-*-colab`):
  `MCP_CLIENT_SECRET=$COLAB_OAUTH_CLIENT_SECRET claude mcp add --transport http -s user colab $COLAB_MCP_URL --client-id $COLAB_OAUTH_CLIENT_ID --client-secret --callback-port 8765 -H "X-Goog-User-Project: $COLAB_GCP_PROJECT"`.
  Удалённый HTTP-сервер: локального процесса нет, `mcp-proxy` не нужен.
- `claude mcp login colab` из фонового Bash падает («stdin isn't a terminal») — запускать во вкладке терминала приложения; браузер откроется сам, scope `colaboratory`.
- Antigravity (`~/.gemini/config/mcp_config.json`, бэкап `*.bak-*-colab`): запись `"colab": {"serverUrl": ".../mcp", "headers": {"X-Goog-User-Project": "<YOUR_COLAB_GCP_PROJECT>"}, "oauth": {"clientId": "…", "clientSecret": "…"}}`. Вход в Antigravity App: `Plugins` (левый сайдбар) → вкладка `Installed` → развернуть секцию `MCP Servers` (свёрнута по умолчанию) → `colab` → `Authenticate` → выбрать аккаунт `<your-google-account>` в браузере → скопировать код с `antigravity.google/oauth-callback`, вставить в поле кода рядом с `colab` в Antigravity и нажать `Submit`. Токен OAuth сохраняется в `~/.gemini/antigravity/mcp_oauth_tokens.json` (файл не читать целиком и не печатать).
- **Проверено живьём 09.12.2026:**
  - Claude Code: `claude mcp get colab` → `✔ Connected`; чистая сессия вызвала `get_subscription` → `SUBSCRIPTION_TIER_PRO` и `list_runtime_specs` → eligible CPU, T4, A100, L4, G4, TPU V5E1/V6E1, H100 не eligible. Новый MCP в уже открытую сессию не подгружается — нужна новая сессия.
  - Antigravity: `initialize`/`tools/list` отдают HTTP `200` без токена (схемы 11 инструментов сразу кэшируются в `~/.gemini/antigravity/mcp/colab/`), а `401 Unauthorized` возвращается только на `tools/call` до завершения OAuth. После входа: `get_subscription` → `SUBSCRIPTION_TIER_PRO`; `list_runtime_specs` → eligible CPU (`STANDARD`/`HIGHMEM`), GPU `T4` (`STANDARD`/`HIGHMEM`), `L4` (`STANDARD`), `A100` (`STANDARD`/`HIGHMEM`), `G4` (`STANDARD`), TPU `V5E1`/`V6E1` (`STANDARD`), `H100` не eligible; `list_runtimes` → 0 активных машин.
- **Перепроверено после апгрейда 10.12.2026 (Antigravity MCP + VPS CLI):** `get_subscription` → `SUBSCRIPTION_TIER_PRO_PLUS`; `list_runtime_specs` → все 11 конфигураций `eligible: true` (включая `H100`); `list_runtimes` → 0; `colab --auth=oauth2 usage` → баланс **2512.45 CU**, расход 0/ч.
- Грабля Cloud Console: в окне «OAuth client created» кнопка копирования подписана самим секретом — `find`/дерево доступности выдают его. Не искать элементы в этом окне, просить человека нажать «Download JSON».

## 3. Открытый `colab-mcp` (локальный мост к блокноту в браузере)

Источник: https://github.com/googlecolab/colab-mcp (анонс в release notes 25.03.2026). Агент на компьютере управляет блокнотом, **открытым во вкладке браузера**: создаёт ячейки, запускает, показывает результат. Клиенту нужна поддержка `notifications/tools/list_changed`, а сам клиент должен работать на том же компьютере (в списке Claude Code, Gemini CLI, Windsurf).

Конфиг (stdio):
```json
"colab-mcp": {"command": "uvx", "args": ["git+https://github.com/googlecolab/colab-mcp"], "timeout": 30000}
```
На маке Павла это stdio-сервер: подключать только через `mac-mcp-proxy-ops` и только после «да» Павла. На VPS без браузера смысла нет. **Вживую не проверено.**

## 4. Antigravity CLI внутри Colab

Источники: release notes 16.09.2026 («Antigravity CLI is now pre-installed within Colab Terminal»), блокнот https://colab.research.google.com/notebooks/antigravity_cli.ipynb.

- Открыть: `Ctrl+Shift+P` (`Cmd+Shift+P`) → **Antigravity CLI**, или Terminal внизу страницы → `agy`.
- При первом запуске на машине нужен вход. Настройки (`/model`, режим `Shift+Tab`: accept-edits / plan, `/config`) Colab хранит в аккаунте. Файлы в `~/.gemini` (скиллы `~/.gemini/config/skills/`, правила `~/.gemini/GEMINI.md`, MCP `~/.gemini/config/mcp_config.json` или `agy mcp add`) живут только до конца жизни машины.
- Умеет: читать файлы машины (`@sample_data/...`), добавлять, править и запускать ячейки, чинить ошибки по трейсбеку, ставить пакеты, смотреть GPU, гонять скрипт в фоне, пока ядро свободно. `/skills reload` перечитывает скиллы. `/plugin` открывает маркетплейс.
- Можно войти через проект GCP (ADC): ячейка ставит `AGY_ADC_AUTH=true`, `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_QUOTA_PROJECT`, дальше `/exit` → `source ~/.bashrc` → `agy`. Тогда расходуется квота проекта, а не личная.

Как это соотносится с пулом `agy-worker` Павла: если войти тем же Google-аккаунтом, что у воркера, `agy` в Colab тратит **ту же квоту Antigravity**. Когда квота кончается, аккаунт блокируется на 7 дней (см. скилл `antigravity-worker`). Поэтому в Colab входить аккаунтом, который не занят в рабочем кольце, или через ADC проекта. Для фоновой работы агента без браузера по-прежнему `agy-worker` (Mac или VPS), а GPU — через `colab run`. Запуск `agy` без интерфейса на машине Colab через `colab ssh` **не проверялся**.

## 5. Режим визуализации и полноэкранные ссылки

Источники: release notes 18.06.2026, https://medium.com/google-colab/announcing-visualization-mode-fullscreen-output-sharing-in-google-colab-5f53ffa51494.

- **Visualization Mode**: выбрать в выпадающем меню Gemini в блокноте и описать словами («прочитай датасет X и покажи число фильмов по годам»). Gemini сам пишет код, запускает его, исправляет ошибки и строит интерактивный дашборд (подсказки, масштаб).
- **Fullscreen Output Sharing**: меню вывода ячейки → «Copy link to fullscreen output» (или подсказка «Share dashboard»). Ссылка открывает вывод одной ячейки без кода. Кто её видит, решают права на файл блокнота в Drive.
- Только браузер, API для агента нет. Брать, когда Павлу нужно быстро показать график или дашборд (аналитика роликов, выгрузка CRM) людям одной ссылкой. Для живых дашбордов на сайте остаются свои инструменты.

## 6. Прочее из «Что нового» (для справки)
- Расширение Google Colab для VS Code (ядро Colab для локального `.ipynb`; с мая 2026 там видны ОЗУ, диск, расход юнитов и есть терминал).
- `google.colab.ai`: у платных планов бесплатный доступ к популярным LLM из блокнота (`from google.colab import ai; ai.generate_text(...)`).
- Custom Instructions и Learn Mode для Gemini в Colab (05.2026). Enterprise Runtimes (02.2026) — это Colab Enterprise в GCP, не наш план.
