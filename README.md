# antigravity-skills — Боевые скиллы для Google Antigravity (без сокращений)

Открытая коллекция из **9 полных production-скиллов** для **Google Antigravity** (подходят также для Claude Code, Codex, Cursor, ZCode и OpenCode): генерация фото встроенным **Nano Banana 3**, работа с **Google Flow (`flow2api`)**, **Google Vids (`vids2api`)**, **Flow Music (`Lyria 4`)**, **Google Colab (CLI, MCP, REST API, GPU/4K upscale)**, промптинг **Omni 1.2 Flash**, **4K Reels**, V2V-стыки и перенос движений, **YesCaptcha** и монтаж **FFmpeg**.

> **Важно: скиллы выложены БЕЗ единого сокращения.**
> В каждом файле сохранены 100% оригинальных строк — все разделы **«Грабли / Уроки»**, баги с датами проверки, обходы ошибок API, скрипты, шаблоны промптов и чек-листы. Из репозитория убраны только личные ключи, пароли, почта и личный ID голоса (заменены на `.env.example` и понятные плейсхолдеры).

---

## Быстрая установка через своего ИИ-агента (1 минута)

Откройте Antigravity (или Claude Code / Codex / Cursor) и отправьте промпт:

```text
Склонируй репозиторий https://github.com/PavelDumbrao/antigravity-skills, прочитай AGENTS.md и установи мне все 9 скиллов без сокращений через install.sh. Если у меня ещё не настроены flow2api / vids2api, подскажи следующие шаги.
```

Или установите вручную из терминала:

```bash
git clone https://github.com/PavelDumbrao/antigravity-skills.git
cd antigravity-skills
bash install.sh          # установит в ~/.agents/skills/
# или с зеркалом для Claude Code:
bash install.sh --claude # установит в ~/.agents/skills/ и ~/.claude/skills/
```

---

## Что внутри (все 9 скиллов целиком)

| # | Скилл | Строк в `SKILL.md` | Доп. файлы в папке | Зачем нужен |
|---|---|---|---|---|
| 1 | [`antigravity-nano-banana-3`](skills/antigravity-nano-banana-3/SKILL.md) | 108 | `docs/benchmark-2026-12-09.md` | Генерация и правка картинок встроенным субагентом `image-generator` (`Nano Banana 3`): прозрачный RGBA PNG cutout, точный HEX, кириллица, пул при 429, fallback'и |
| 2 | [`flow2api-media`](skills/flow2api-media/SKILL.md) | 173 | `docs/reference.md`, `scripts/*`, `f2a.env.example`, `vids.env.example` | Работа с Google Flow (`flow2api`: Nano Banana, Omni 1.2 Flash, Veo 3.1, 4K upscale, V2V) и Google Vids (`vids2api`: 1080p, edit/v2v, extend, TTS), куки, туннели и диагностика |
| 3 | [`google-media-mcp`](skills/google-media-mcp/SKILL.md) | 108 | `docs/prompting-cheatsheet.md` (199L) | Единый MCP `google-media` (`flow2api` + `vids2api` + `flowmusic2api` / Lyria 4): JSON-шаблоны промптов, теги, таймауты, `data:` URI, авто-фолбек капчи, грабли V2V |
| 4 | [`flow-avatar-reels`](skills/flow-avatar-reels/SKILL.md) | 193 | `docs/end-to-end-60s-workflow.md` (130L), `scripts/native4k/*`, `scripts/*` | Полный конвейер 50–60 с 4K Reels (`2160×3840 @ 24 fps`): 3 канонических ракурса, нативный 4K-апскейл, ElevenLabs STS, бесшовные V2V-стыки, борьба с мерцанием Remotion 4K и сдвигом липсинка `-260 ms` |
| 5 | [`omni-flash-video`](skills/omni-flash-video/SKILL.md) | 170 | `references/prompt-guide.md` (205L), `references/research-2026-12-05/*`, `examples/*` | Промптинг и разбор `gemini-omni-1.2-flash`: порядок частей, таймкоды, правило речи N-2, роль референс-фото, звёздочка Gemini, 8 готовых примеров промптов и скриптов |
| 6 | [`video-motion-transfer-prompts`](skills/video-motion-transfer-prompts/SKILL.md) | 136 | `templates/motion-transfer-templates.md` (194L) | Универсальные шаблоны переноса движений и пластики с ролика-донора с заменой персонажа, локации и логотипа (`@ref1..N`, Wan 3.0, Seedance 2.0/2.5, HappyHorse) |
| 7 | [`yescaptcha-api`](skills/yescaptcha-api/SKILL.md) | 82 | `docs/reference.md`, `scripts/yescaptcha_client.py` | Интеграция YesCaptcha API (`reCAPTCHA v3/v2`, `Turnstile`, `Image OCR`) для авто-фолбека капчи в `flow2api` и софте |
| 8 | [`ffmpeg-video-postproduction`](skills/ffmpeg-video-postproduction/SKILL.md) | 131 | `references/recipes.md` (266L), `scripts/*`, `agents/openai.yaml` | Надёжный FFmpeg-постпродакшн: нормализация FPS/разрешения, склейки, громкость `-14 LUFS`, удаление брака, контакт-листы, детекторы чёрных и зависших кадров |
| 9 | [`colab-cli`](skills/colab-cli/SKILL.md) | 169 | `references/agent-channels.md` (106L), `references/remotion-cpu-render.md` (87L), `scripts/*` | Облачный GPU/рендер в Google Colab: Colab CLI (`run`, `new`, `exec`), удалённый Colab MCP, REST API, `agy` в Colab, 4K-апскейл видео (`SeedVR2`/`RelayVSR`/`ClearReality`), рендер Remotion и все лимиты CU |

---

## Что нужно подставить под себя после клонирования

В коде и документах вырезаны только приватные учётные данные автора:
1. В `skills/flow2api-media/scripts/`: скопируйте `f2a.env.example` → `f2a.env` и `vids.env.example` → `vids.env`, вписав свои локальные ключи/токены.
2. В тексте скиллов замените под свои задачи (или попросите агента сделать это в ваших локальных настройках):
   - `<your-google-account@gmail.com>` / `<your-google-account>` — ваша учётная запись Google AI Pro / Ultra;
   - `<YOUR_COLAB_GCP_PROJECT>` — ID вашего GCP-проекта (если подключаете удалённый MCP или REST API Google Colab);
   - `<YOUR_ELEVENLABS_VOICE_ID>` — ваш Voice ID в ElevenLabs.

---

## Связанные открытые наборы для учеников

- **[antigravity-video-kit](https://github.com/PavelDumbrao/antigravity-video-kit)** — пошаговый автоустановщик сервисов `Vids2API` и `Flow2API` на Windows, macOS и VPS + расширения Chrome.
- **[elevenlabs-agent-kit](https://github.com/PavelDumbrao/elevenlabs-agent-kit)** — настройка ElevenLabs (MCP OAuth, `eleven_v4`, STS, `scribe_v2`) для качественной русской озвучки.
- **[video-speech-repair-kit](https://github.com/PavelDumbrao/video-speech-repair-kit)** — автоматический аудит и точечный ремонт ударений/оговорок в ИИ-видео.
- **[cheap-ai-stack](https://github.com/PavelDumbrao/cheap-ai-stack)** — маршрутизация моделей и шлюзы для экономии бюджета.

---

## Лицензия

[MIT](LICENSE)
