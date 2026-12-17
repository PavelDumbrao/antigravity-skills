---
name: yescaptcha-api
description: >-
  Программная интеграция YesCaptcha API (api.yescaptcha.com) в софт,
  бэкенд-воркеры и сервисы Павла: создание и поллинг задач (reCAPTCHA v3/v2,
  Cloudflare Turnstile / 5s-shield, Image OCR), проверка баланса getBalance,
  согласование User-Agent, backoff при нехватке слотов и авто-фолбек в flow2api.
  Use when Павел просит подключить YesCaptcha к софту/скрипту, настроить солвер
  капчи по API в своём сервисе, проверить баланс pts YesCaptcha, выбрать тип
  задачи (RecaptchaV3TaskProxylessM1S9, TurnstileTaskProxyless и др.) или
  диагностировать ошибки YesCaptcha в коде.
---

# YesCaptcha API — интеграция солвера в софт

Программный клиент и справочник по API **YesCaptcha** (`https://api.yescaptcha.com`) для интеграции в собственные сервисы, воркеры и оркестраторы (например, как резервный солвер reCAPTCHA v3 в `/opt/flow2api`).

Полные JSON-схемы, ошибки и паттерн авто-фолбека — [docs/reference.md](docs/reference.md). Готовый zero-dependency Python-клиент и CLI для баланса — [scripts/yescaptcha_client.py](scripts/yescaptcha_client.py).

> **Безопасность:** API-ключ YesCaptcha (`clientKey`) хранить строго в `.env` (`YESCAPTCHA_API_KEY`), macOS Keychain или защищённой БД сервиса. **Никогда не хардкодить ключ в коде и не выводить его в логи, скиллы или чаты.** Скилл предназначен исключительно для подключения собственного оплаченного аккаунта к софту и автоматизациям Павла без нарушения политик доступа.

## Когда использовать
- Нужна программная интеграция YesCaptcha (`createTask` / `getTaskResult` / `getBalance`) в свой Python/Node-сервис или воркер.
- Нужно проверить текущий баланс pts аккаунта YesCaptcha Павла (через env или безопасно через `/opt/flow2api/data/flow.db` на VPS без печати ключа).
- Нужно подобрать правильный `task.type` (`RecaptchaV3TaskProxylessM1S9`, `TurnstileTaskProxyless`, `RecaptchaV2TaskProxyless`, `ImageToTextTask`) или починить низкий reCAPTCHA v3 score / несоответствие `User-Agent`.
- Нужно настроить гибридный авто-фолбек (сначала бесплатный/локальный канал, при 5xx/таймауте — автоматический переход на YesCaptcha с cooldown).

## Когда НЕ использовать
- Для ручного прохождения CAPTCHA / анти-бот проверок на сторонних сайтах в браузере или обхода защит чужих систем — такие проверки должен проходить человек или сервис через санкционированный API-поток владельца.
- Для подключения уже настроенного `flow2api` на VPS достаточно профильного скилла [flow2api-media](../flow2api-media/SKILL.md) (тут YesCaptcha уже подключён и работает авто-фолбеком).

## Главные факты (проверено 16.12.2026)
- **Эндпоинты:** основной `https://api.yescaptcha.com` (Global), резерв для Китая `https://cn.yescaptcha.com`. Все запросы — `POST` с JSON и `clientKey` в теле.
- **Тарификация:** базовая единица — points (**1 000 pts = ¥1 ≈ \$0.14**). Ошибки и таймауты (~110 с) автоматически возвращаются на баланс (`getBalance` бесплатный).
- **Боевая инсталляция у Павла:** ключ сохранён в `/opt/flow2api/data/flow.db` (`captcha_config.yescaptcha_api_key`, `RecaptchaV3TaskProxylessM1S9`) на Hostinger VPS. На **16.12.2026** включён приоритет бесплатного `flow2api_team` с автоматическим фолбеком на `yescaptcha` (коммит `ed6659b`, cooldown 180 с); живой остаток на 16.12.2026 — **`9 920` pts**.
- **Основные типы задач (`task.type`):**

| Тип задачи | Назначение | Параметры / score | Ориентир цены |
|---|---|---|---|
| `RecaptchaV3TaskProxylessM1S9` | Строгий Google reCAPTCHA v3 (Google Flow и др.) | `websiteURL`, `websiteKey`, `pageAction`, `minScore: 0.9` | ~`35` pts (живой замер Flow) |
| `RecaptchaV3TaskProxylessM1S7` | reCAPTCHA v3 (повышенный порог) | `minScore: 0.7` | ~25–30 pts |
| `RecaptchaV3TaskProxylessM1` | reCAPTCHA v3 (усиленный метод) | без жёсткого `minScore` | `25` pts |
| `RecaptchaV3TaskProxyless` | Обычный reCAPTCHA v3 | базовый | `20` pts |
| `RecaptchaV2TaskProxyless` / `NoCaptchaTaskProxyless` | reCAPTCHA v2 (без прокси) | `websiteURL`, `websiteKey` | `20` / `15` pts |
| `TurnstileTaskProxyless` | Cloudflare Turnstile | `websiteURL`, `websiteKey`, опц. `action`, `data` | по тарифу Turnstile |
| `CloudFlareTaskS2` | Cloudflare 5s shield → cookies | целевой URL | `25` pts |
| `ImageToTextTask` / `ImageToTextTaskM1` | Картинка OCR (base64) | `body` | `2` / `15` pts |

## Workflow — интеграция в софт
1. **Хранение ключа:** положить ключ в `YESCAPTCHA_API_KEY` (`.env` / Keychain). Перед серией задач проверять баланс:
   ```bash
   YESCAPTCHA_API_KEY=... python3 ~/.agents/skills/yescaptcha-api/scripts/yescaptcha_client.py balance
   ```
   Для проверки ключа из БД `flow2api` на VPS читать ключ только внутри одноразового Python-процесса в read-only режиме (`file:/opt/flow2api/data/flow.db?mode=ro`) и **печатать только `balance`**, не сам `clientKey`.
2. **Выбор задачи и параметров:** для reCAPTCHA v3 с жёсткой проверкой (`Google Flow`, антифрод) брать `RecaptchaV3TaskProxylessM1S9` + указывать точные `websiteURL`, `websiteKey`, `pageAction` и `minScore: 0.9`.
3. **Создание задачи с backoff:** слать `POST /createTask`. При получении `ERROR_NO_SLOT_AVAILABLE` / `ERROR_NO_SLOT_AVAILABLE_BLOCK` делать задержку и повторять (экспоненциальный backoff), не прерывая пайплайн на первом отказе.
4. **Поллинг результата:** опрашивать `POST /getTaskResult` каждые **3–5 с** (обычно решается за 6–12 с), таймаут ожидания до 110–120 с.
5. **Синхронизация `User-Agent` (критично для reCAPTCHA v3):** `solution` возвращает `gRecaptchaResponse` (или `token`) и `userAgent`. Все последующие HTTP-запросы с полученным токеном к целевому сайту отправлять с тем же `User-Agent` и согласованными `sec-ch-ua*` заголовками (иначе целевой API отвергнет токен из-за несоответствия отпечатка).
6. **Гибридный авто-фолбек (рекомендуемый паттерн):** если в сервисе есть бесплатный или локальный решатель (например `flow2api_team`), держать его основным, а при `HTTP >= 500` или ошибке получения токена автоматически переключаться на `yescaptcha` и вешать на основной канал **cooldown 180 с**, чтобы следующие запросы не теряли время на мёртвый хост.

## Smoke tests
- «Проверь сколько поинтов осталось на моём YesCaptcha» → read-only проверка `/getBalance` через ключ из env или из `/opt/flow2api/data/flow.db` на VPS → вывод только баланса (pts) без печати ключа.
- «Подключи YesCaptcha в мой Python-скрипт для reCAPTCHA v3 / Turnstile» → использование паттерна/клиента из `scripts/yescaptcha_client.py` с `YESCAPTCHA_API_KEY` из env, `getTaskResult` polling 3–5 с и пробросом `solution.userAgent`.
- «Сделай авто-фолбек на YesCaptcha, если бесплатный солвер упал с 502» → очередь кандидатов + временный cooldown 180 с на отказавший основной канал (эталон — `FlowClient` в `/opt/flow2api`).

## Red flags
- **Никогда** не печатать и не коммитить `clientKey` / `yescaptcha_api_key` в файлы скилла, git, stdout или сообщения.
- Не использовать `RecaptchaV3TaskProxyless` без `M1S9`/`minScore` для строгих сервисов (вроде Google Flow) — низкий score приведёт к отклонению запроса уже на стороне целевого API при списании капчи.
- Не игнорировать `solution.userAgent`: запрос к целевому сайту под другим `User-Agent` / `sec-ch-ua` даёт `UNUSUAL_ACTIVITY` / пустой отказ.
- Не обновлять конфиг в админке `flow2api` (`POST /api/captcha/config`) частичным JSON без `yescaptcha_api_key` — эндпоинт затирает неуказанные поля `None`.

## Грабли / Уроки
- **`RecaptchaV3TaskProxylessM1S9` на практике с Google Flow списывает `35` pts за токен (¥0.035) и решается за 6–12 с (2–3 полла), а при одновременном апскейле (`ogiZ0b` + `SPrCad`) одна 2K-генерация берёт 2 токена (`70` pts).** Планировать бюджет pts на серийные прогоны с учётом доп. RPC-вызовов (загрузка референса, генерация, апскейл/extend). _(Antigravity · Gemini 4 Hydrogen (XHigh) · 16.12.2026)_
- **Без согласования `User-Agent` и клиентского отпечатка (`sec-ch-ua*`) с `solution.userAgent` целевой сайт может отклонить валидный 0.9-токен.** В `flow2api` это решено пересборкой fingerprint (`_build_fingerprint_from_user_agent`, апстрим `1f0ac62`). При интеграции в свой Python-код обязательно подставлять `solution["userAgent"]` в сессию запроса, использующего токен. _(Antigravity · Gemini 4 Hydrogen (XHigh) · 16.12.2026)_
- **При падении бесплатного солвера (`5xx`, HTML-страница ошибки Cloudflare вместо JSON) вызов `result.json()` роняет пайплайн необработанным `JSONDecodeError`, не давая дойти до резерва.** В клиенте всегда проверять `status_code >= 500` до парсинга JSON, логировать статус и переводить основной канал на cooldown (~180 с), сразу переключаясь на `yescaptcha`. _(Antigravity · Gemini 4 Hydrogen (XHigh) · 16.12.2026)_

---

## Авторство и история правок
| Дата | Харнесс · модель | Что сделано |
|---|---|---|
| 16.12.2026 | Antigravity · Gemini 4 Hydrogen (XHigh) | Создан скилл `yescaptcha-api` (`SKILL.md`, `docs/reference.md`, `scripts/yescaptcha_client.py`) на основе официальной спецификации YesCaptcha и боевого опыта интеграции/авто-фолбека в `flow2api` |
