# Gemini Omni Flash 1.2 — официальные материалы и площадки (на 05.12.2026)

Метки: [ОФ] официально Google; [НИ] несколько источников; [1И] один источник; [ПР] предположение.
Источники: G-API = https://aistudio.google.com/docs/omni (ai.google.dev/gemini-api/docs/omni делает 301 на него); G-CL = https://aistudio.google.com/docs/changelog; G-PR = https://aistudio.google.com/docs/pricing; G-VX = https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/omni-1-2-flash; G-DM = https://deepmind.google/models/gemini-omni/prompt-guide/; RW = https://runware.ai/docs/models/google-gemini-omni-flash-1-2/guides/prompting; MO = https://morphic.com/resources/how-to/gemini-omni-flash-1-2-guide; SG = https://www.segmind.com/models/gemini-omni-1.2-flash-text-to-video; KIE = https://docs.kie.ai/market/google/gemini-omni-flash-1-2; WS = https://wavespeed.ai/models/google/gemini-omni-1.2-flash/text-to-video/llms.txt; FAL = https://fal.ai/learn/tools/how-to-use-gemini-omni-flash-1-1 (про 1.1).

ВАЖНО: часть страницы G-API (раздел prompt guide после "Single scene") в выдаче WebFetch была обрезана/не дошла; про таймкоды, диалог и JSON в официальном API-гайде я прямых цитат не получил. Это пробел, не отсутствие правил.

## 0. Базовые факты 1.2
- id `gemini-omni-1.2-flash`, GA 05.11.2026; 1.1 с 03.12.2026 автоматически маршрутизируется на 1.2 по тарифу 1.2. [ОФ] G-CL, G-API
- Заявлено: лучше консистентность персонажа/объекта по до 6 референсам, цена видеовыхода -30%, лимиты платного тира x2. [ОФ] G-CL
- Google про 1.2: "более естественный диалог, чёткий lip sync, кондиционирование на нескольких говорящих" (пересказ через MO; прямой первоисточник не открыт). [1И] MO

## 1. JSON или текст
- Официальных структурированных (JSON) форматов промпта нет; все примеры Google — обычный текст. [ОФ] G-DM (JSON "not covered")
- Единственный JSON-аспект: Runware — при передаче таймкодов через JSON переводы строк слать как `\n`. Это про экранирование, не про схему промпта. [1И] RW
- Рекомендуется сначала естественный язык; параметр `video_config.task` (text_to_video/image_to_video/reference_to_video/edit/extend) — только запасной вариант, добавляет жёсткие ограничения. [ОФ] G-API
- Теги `<FIRST_FRAME>`, `<IMAGE_REF_0>` устарели; роль каждого входа описывать словами. [ОФ] G-API. (FAL для 1.1 ещё показывал `<IMAGE_REF_0>/<VIDEO_REF_0>` — устаревшая практика.)
- Омни требует менее прескриптивных промптов, чем Veo. [ОФ] G-DM

## 2. Порядок, таймкоды, multi-shot, камера
- Включать: сцену, движение камеры, свет, настроение. Для image-to-video — конкретное движение и камеру ("make it move" слабо). [ОФ] G-API
- Шесть слоёв: subject, action, setting, camera, lighting, audio + exclusions; пропущенный слой модель додумывает. [1И] RW
- По умолчанию модель сама режет на несколько планов; для одного плана писать "In a single continuous shot", "In a single unbroken scene", "No scene cuts". [ОФ] G-API
- Таймкоды: `[0-3s]`, по одному на строку, подряд до полной длительности; допускаются фразы "after three seconds". [1И] RW; `[0-3s]` как пример — [1И] SG. Диапазоны — «бюджеты», не покадровые монтажные точки. [1И] MO
- Multi-shot: писать "cut to ..." для каждого плана + таймкоды/метки; пример "at eight seconds, cut to the dock". [НИ] RW, MO (в официальных доках явного синтаксиса multi-shot не нашёл; Google лишь описывает последовательность камеры и "one continuous shot"/"oner" [ОФ] G-DM).
- Таймкоды в extend считаются от 0 с начала НОВОГО куска (cut "After 2s" на 10-с видео = 12 с общего). [ОФ] G-API (хвост)
- Камера, термины из Google: static, locked off, push in, dolly zoom, whip-pan, natural smartphone zoom, over-the-shoulder. [ОФ] G-DM
- Смена направления посреди промпта — слабое место. [1И] MO

## 3. Реплики, языки, речь
- Синтаксис: имя говорящего + цитата в двойных кавычках после "says to the camera"/"replies,"; пометка подачи ("quietly"). [ОФ] G-DM (пример), [1И] RW
- Закадровый голос: представить голос и написать, что человек в кадре не говорит. [1И] RW
- Не-английские языки: "не оценивались, могут работать, результат варьируется"; английский полностью поддержан. [ОФ] G-API (и MO). В 1.2 оценки не-английских не появилось. Русский нигде не тестирован (найдено только упоминание китайского акцента в одном тесте Atlas, 1И).
- Длина: Google лимит на слова не даёт. Сторонние: до ~20 слов на реплику для лучшего sync (Atlas/пересказ, 1И); Atlas тестировал 8 коротких реплик в 15 с (1И); Invideo (про 1.1): у одного говорящего sync рушится к концу, рабочий предел 6–7 с (1И, устарело для 1.2?).
- Многоговорящие: фиксировать у каждого визуальную и голосовую идентичность, короткие реплики по порядку, при перекрытии рта — возвращаться к 2-shot. [1И] Atlas (blog/tips/gemini-omni-1.2-flash-multi-speaker-dialogue; страница не открылась напрямую, данные из поисковой выдачи)
- Звук: описывать в промпте (иначе модель добавит музыку); тишину просить явно; один звук на бит; ambience "in the background". [НИ] MO, SG, RW. Аудио по умолчанию генерируется. [ОФ] G-API
- Голосовой edit и аудио-вход не поддерживаются. [ОФ] G-API, G-VX

## 4. Референсы, first/last frame
- Лимит G-API: до 6 изображений всего; до 3 на персонажа, до 2 персонажей. [ОФ] G-API. Vertex model card: до 10 изображений на промпт (макс 20 МБ inline/30 МБ GCS). [ОФ] G-VX — расхождение между поверхностями.
- Референс-видео (только reference-to-video): выход 11–15 с — 1 видео до 3 с; выход 3–10 с — до 3 видео по ≤3 с; звук референса игнорируется; multi-video reasoning не поддержан. [ОФ] G-API. Vertex: до 3 видео на промпт. [ОФ] G-VX
- First/last frame: два изображения, переход 3–10 с. [ОФ] G-API
- Консистентность лица: в 1.2 улучшена по до 6 референсам. [ОФ] G-CL. Совет: у каждого референса одна роль, описывать роль словами; для персонажа, появившегося только до последних 10 с, в extend — повторить в тексте или передать референсом. [1И/ОФ] MO, G-API
- Загрузка изображений некоторых узнаваемых людей и несовершеннолетних ограничена (EEA/CH/UK для малолетних). [ОФ] G-API
- kie.ai: image_urls до 6, character_ids до 2 (через их /omni/character/create); квота 7 слотов (изображение=1, видео=2). [1И] KIE

## 5. Запреты/негатив
- Поля negative prompt нет; писать в промпт "Do not do X"/"No music", "No dialogue", "No subtitles", "No on-screen text", "no cuts". [ОФ] G-API, [НИ] RW, FAL
- Не противоречить затребованным слоям. [1И] RW
- В edit: простые промпты; слишком описательные вызывают нежелательные правки; формула «одно предложение что менять + одно что сохранить». [ОФ] G-API (хвост) / [1И] FAL
- Текст на экране: короткие строки в кавычках, указать место, "every word spelled exactly, no other text"; нужен ≥720p. [1И] SG, RW

## 6. Параметры и пределы
- Длительность: целые секунды 3–15 (по умолчанию 10); >15 — ошибка; first/last frame и extend 3–10 с. [ОФ] G-API
- Разрешения: 360p, 720p (дефолт), 1080p и 4K — апскейл. [ОФ] G-API, G-CL
- Соотношения: 16:9 (дефолт), 9:16. [ОФ] G-API. kie.ai добавляет `auto` (оно же 16:9 без референса). [1И] KIE
- FPS: 24. [1И] SG
- Seed: в доках Google не описан (G-API: not documented). Segmind: seed есть (-1 = случайно). kie.ai: `seeds` 10000–99999. Runware: "no seed". Значит seed зависит от площадки. [НИ, расходятся]
- Аудио на входе: не поддерживается в API. [ОФ] G-API, G-VX (Vertex упоминает аудио-референсы только через allowlist по kie-блогу, 1И)
- Видео на входе: edit/upscale до 15 с; extend принимает любое, использует последние 10 с. Загрузка файлов — Files API. [ОФ] G-VX, G-API
- Edit: stateful через `previous_interaction_id` (видео до 15 с, `store=true` нужен); правки применяются ко всему клипу, включая смену аспекта. [ОФ] G-API / [1И] MO
- Extend: +3–10 с за ход (по умолч. 10), итого до 30 с; только в конец; диалог поддержан при extend СГЕНЕРИРОВАННОГО видео, для загруженного — нет. [ОФ] G-API. (DeepMind называет до 40 с, "10 second intervals" [ОФ] G-DM — расхождение; доверять API: 30 с.)
- Водяной знак: SynthID, невидимый; плюс C2PA Content Credentials. Видимого водяного знака в источниках нет. [ОФ] G-API, G-VX(C2PA)
- Не поддерживаются: system instructions, temperature/top_p, stop, negative prompt, structured output, caching, tuning, tools; Interactions API (не GenerateContent). Регион global. [ОФ] G-API, G-VX
- YouTube-видео как источник не поддерживаются; загруженное видео edit/extend недоступно в EEA/CH/UK. [ОФ] G-API
- Выход >4 МБ: `delivery: "uri"`, требует store=true. [ОФ] G-API
- Площадки: Runware `google:gemini@omni-flash-1.2`, поля positivePrompt/width/height/duration, без seed. [1И] RW. WaveSpeed: prompt, aspect_ratio, resolution, duration (3–15, дефолт 8). [1И] WS. kie.ai: см. выше (duration обязателен 3–15, 3–10 при frames; video edit без duration; prompt до 20 000 символов). [1И] KIE. fal: эндпоинт `google/gemini-omni-flash/v1.2/image-to-video` существует; схемы t2v/edit/ref v1.2 не открылись. [1И]

## 7. Брак и известные ограничения
- Google: быстрый спорт, быстрые смены сценария, сложная физика ещё дорабатываются. [1И пересказ Google] MO, kie-blog
- Фотореальные люди, актёрская игра, lip-sync слабее и чаще задевают safety-фильтры. [1И] SG
- Недосказанный текст на экране выдумывается; 1 из ~4 инструкций в плотном промпте может теряться. [1И] SG/MO
- Mid-clip смена направления — слабое место. [1И] MO
- Фильтры безопасности зависят от региона; изображения узнаваемых людей/малолетних ограничены. [ОФ] G-API
- Страница модели Vertex: «Known issues: нет» (ничего не перечислено), model card DeepMind (deepmind.google/models/model-cards/gemini-omni-flash/) мной не открыта.

## 8. Цены на 05.12.2026
- Google (Standard, видео-выход $12/1M токенов, звук не отдельно): 360p $0.023/с; 720p $0.07/с; 1080p $0.104/с; 4K $0.209/с. Вход текст/изобр./видео $1.50/1M. Free tier нет. [ОФ] G-PR (читалась страница; другие агрегаторы совпадают)
- WaveSpeed: 360p $0.023, 720p $0.07, 1080p $0.105, 4K $0.21 за с (≈ по Google). [1И] WS
- kie.ai: 4/9/10/22 кредита в с (360p/720p/1080p/4K) ≈ $0.02/$0.045/$0.05/$0.11 (страница zh-CN, конверсия кредита не подтверждена). [1И] https://kie.ai/zh-CN/gemini-omni-1-2-flash (из поисковой выдачи, не открывалась)
- Replicate 720p ≈ $0.105/с (агрегатор llmreference, 1И).
- fal: цена 1.2 не найдена; для 1.1: 360p $0.03, 720p $0.10, 1080p $0.15, 4K $0.30 за с, звук включён. [1И] FAL (1.1)
- Runware, Atlas Cloud (расходящиеся $0.112/$0.13 в с на 1.1-страницах), Comfy: цены 1.2 не подтверждены.

## Страницы, которые не открылись
- fal.ai/models/.../v1.2/image-to-video/llms.txt и text-to-video/llms.txt (домен не проверен)
- atlascloud.ai/blog/tips/gemini-omni-1.2-flash-multi-speaker-dialogue (домен не проверен; использована выдача поиска)
- runware.ai/docs/models/google-gemini-omni-flash-1-2 (сокет закрыт; схема только из guide)
- imagine.art guide (HTTP 410)
- aistudio.google.com/docs/omni.md.txt (сокет закрыт в первый раз; хвост открылся)
- Часть prompt guide в G-API обрезана выдачей; deepmind model card, blog.google анонс, Replicate, Comfy, kie.ai EN-страница не открывались.
