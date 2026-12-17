# YesCaptcha API — справочник интеграции

## Базовые параметры
- **Global API:** `https://api.yescaptcha.com`
- **China API (альтернатива):** `https://cn.yescaptcha.com`
- **Протокол:** `POST` с `Content-Type: application/json`, ключ передаётся в поле `"clientKey"`.
- **Биллинг:** `1 000 pts = ¥1` (~`$0.14`). Неудачные и просроченные задачи автоматически возвращают pts на баланс.

---

## Методы API

### 1. `POST /getBalance` (бесплатный)
Запрос:
```json
{
  "clientKey": "<YESCAPTCHA_API_KEY>"
}
```
Ответ:
```json
{
  "errorId": 0,
  "balance": 9920,
  "softBalance": 0,
  "inviteBalance": 0,
  "inviteBy": 0
}
```

### 2. `POST /createTask`
Запрос для **reCAPTCHA v3 (high score 0.9)**:
```json
{
  "clientKey": "<YESCAPTCHA_API_KEY>",
  "task": {
    "type": "RecaptchaV3TaskProxylessM1S9",
    "websiteURL": "https://flow.google.com/project/<uuid>",
    "websiteKey": "<SITEKEY>",
    "pageAction": "IMAGE_GENERATION",
    "minScore": 0.9,
    "userAgent": "Mozilla/5.0 ..."
  }
}
```
Запрос для **Cloudflare Turnstile**:
```json
{
  "clientKey": "<YESCAPTCHA_API_KEY>",
  "task": {
    "type": "TurnstileTaskProxyless",
    "websiteURL": "https://example.com/protected",
    "websiteKey": "0x4AAAAAAAB...",
    "action": "optional_action",
    "data": "optional_cdata"
  }
}
```
Ответ при успехе:
```json
{
  "errorId": 0,
  "taskId": "01a27df4-9340-773f-a26b-139c035e24ce"
}
```

### 3. `POST /getTaskResult`
Опрос раз в **3–5 секунд** (до ~110–120 с):
```json
{
  "clientKey": "<YESCAPTCHA_API_KEY>",
  "taskId": "01a27df4-9340-773f-a26b-139c035e24ce"
}
```
Состояния ответа:
- В работе: `{"errorId": 0, "status": "processing"}`
- Готово:
  ```json
  {
    "errorId": 0,
    "status": "ready",
    "solution": {
      "gRecaptchaResponse": "0cAIVhk...",
      "userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36"
    }
  }
  ```
  Для Turnstile вместо/вместе с `gRecaptchaResponse` может приходить `solution.token`.
- Ошибка: `errorId != 0`, `errorCode` (`ERROR_CAPTCHA_UNSOLVABLE`, `ERROR_TASK_TIMEOUT`, `ERROR_NO_SLOT_AVAILABLE`, `ERROR_NO_SLOT_AVAILABLE_BLOCK`, `ERROR_ZERO_BALANCE` и т.д.).

---

## Типичные ошибки и обработка в продакшн-софте

| Ситуация | Поведение | Что делать в коде |
|---|---|---|
| `ERROR_NO_SLOT_AVAILABLE` / `_BLOCK` | Временная нехватка воркеров на стороне YesCaptcha | Повторять `createTask` с возрастающей паузой (напр. 3, 6, 12 с), не проваливать весь запрос сразу |
| HTTP `>= 500` (напр. `502` Cloudflare) | Прокси/сервер недоступен; тело может быть HTML | Проверять `status_code >= 500` **до** вызова `.json()`; переключаться на резерв / делать retry |
| Целевой сайт отвергает валидный токен | Рассинхрон `User-Agent` / `sec-ch-ua` или низкий v3 score | Передавать `M1S9` (`minScore: 0.9`) и пересобирать `User-Agent` + `sec-ch-ua*` HTTP-сессии из `solution.userAgent` |
| `ERROR_ZERO_BALANCE` | Закончились pts | Останавливать ретраи и сигнализировать о пополнении баланса |

---

## Паттерн авто-фолбека (референс `/opt/flow2api`, коммит `ed6659b`)
1. При `captcha_method = "flow2api_team"` (бесплатный шлюз с аналогичным `createTask`/`getTaskResult` API):
   - Строится упорядоченный список кандидатов `[primary, fallback_1, ...]`, где в хвост автоматически добавляются все настроенные платные провайдеры с непустым ключом (приоритет у `yescaptcha`).
   - Если `flow2api_team` возвращает `HTTP >= 500`, не-JSON или `None`: фиксируется `_flow2api_team_cooldown_until = monotonic() + 180.0`, и цикл немедленно переходит к `yescaptcha` в рамках **того же клиентского запроса**.
   - Пока `monotonic() < _flow2api_team_cooldown_until`, `flow2api_team` пропускается сразу без сетевого запроса, экономя задержку; после 180 с снова проверяется первым.
2. Повторная проверка БД `flow2api` после правки настроек на VPS:
   ```bash
   sqlite3 -readonly /opt/flow2api/data/flow.db "SELECT captcha_method, length(yescaptcha_api_key), yescaptcha_base_url, yescaptcha_task_type FROM captcha_config;"
   ```
