# Gemini Omni Flash 1.2: как писать промпты и ставить задачу

Дата: 05.12.2026. Основа:
- исследование трёх агентов (официальные Google и площадки; китайские источники; Reddit, X, рунет), 58 уникальных ссылок. Полные отчёты: `research-2026-12-05/`;
- наш гайд по Omni 1.1 от 05.11.2026 (`scapi-media-api/references/google-omni-prompting.md`, 10 агентов, ~40 платных клипов);
- наши запуски 1.2 через SCAPI 10–14.11.2026 (`scapi-media-api/SKILL.md`, раздел doc 90);
- тест трейлера «Гермес» 05.12.2026 (§10).

Главные официальные факты сверены вручную по https://ai.google.dev/gemini-api/docs/omni (страница от 05.12.2026) и https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/omni-1-2-flash.

Метки доверия: **[ОФ]** — документ Google; **[НИ]** — два и более независимых источника; **[ОИ]** — один источник; **[ПР]** — предположение; **[НАШ]** — наш платный прогон.

## Короткий вывод
1. **Обычный текст, не JSON.** Все примеры Google — проза. Structured output у модели нет. Сравнений, где JSON выигрывает, не найдено ни в одном языке. [ОФ] + [НИ]
2. **По умолчанию модель сама режет клип на несколько планов.** Нужен один план — пиши `In a single continuous shot, no scene cuts.` Нужны свои склейки — расписывай таймкодами `[0-3s] …` и `Hard cut.` [ОФ]
3. **15 с — потолок одного вызова** (3–15 с, шаг 1 с). Первый и последний кадр — только до 10 с. Продление по 3–10 с до 30 с — только в многоходовом API Google, через SCAPI недоступно. [ОФ]
4. **Роль каждой картинки пиши словами.** Теги `<FIRST_FRAME>`, `<IMAGE_REF_0>` Google прямо пометил как устаревшие. [ОФ]
5. **Русский официально не оценён** («English is fully supported, other languages have not been evaluated»). На практике работает (наши ~45 клипов), но каждую реплику проверять на слух. [ОФ] + [НАШ]
6. **Запреты — текстом** (`No music. No subtitles.`). Поля negative prompt нет. [ОФ]
7. **В плотном промпте теряется примерно 1 инструкция из 4.** Меньше пунктов — выше точность. [НИ]
8. **Видимого водяного знака у модели нет**, только невидимый SynthID и C2PA. [ОФ] Но у SCAPI в части роликов стоит видимая звёздочка Gemini справа внизу. [НАШ]

## 1. Формат промпта: текст или JSON
- Google: режим (текст → видео, фото → видео, по референсам, правка, продление) модель выводит из обычного текста. Параметр `task` — только запасной вариант. [ОФ] https://ai.google.dev/gemini-api/docs/omni
- Structured output, system instructions, temperature, top_p, negative prompt не поддерживаются. [ОФ] https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/omni-1-2-flash
- JSON внутри промпта — тот же текст, выигрыша нет. [ОИ] https://evolink.ai/blog/json-vs-text-prompts-ai-video
- Удачный 15-секундный ролик на Reddit написан прозой: блоки `0:00-0:03 | НАЗВАНИЕ` с подпунктами Camera / Lighting / Performance / Sound. [ОИ] https://www.reddit.com/r/GoogleFlow/comments/1xvm5z2/google_omni_12_flash_single_prompt_15_seconds_60
- Китайский шаблон «ключ: значение» (`主体：… 场景：… 镜头：… 约束：…`) — не JSON, рекламная статья без замеров. [ОИ] https://cloud.baidu.com/article/9960920
- Omni нужно меньше предписаний, чем Veo («write less»). [ОФ] https://deepmind.google/models/gemini-omni/prompt-guide/
- **Наш вывод:** проза, 60–120 слов на простой клип, до ~350 слов на многоплановый 15 с. Наш JSON-формат для MAGI-2 сюда не переносить. [ПР]

## 2. Порядок частей промпта
**Простой клип (один план):** [НИ] Morphic, Runware + наш шаблон 1.1
1. План и непрерывность: `In a single continuous shot, no scene cuts.`
2. Формат и камера: `Vertical 9:16.`, тип плана, движение или `The camera remains static.`
3. Роль картинки: `Use the image as the first frame.` или `Use the image only as a reference for his face and identity; do not show the photo itself.`
4. Действие и мимика конкретными глаголами. По фото описывай только движение, не пересказывай лицо, одежду и фон. [ОФ]
5. Реплика: `He says in Russian: …`
6. Звук отдельным предложением: `Sound: …`
7. Запреты: `No music. No subtitles, no captions, no on-screen text, no logos.`

**Многоплановый ролик до 15 с:** [НИ] + [НАШ]
1. Одна-две строки общего: жанр, формат, длительность, количество планов, стиль и свет на весь ролик.
2. Роль референса и якорь героя (общими словами: `the man`), голос героя один на все планы.
3. Таймлайн: каждый план с новой строки, `[2-6s] Hard cut. Shot 2. …`; последний отрезок заканчивается ровно на длительности.
4. Внутри плана: крупность → что в кадре → одно действие → реплика → движение камеры.
5. Последняя строка — звук, текст на экране и запреты на весь ролик.

## 3. Таймкоды, склейки, камера
- Таймкоды `[0-3s] A person is walking` описаны Google; точного синтаксиса не нужно, работает и обычная речь (`after three seconds`). [ОФ]
- Таймкод — это бюджет, а не монтажная точка. Склейки съезжают. [НИ] https://morphic.com/resources/how-to/gemini-omni-flash-1-2-guide, https://runware.ai/docs/models/google-gemini-omni-flash-1-2/guides/prompting
- Склейку называть словами: `cut to …`, `at eight seconds, cut to the dock`. [НИ] Runware, Morphic
- Привязка к событию точнее, чем к секунде: `When she sets the cup down, the camera pulls back`. [ОИ] Morphic
- Тест 6 планов за 15 с (YouTube 欣欣): модель выполнила большинство пунктов, но пропустила 2 из 6 деталей, склейку поставила на 10-й секунде. [ОИ] https://www.youtube.com/watch?v=7RtesmULbLY
- Сложное действие (драка) лучше 3 отдельными генерациями и склейкой в монтаже. [ОИ] https://habr.com/en/companies/study_ai/articles/1108742
- Словарь камеры Google: `static`, `locked off`, `push in`, `punch in`, `dolly zoom`, `whip-pan`, `natural smartphone zoom`, `webcam style`, `oner`. [ОФ] DeepMind prompt guide
- Смена направления движения посреди плана, быстрый спорт, сложная физика — официальные слабые места. [ОФ]
- Не писать `Every 2s cut to …` в говорящей голове — это создаёт лишние склейки. [НИ] (гайд 1.1)

## 4. Реплики и русская речь
- **Синтаксис.** Google Cloud: говорящий, `says`, двоеточие, реплика без кавычек (кавычки модель может принять за текст в кадре). DeepMind в примерах ставит кавычки. LUVI советует без кавычек, остальные площадки — с кавычками. [ОФ] + [НИ]. Наш стандарт с 05.11: `He says in Russian: …` без кавычек — слово в слово в 9 из 9 клипов и 5 из 5 на 1.2. [НАШ]
- **Язык называть явно** (`in Russian`), реплику писать сразу по-русски. Голос описывать словами: тембр, темп, эмоция. [ОИ] Habr + [НАШ]
- **Правило Павла (05.12.2026, обязательно): речь заканчивается за 2 с до конца ролика** — 10 с → к 8-й секунде, 15 с → к 13-й. Окна реплик до N−2 и отдельная строка `[N-2 – N s] Silence: he has finished speaking, no words, only room tone.` Причина: 2 из 2 тестов трейлера — последнее слово обрезано концом клипа; мягкое `finish by 14 seconds` не сработало. [НАШ]
- **Объём.** ≈2,2 слова/с окна: 10 с (`[2-8s]`) → 12–14 слов; 15 с (до 13 с) → до ~25 слов. Старый норматив 16–18 слов в `[2-9.5s]` (06.11) заменён этим правилом. Короткая реплика (<7 с) — модель добивает повтором хвоста; ставь окно речи и тишину в конце. [НАШ]
- **Повторы слов** — известный баг 1.2, ответ Google: перегенерировать или задать темп речи. [ОИ] https://discuss.ai.google.dev/t/gemini-omni-1-2-flash-generates-repeated-and-duplicated-words-in-video-voiceovers/204773
- **Липсинк на нескольких планах уплывает со 2-го плана** (комментарий с Reddit в пересказе goenhance). [ОИ] https://www.goenhance.ai/blog/seedance-2-vs-gemini-omni-flash
- **Закадровый голос:** отдельного режима нет. Пиши `Off-screen, the same man's voice says: …` и что в кадре никто не говорит. [ОИ] Runware
- **Ударения.** Ни одного внешнего приёма не найдено ни в одном языке. Мы ставим U+0301 только внутри реплики (по опыту MAGI-2). Результат на Omni см. §10. [ПР]
- **Голос свой** не задать: аудио на входе нет. [ОФ] Голос Павла — только после генерации через speech-to-speech ElevenLabs (`scapi-media-api`, раздел «Аватар Павла»).
- Чтобы фраза не обрывалась: `He finishes the phrase before the clip ends.` [ОФ] (пример DeepMind `No voice cuts at the end.`)

## 5. Референсы лица, первый и последний кадр
- **Лимиты расходятся по поверхностям.** Gemini API: до 6 картинок, до 3 на персонажа, до 2 персонажей. Vertex: до 10 картинок и 3 видео. Приложение Gemini: 5 картинок и 1 видео. [ОФ]
- **У SCAPI doc 90 — максимум 1 картинка** (`media` 0–1). Больше — ошибка `omni 的 media 数量必须为 0～1`. Несколько фото лица — kie.ai (`image_urls` до 6) или WaveSpeed `reference-to-video`. [НАШ] + [ОИ] https://docs.kie.ai/market/google/gemini-omni-flash-1-2
- **Роли словами:** `Use this image as the starting frame.` / `Use the given image(s) as references for video generation. The images should not be used as literal initial frames.` [ОФ]
- **Фото только как лицо:** `Use the image only as a reference for his face and identity; do not show the photo itself.` Голое фото всё равно мелькает в первые 0,5–1,5 с в части клипов. [НАШ]
- Консистентность лица по референсам в 1.2 заявлена лучше, чем в 1.1. [ОФ] https://aistudio.google.com/docs/changelog
- Первый + последний кадр: только 3–10 с, при большем — ошибка. Описывать переход, а не сами кадры. [ОФ] + [ОИ] Masonry
- Видео-референс: до 3 с; для выхода 11–15 с — только 1 видео. Звук референса игнорируется. [ОФ]
- Разворот к камере со спины с одним фото лица даёт чужое лицо; с 5 фото лица — узнаваемо (проверено на doc 72, 07.11). [НАШ]
- Имена реальных людей в промпте — блокировка; узнаваемые лица на фото могут отклоняться. [ОФ] + [ОИ]

## 6. Запреты
- Поля нет, пиши в тексте: `No music.`, `No dialogue.`, `No subtitles, no captions, no on-screen text.`, `Do not do X`. [ОФ]
- Без запрета модель сама добавит музыку. [НИ]
- Не противоречь нужному слою: если в кадре нужна надпись, не пиши общий `no on-screen text`, а перечисли единственные разрешённые надписи. [ОИ] Runware + [ПР]
- Фильтры в 1.2 жёстче, чем в 1.1 (жалобы в Flow). [НИ] https://www.reddit.com/r/GoogleFlow/comments/1xpjrco/omni_12_tightened_the_screws_on_the_nanny_filters

## 7. Текст в кадре
- Google: модель рисует заказанный текст правильно и читаемо; надписи на фоне лучше определить заранее, иначе выдумает. [ОФ]
- Писать текст в кавычках или после `says:` (`a street sign that says: "…"`), указать место, `every word spelled exactly, no other text`; нужно ≥720p. [ОФ] + [ОИ] Segmind
- Кириллица на 1.1 выдумывалась; на 1.2 результат см. §10. [НИ] (1.1) + [НАШ]

## 8. Параметры и пределы
| Что | Официально Google | SCAPI `video_omni_flash_1.2` (doc 90) |
|---|---|---|
| Длительность | 3–15 с, шаг 1, по умолчанию 10 | `duration` строкой `"1"`–`"15"`, по умолчанию 10 |
| Разрешение | 360p, 720p нативно; 1080p и 4K — апскейл | `resolution` только `"720"` или `"1080"` (без `p`); любое другое значение молча даёт 720p |
| Формат | 16:9 (по умолчанию), 9:16 | `ratio` `"1"` = 16:9, `"2"` = 9:16 |
| Кадры | 24 fps | 24 fps, H.264 + AAC |
| Картинки | до 6 (API) / 10 (Vertex) | `media` 0–1 PNG/JPG/WebP |
| Видео на входе | правка до 15 с, продление до 30 с | `videos` привязано, но падает (14.11) |
| Seed | не описан | нет |
| Аудио на входе | нет | нет |
| Водяной знак | SynthID + C2PA, невидимый | видимая звёздочка Gemini в части клипов |
| Цена | $0.07/с 720p, $0.104/с 1080p | ¥0,2/с = 20 points/с в любом разрешении |

Источники: [ОФ] https://ai.google.dev/gemini-api/docs/omni, https://aistudio.google.com/docs/pricing; SCAPI — [НАШ] 10–14.11.2026.

**Цены на 05.12.2026 (1080p, 15 с):** SCAPI ¥3 [НАШ]; LconAI `omni_1_2_flash-15s` ¥2, разрешение не проверено [НАШ, каталог]; kie.ai ≈10 кредитов/с ≈ $0,75 [ОИ]; WaveSpeed $1,58 [ОИ]; Google API $1,56 [ОФ]. Flow: 720p 3 кредита/с до 10 с, дальше 6/с [НИ] https://www.vp-land.com/stories/google-releases-gemini-omni-1-2-flash-in-flow-with-15-second-shots-and-per-second-pricing

## 9. Типичный брак и починка
| Брак | Причина | Починка | Доверие |
|---|---|---|---|
| Модель сама нарезала планы | поведение по умолчанию | `In a single continuous shot, no scene cuts.` | [ОФ] |
| Музыка, которую не просили | звук не описан | строка `Sound: … No music.` | [НИ] |
| Пропущена деталь плана | плотный промпт, ~1 из 4 теряется | меньше пунктов, важное — первым | [НИ] |
| Повтор слов в речи | баг 1.2 | перегенерация, `He speaks briskly`, окно речи | [ОИ] + [НАШ] |
| Реплика сжата или обрезана | реплика длиннее окна, нет тишины в хвосте | речь до N−2 с + строка тишины; ≈2,2 слова/с | [НАШ] + правило Павла 05.12 |
| Губы плывут на 2-м и следующих планах | многоплановая речь | говорящие планы короче, ключевой план первым | [ОИ] |
| Речь съезжает с плана на план, фраза выпадает, хвост обрезан | речь — одна дорожка на весь клип | речь в одном плане, остальное голосом в монтаже | [НАШ] 2 из 2 |
| Голое фото в первые 0,5–1,5 с | роль фото | `reference only … do not show the photo`, первый план без героя | [НАШ] |
| Субтитры из реплики | кавычки или нет запрета | реплика без кавычек, `No subtitles, no captions` | [НИ] |
| Кривая кириллица в надписях | текст в кадре | короткие надписи, проверять кадрами; финальную карточку делать в монтаже | [НИ] + [НАШ] |
| Звёздочка Gemini справа внизу | SCAPI | перегенерация или кроп; угол проверять в каждом клипе | [НАШ] |
| Ролик 15 с пришёл 16:9 при `ratio "2"` | SCAPI (1 случай из 2) | сразу `ffprobe`, при ошибке перезапуск | [НАШ] |
| Задачи висят в `status 0` 60+ мин | очередь SCAPI | ждать не дольше 8–10 мин, резерв по `scapi-media-api` | [НАШ] |
| Блокировка промпта | фильтры, имена людей | убрать имена и логотипы, описать внешность | [ОФ] + [ОИ] |

## 10. Наш тест: трейлер «Гермес» 05.12.2026 [НАШ]
Промпт целиком: `examples/hermes_trailer_15s.txt` (проза, 2 334 знака, 5 планов `[a-bs] Hard cut. Shot N.`, 3 реплики, 11 знаков U+0301). SCAPI, 1080, 9:16, 15 с, одно фото как «только лицо», ¥3, одна попытка.

| Что проверяли | Итог |
|---|---|
| Формат | 1080×1920, 15,04 с, 24 fps, AAC 48 кГц |
| Склейки | точно 2,0 / 6,0 / 8,5 / 11,5 с; 5 планов из 5 |
| Лицо | узнаваемо, одинаково в 3 планах; голого фото нет (первый план без героя) |
| Объекты | сфера, панели почта / график / чек-лист — иконками, без выдуманного текста |
| Кириллица | «15 ДЕКАБРЯ / 19:00» и «ГЕРМЕС» без ошибок (на 1.1 кириллица выдумывалась) |
| Речь (Vibi scribe_v2) | 19 из 20 слов; «спит» смазано («Он низ не») |
| Ударения, липсинк (Gemini 4 Neon) | замечаний нет, «Герме́с» верно |
| Конец | «вместе» обрезано концом клипа (7 слов на 3,5 с — много) |
| Звёздочка Gemini | нет |

Выводы для промптов:
- Таймкоды `[a-bs] Hard cut. Shot N.` на 1.2 у SCAPI держатся до кадра. Это сильнее, чем пишут сторонние гайды («бюджет, а не точка»). Один ролик — проверять дальше.
- Короткую надпись по-русски в кадре 1.2 рисует правильно, если она перечислена как единственно разрешённая.
- Односложные слова на стыке фраз смазываются. Последний план с речью давать с запасом 1 с тишины.
- Знак U+0301 в репликах не помешал ни речи, ни надписям.

**Второй дубль** (`examples/hermes_trailer_15s_v2.txt`, ¥3). Склейки 1,5 / 5,5 / 7,5 / 10,5 с точно. «ГЕРМЕС» целиком над головой, но лицо в плане 4 мелкое. Gemini 4 Neon: FAIL:
- выпала фраза «Не забыва́ет»;
- реплика плана 4 началась на плане 3;
- «вместе» обрезано, хотя было указано «закончить к 14 с»;
- выдуманный текст на экране в плане 1.

Итог 2 из 2: **видеоряд по таймкодам точный, речь — нет.** Модель ведёт речь сплошной дорожкой до конца клипа, а окна речи по планам и указания `finish by N s` не держит. Для многоплановых роликов с репликами: речь в одном плане или голос отдельно в монтаже. [НАШ, 2 ролика]

**Третий и четвёртый прогоны (05.12.2026, цельный ролик) [НАШ]:**
- Две реплики в планах 2 и 4 с явным «he speaks only in shot 2 and shot 4» и закрытым ртом в немом плане 3 легли точно по планам; последнее слово к 12,98 с при окне до 13 с. 1 из 1.
- Один план, где реплика короче окна речи (кончилась на 9,1 с при окне до 13 с): модель досказала выдуманные слова и неверную дату. Окно речи надо подгонять под длину текста (≈2,2 слова/с), а после него писать немую строку.

## 11. Чего не нашли
- Сравнений JSON и текста с цифрами.
- Приёмов для ударений и тонов (ни в одном языке).
- Подтверждения видимой звёздочки именно для 1.2 по поверхностям: сторонние обзоры пишут о ней в бесплатных Vids/Flow и приложении Gemini. [ОИ] https://erasio.io/blog/remove-google-omni-video-watermark
- Сравнения Omni 1.2 с MAGI-2.
- Не открылись: Zhihu (капча), Bilibili (только листинг), Xiaohongshu, woshipm, часть Reddit, X (кроме @GoogleAI).

## 12. Источники
Официальные:
- https://ai.google.dev/gemini-api/docs/omni (= https://aistudio.google.com/docs/omni) — prompt guide, теги устарели, языки, SynthID, продление, лимиты
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/omni-1-2-flash — 3–15 с, 360p–4K, до 10 картинок и 3 видео
- https://aistudio.google.com/docs/changelog — GA 1.2, авто-переход 1.1 → 1.2 с 03.12.2026
- https://aistudio.google.com/docs/pricing — цены
- https://deepmind.google/models/gemini-omni/prompt-guide/ — «write less», словарь камеры, кавычки в примерах
- https://cloud.google.com/blog/products/ai-machine-learning/gemini-omni-1-2-flash-generally-available
- https://discuss.ai.google.dev/t/gemini-omni-1-2-flash-generates-repeated-and-duplicated-words-in-video-voiceovers/204773

Площадки и блоги:
- https://runware.ai/docs/models/google-gemini-omni-flash-1-2/guides/prompting
- https://morphic.com/resources/how-to/gemini-omni-flash-1-2-guide (и /zh/)
- https://docs.kie.ai/market/google/gemini-omni-flash-1-2
- https://wavespeed.ai/models/google/gemini-omni-1.2-flash/text-to-video
- https://www.segmind.com/models/gemini-omni-1.2-flash-text-to-video
- https://www.atlascloud.ai/blog/tips/gemini-omni-1.2-flash-multi-speaker-dialogue
- https://masonry.so/models/gemini-omni-flash-1-2, https://fliki.ai/models/video/gemini-omni-flash-1-2
- https://www.datacamp.com/blog/gemini-omni-1-2-flash
- https://evolink.ai/blog/json-vs-text-prompts-ai-video
- https://www.luvicreator.com/blog/guides/how-to-prompt-gemini-omni
- https://www.goenhance.ai/blog/seedance-2-vs-gemini-omni-flash
- https://www.vp-land.com/stories/google-releases-gemini-omni-1-2-flash-in-flow-with-15-second-shots-and-per-second-pricing
- https://erasio.io/blog/remove-google-omni-video-watermark

Китайские:
- https://cloud.baidu.com/article/9960920, https://docs.laozhang.ai/api-capabilities/gemini-omni-video-generation, https://ttapi.io/zh/blog/gemini-omni-1-2-vs-1-1-flash, https://useapi.net/docs/articles/gemini-omni-1-2-flash-api-zh, https://toapis.com/zh/blog/gemini-omni-1-2-flash-api-guide, https://post.m.smzdm.com/p/arz6z36z, https://www.zhihu.com/question/2102068483722843549/answer/2102437932267214049
- YouTube (тайваньские каналы): https://www.youtube.com/watch?v=7RtesmULbLY, https://www.youtube.com/watch?v=jtyfflboFOA

Reddit и рунет:
- https://www.reddit.com/r/GoogleFlow/comments/1xvm5z2/google_omni_12_flash_single_prompt_15_seconds_60
- https://www.reddit.com/r/GoogleFlow/comments/1xpjrco/omni_12_tightened_the_screws_on_the_nanny_filters
- https://www.reddit.com/r/aivideos/comments/1ticd2u/gemini_omni_flash_vs_seedance_20_sidebyside_not
- https://habr.com/en/companies/study_ai/articles/1108742
- https://dtf.ru/howto/5403554-gemini-omni-flash-kak-ispolzovat
- https://vc.ru/ai/2995122-gemini-omni-ot-google-videoredaktor-s-upravleniem-tekstom
