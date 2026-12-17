# Инструкция для ИИ-агента: установка и адаптация `antigravity-skills`

Этот репозиторий содержит **9 полных боевых скиллов** для **Google Antigravity** (а также совместимых с **Claude Code**, **Codex**, **Cursor**, **ZCode** и **OpenCode**) по созданию видео, работе с **Google Flow (`flow2api`)**, **Google Vids (`vids2api`)**, **Flow Music (`Lyria 4`)**, **Google Colab (CLI, MCP, REST API, GPU/4K upscale)**, встроенным **Nano Banana 3 (`image-generator`)**, **Omni 1.2 Flash**, **YesCaptcha** и постпродакшн-пайплайну **FFmpeg**.

> **Критический запрет для агента:** при установке или адаптации этих скиллов **НЕ сокращай, НЕ суммаризируй и НЕ удаляй** разделы `## Грабли / Уроки`, `## Red flags`, `docs/`, `references/`, `templates/` и `scripts/`. Именно в накопленных кейсах и edge-case фиксах лежит практическая ценность этих скиллов.

---

## Шаг 1. Установка скиллов

Выполни из корня репозитория:

```bash
bash install.sh
```

По умолчанию все 9 папок из `skills/` устанавливаются в `$HOME/.agents/skills/` (общий каталог Antigravity / Codex / агентов).
- Если пользователь также пользуется Claude Code и хочет независимую копию в `$HOME/.claude/skills/`, запусти:
  ```bash
  bash install.sh --claude
  ```
- Если нужно установить в другую папку:
  ```bash
  bash install.sh --dir /path/to/skills
  ```
- На Windows (Git Bash / WSL) `bash install.sh` работает аналогично, либо скопируй содержимое `skills/*` в `%USERPROFILE%\.agents\skills\`.

`install.sh` **не перезаписывает** существующие `.env`-файлы пользователя.

---

## Шаг 2. Настройка переменных окружения и плейсхолдеров (по желанию пользователя)

Все личные ключи, пароли, почты и ID голосов вынесены в шаблоны и плейсхолдеры:

1. **`flow2api` и `vids2api` скрипты (`skills/flow2api-media/scripts/`):**
   - Скопируй `f2a.env.example` → `f2a.env` и заполни своими значениями (`FLOW2API_API_KEY`, `FLOW2API_ADMIN_PASSWORD`, `FLOW2API_URL`).
   - Скопируй `vids.env.example` → `vids.env` и заполни (`VIDS2API_URL`, `VIDS2API_PUSH_TOKEN`).
   - Если у пользователя ещё не развёрнуты `flow2api` / `vids2api`, сначала помоги ему развернуть их через репозиторий [antigravity-video-kit](https://github.com/PavelDumbrao/antigravity-video-kit).
2. **Плейсхолдеры в текстах скиллов (адаптируй только под данные самого пользователя по его запросу):**
   - `<your-google-account@gmail.com>` / `<your-google-account>` — Google-аккаунт с подпиской Google AI Pro / Ultra.
   - `<YOUR_COLAB_GCP_PROJECT>` — ID GCP-проекта пользователя для удалённого MCP/REST Google Colab (если используется).
   - `<YOUR_ELEVENLABS_VOICE_ID>` — Voice ID голоса пользователя в ElevenLabs (для настройки ElevenLabs смотри [elevenlabs-agent-kit](https://github.com/PavelDumbrao/elevenlabs-agent-kit)).
   - `$HOME/Documents/AI-Assets/...` — локальная папка пользователя с каноническими фото/референсами (если снимается аватар).

---

## Шаг 3. Проверка после установки

Проверь, что на диске появились все 9 `SKILL.md`:
1. `antigravity-nano-banana-3/SKILL.md`
2. `flow2api-media/SKILL.md`
3. `google-media-mcp/SKILL.md`
4. `flow-avatar-reels/SKILL.md`
5. `omni-flash-video/SKILL.md`
6. `yescaptcha-api/SKILL.md`
7. `video-motion-transfer-prompts/SKILL.md`
8. `ffmpeg-video-postproduction/SKILL.md`
9. `colab-cli/SKILL.md`

Не меняй оригинальные тексты скиллов без просьбы пользователя; подставляй только его `.env` и идентификаторы.
