# Gemini Omni Flash 1.2 (gemini-omni-1.2-flash): опыт пользователей, Reddit / X / RU (на 05.12.2026)

Метки: ОФИЦИАЛЬНО (Google docs/blog) / НЕСКОЛЬКО ИСТОЧНИКОВ / ОДИН ИСТОЧНИК / ПРЕДПОЛОЖЕНИЕ.
Многие "гайды" ниже - сайты-перепродавцы доступа (Morphic, Runware, Atlas, Mitte и т.п.): у них коммерческий интерес, свои тесты они обычно не показывают.

## Короткий вывод
- JSON-промптов в доказанном виде под 1.2 не нашлось. Официальный гайд и большинство авторов советуют прозу (короткий "бриф кадра"). В Vertex "Structured output: Not supported" (это про формат ответа, не про промпт).
- Самое ценное: официальный гайд AI Studio + русский разбор на Habr (русская речь работает) + структурированные таймкод-промпты (Reddit 15 с, Fliki, Morphic, Runware).
- Русская речь: Google пишет "EN полностью, остальные не оценивались". На практике Habr-автор получил "идеальную" русскую речь и липсинк, но из 6 попыток.
- Видимый знак-искра: по данным сторонних сайтов есть в Gemini app/Flow в правом нижнем углу; в API/AI Studio не подтверждено. Официально у Google - только SynthID (невидимый) + C2PA.
- Цены: API $0.07/с (720p). Flow: 1.2 вдвое дороже 1.1 по кредитам (30 vs 15 за 10 с).

## 1. JSON против обычного текста
- Официальный гайд: проза, "описание сцены, камера, свет, настроение". JSON не упомянут. ОФИЦИАЛЬНО. https://aistudio.google.com/docs/omni
- Блог ocdevel (сверял с докой 13.11): "пиши прозой, не тегами и JSON". ОДИН ИСТОЧНИК. https://ocdevel.com/blog/20250626-prompt-generator
- Evolink: измеримого выигрыша JSON над текстом нет; JSON внутри prompt - всё равно текст; советуют хранить структуру у себя и рендерить в прозу. ОДИН ИСТОЧНИК (нейтральный). https://evolink.ai/blog/json-vs-text-prompts-ai-video
- Atlas Cloud для 1.1: "5 частей" (Subject/Motion/Camera/Style/Audio) и JSON-схема запроса к API (это тело запроса, не промпт). 1.1, не 1.2. ОДИН ИСТОЧНИК. https://www.atlascloud.ai/blog/tips/gemini-omni-flash-1.1-image-to-video
- Reddit-пост r/GoogleFlow с 15-секундным рекламным роликом: промпт структурирован заголовками (0:00-0:03 | НАЗВАНИЕ, Camera / Lighting / Performance / Sound), это проза с разметкой, не JSON. Результат получен с 1-го раза (по словам автора). ОДИН ИСТОЧНИК. https://www.reddit.com/r/GoogleFlow/comments/1xvm5z2/google_omni_12_flash_single_prompt_15_seconds_60
- ПРЕДПОЛОЖЕНИЕ: JSON не вреден, но и не нужен; разметка "блоки + таймкоды" работает как проза.

## 2. Порядок частей, таймкоды, планы, камера
- По умолчанию модель сама режет на несколько планов. Для одного плана: "In a single continuous shot", "No scene cuts". ОФИЦИАЛЬНО + НЕСКОЛЬКО ИСТОЧНИКОВ (Google docs, Runware, Morphic, Habr, Japan note.com). https://aistudio.google.com/docs/omni
- Порядок брифа (Morphic): субъект+действие, сцена, камера+свет, аудио, структура. НЕСКОЛЬКО ИСТОЧНИКОВ. https://morphic.com/resources/how-to/gemini-omni-flash-1-2-guide
- Mitte: действия по порядку, затем камера, затем свет/настроение; реплики и надписи в кавычках. ОДИН ИСТОЧНИК. https://mitte.ai/node/gemini-omni-flash-1-2
- Таймкоды в скобках `[0-5s] ... [5-10s] ... [10-15s]`, каждый диапазон с новой строки, последний заканчивается ровно на длительности. Morphic + Runware. Morphic: "диапазоны - бюджеты, не покадровая точность". НЕСКОЛЬКО ИСТОЧНИКОВ. https://runware.ai/docs/models/google-gemini-omni-flash-1-2/guides/prompting
- Склейки по таймкодам: Fliki-шаблон пишет "Cuts happen only at the timecodes listed" + "Faces, hair, wardrobe... identical across every shot". ОДИН ИСТОЧНИК. https://fliki.ai/models/video/gemini-omni-flash-1-2
- Событийные триггеры точнее таймингов: "When she sets the cup down, the camera pulls back". ОДИН ИСТОЧНИК (Morphic).
- 15-секундный пятиплановый рекламный промпт (Reddit): на каждый блок камера, свет, действие, звук, переход (туман как "склейка-переход") и итоговая строка слогана "exact campaign line". ОДИН ИСТОЧНИК (ссылка выше).
- Habr: сложные сцены (драка) лучше как 3 отдельных генерации со своим стартовым кадром + склейка в монтаже, чем один длинный промпт. ОДИН ИСТОЧНИК. https://habr.com/en/companies/study_ai/articles/1108742
- Шаблон Habr: заголовок (длительность + "одним непрерывным планом") -> роли референсов -> блоки по таймкодам -> свет и звук -> негативные ограничения. ОДИН ИСТОЧНИК.
- Камера: ракурс промптом "hit-or-miss", неудачная смена ракурса искажает геометрию сцены (invideo FAQ, про 1.1/Omni в целом). ОДИН ИСТОЧНИК. https://invideo.io/faq/veo-31-vs-omni-flash-for-ai-video-whats-the-difference
- SunoMV: в первой строке указывать длительность и формат, иначе модель берёт 10 с. Совпадает с докой API (по умолчанию 10 с; duration в response_format перекрывает текст). ОФИЦИАЛЬНО (дефолт) + ОДИН ИСТОЧНИК.
- Дробление по "ритму": 1.2 держит одну сквозную линию лучше, чем резкие смены сюжета (Google сам называет "rapid script changes" слабым местом). ОФИЦИАЛЬНО. https://blog.google/innovation-and-ai/technology/developers-tools/introducing-gemini-omni-1-2-flash

## 3. Реплики: русская речь, акцент, закадровый голос, субтитры
- Официально: "English fully supported, other languages not evaluated, results may vary". ОФИЦИАЛЬНО. https://aistudio.google.com/docs/omni
- Habr (study_ai), русская речь: реплику цитировать дословно, указать язык; описать голос ("естественный женский голос, разговорный темп"); попросить паузу между фразами и точную синхронизацию губ; речь, глоток и смену ракурса разнести по разным временным окнам; тише фон на реплике. Автор: русская речь "особенно удалась", идеальный липсинк на крупном плане. 1.2. ОДИН ИСТОЧНИК. https://habr.com/en/companies/study_ai/articles/1108742
- Habr/vc.ru: вставлять готовый текст реплики, чтобы не было смысловых галлюцинаций (vc.ru про Omni в целом). ОДИН ИСТОЧНИК. https://vc.ru/ai/2995122-gemini-omni-ot-google-videoredaktor-s-upravleniem-tekstom
- DTF (Umnik AI): реплика короткая, в кавычках, с указанием, кто говорит; в запросе на правку нет длительности. ОДИН ИСТОЧНИК (рекламный гайд). https://dtf.ru/howto/5403554-gemini-omni-flash-kak-ispolzovat
- Runware: говорящего назвать, реплику цитировать после "says to the camera"; под длину клипа; фон - "in the background". Закадровый голос: назвать роль голоса, процитировать, добавить "on-screen person does not speak". ОДИН ИСТОЧНИК. https://runware.ai/docs/models/google-gemini-omni-flash-1-2/guides/prompting
- LUVI (про 1.1): речь без кавычек после двоеточия, кавычки оставлять для слов, которые должны появиться в кадре, иначе риск "нарисовать" реплику как титр. Противоречит Runware/Mitte (кавычки). ПРЕДПОЛОЖЕНИЕ, что в 1.2 безопаснее проверить на коротком черновике. https://www.luvicreator.com/blog/guides/how-to-prompt-gemini-omni
- Избежать субтитров: писать "No subtitles", "No on-screen text", "no captions". Runware (прямо), Fliki-шаблон ("No on-screen captions, subtitles, lower thirds, logos, or watermarks"), Atlas ("No extra speech, subtitles, music, or visible brands"). НЕСКОЛЬКО ИСТОЧНИКОВ. https://www.atlascloud.ai/blog/tips/gemini-omni-1.2-flash-multi-speaker-dialogue
- Тишину надо просить явно, иначе придумает музыку: "No music, just room tone" (Morphic). Google: "No dialogue / No extra sound effects". НЕСКОЛЬКО ИСТОЧНИКОВ.
- Надписи в кадре: английский стабилен, другие письменности "неровно" (Morphic). ОДИН ИСТОЧНИК. ПРЕДПОЛОЖЕНИЕ для кириллицы: проверять каждый кадр.
- Акценты/ударения: найдено ничего конкретного по русским ударениям. Не нашёл рабочего приёма. ПУСТО.
- Брак речи: повторы слов ("Gold ear, earbuds", "Our, our evening") на форуме Google AI Developers, часть клипов чистая при повторе; ответ Google: temperature и voice editing не поддерживаются, помогает регенерация и чёткие указания по темпу, проверять STT. ОДИН ИСТОЧНИК (форум, ответ Google). https://discuss.ai.google.dev/t/gemini-omni-1-2-flash-generates-repeated-and-duplicated-words-in-video-voiceovers/204773
- Редактирование речи в готовом видео ограничено Google ("restricting this capability"). ОФИЦИАЛЬНО. https://deepmind.google/models/model-cards/gemini-omni-1-2-flash
- Reddit-комментарий (через goenhance): 4-плановая говорящая голова - липсинк уплывает ко 2-му плану, к 4-му каша; Seedance держит лучше. ОДИН ИСТОЧНИК, не бенчмарк. https://www.goenhance.ai/blog/seedance-2-vs-gemini-omni-flash
- invideo (скорее про 1.1): липсинк одного спикера деградирует после 6-7 с. ОДИН ИСТОЧНИК.
- Мульти-спикер: у Google в блоге пример с 4 референсами лица/рта/голоса на 1 с; "audio references gated behind allowlisting" в Vertex. ОФИЦИАЛЬНО. https://cloud.google.com/blog/products/ai-machine-learning/gemini-omni-1-2-flash-generally-available

## 4. Лицо по референсам, первый/последний кадр, консистентность
- До 6 референс-картинок: до 3 на персонажа, до 2 персонажей. Видео-референс до 3 с: только внешность, звук игнорируется; для 11-15 с один видео-референс, для 3-10 с до трёх; видео-референсы только для новой генерации. ОФИЦИАЛЬНО (AI Studio). В Vertex в доке 10 картинок, 3 видео. ОФИЦИАЛЬНО (расхождение между поверхностями).
- Теги `<FIRST_FRAME>`, `@Image1` и т.п. устарели; роли пишутся обычным языком по порядку входов: "use the first image as the opening frame". ОФИЦИАЛЬНО + Morphic. Внимание: Mitte/Layer/Habr используют @Image1 - это зависит от интерфейса. https://morphic.com/resources/how-to/gemini-omni-flash-1-2-guide
- Каждому референсу одну роль; не пересказывать то, что уже на картинке ("keep her face and hair"). НЕСКОЛЬКО ИСТОЧНИКОВ (Runware, Habr, Morphic). 
- Habr: "Оживи изображение как точный первый кадр"; не переописывать внешность поверх готового кадра, писать только что происходит дальше. ОДИН ИСТОЧНИК.
- Один видео-референс держит лицо лучше нескольких (Runware). ОДИН ИСТОЧНИК.
- Референс - не обязательно первый кадр; "sketch" может быть прочитан как кадр - говорить "guide, not frame" (Morphic). Официальный пример: "using the drawing only as a guide... do not show the drawing". ОФИЦИАЛЬНО.
- Первый+последний кадр: 2 картинки + описание перехода; длительность 3-10 с (не 15). ОФИЦИАЛЬНО. Mitte: для "раскрытия" коробка закрыта -> открыта, держать 10 с.
- Приём Cadabra: персонажи сначала картинками (Nano Banana 2.1), прикладывать к каждому плану, роль в первой строке. ОДИН ИСТОЧНИК. https://www.livinginmovie.com/en/guides/gemini-omni-1-2
- Habr: свет прыгает между планами, если стартовые кадры расходятся; держать направление света как в референсе. ОДИН ИСТОЧНИК.
- Загружать всё сразу, референс посреди диалога "расшатывает сцену" (Morphic). ОДИН ИСТОЧНИК.
- Правки: одно изменение за ход + "Keep everything else the same"; длинные описания ломают сцену. ОФИЦИАЛЬНО + НЕСКОЛЬКО ИСТОЧНИКОВ. Но ошибки переносятся в следующие правки, а звук пересоздаётся (задержка ~45 мс). DataCamp, ОДИН ИСТОЧНИК. https://www.datacamp.com/blog/gemini-omni-1-2-flash
- Редактирование загруженных видео/продление недоступно в EEA, Швейцарии, UK (своё сгенерированное правится). ОФИЦИАЛЬНО (AI Studio, Datanorth/Morphic).

## 5. Запреты / негатив
- Отдельного negative prompt нет; исключения - короткими фразами в основном промпте: "No dialogue", "No embellishments", "No extra sound effects". ОФИЦИАЛЬНО.
- Habr: "без склеек, без скачков масштаба, без лишних людей, без субтитров, без изменения формы ключевых объектов". ОДИН ИСТОЧНИК.
- Fliki-шаблон: анатомия рук, "no morphing", "do not airbrush skin", "No background music unless SOUND says so". ОДИН ИСТОЧНИК.
- Runware: не давать исключений, противоречащих запрошенному слою. ОДИН ИСТОЧНИК.
- Фильтры контента в Flow на 1.2 жёстче, многие прежние промпты блокируются (r/GoogleFlow, "nanny filters"; жалобы на "prominent people", даже на подсветку). НЕСКОЛЬКО комментариев, но это жалобы, не измерение. https://www.reddit.com/r/GoogleFlow/comments/1xpjrco/omni_12_tightened_the_screws_on_the_nanny_filters

## 6. Длительность, разрешение, водяной знак, цены
- Длительность 3-15 с шагом 1 с (1.1: до 10 с); по умолчанию 10 с. С первым+последним кадром 3-10 с. Продление: +3-10 с за ход, до 30 с суммарно (вход берёт последние 10 с). ОФИЦИАЛЬНО.
- Разрешение: 360p, 720p (дефолт), 1080p и 4K как апскейл; форматы 16:9 и 9:16; 24 fps. ОФИЦИАЛЬНО.
- Flow: на бесплатном плане до 10 с, 11-15 с только Plus/Pro/Ultra; 720p: 3 кредита/с до 10 с, 6 кредитов/с за секунды 11-15 (10 с = 30, 15 с = 60); 1.1: 10 с = 15. 360p: 10 с = 10 кредитов. ОФИЦИАЛЬНО-производное (VP Land со ссылкой на таблицу Flow; LinkModel; Reddit-жалобы подтверждают 30 vs 15). НЕСКОЛЬКО ИСТОЧНИКОВ. https://www.vp-land.com/stories/google-releases-gemini-omni-1-2-flash-in-flow-with-15-second-shots-and-per-second-pricing
- API: $0.07/с 720p (-30% к 1.1); по сторонним расчётам 360p ~$0.023, 1080p ~$0.104, 4K ~$0.209 за секунду; 15 с 720p ~$1.04. Бесплатного тира API нет. Google назвал только $0.07 и "30%". Остальное - расчёты DataCamp/Incrypted/Habr. https://blog.google/innovation-and-ai/technology/developers-tools/introducing-gemini-omni-1-2-flash
- Vids: 3 бесплатных 15-секундных ролика в месяц. Gemini app: 15 с для Ultra (по DataCamp/Datanorth). ОФИЦИАЛЬНО (блог Google/X) + сторонние.
- gemini-omni-1.1-flash с 03.12.2026 маршрутизируется на 1.2 по ценам 1.2 (в API). ОФИЦИАЛЬНО (AI Studio). В Flow 1.1 - уход в декабре (Reddit-пост: "lose 1.1 on Dec 5"), ОДИН ИСТОЧНИК.
- Водяной знак:
  - Невидимый SynthID на всех выходах + C2PA (Gemini app, Flow, YouTube); в API документирован SynthID. ОФИЦИАЛЬНО. https://deepmind.google/models/gemini-omni
  - Видимая "искра" в правом нижнем углу: описана Erasio (~96x96 px на 720p, ~64 px от краёв, полупрозрачная белая) и YouTube-обзорами "every video from Gemini Omni Flash has a sparkle" (Gemini/Flow, июнь 2026, про Omni Flash 1.0/1.1). Для 1.2 отдельных свидетельств не нашёл. Starrd: "visible watermark on some surfaces". Для изображений: искра у Free/Pro, без неё у Ultra и AI Studio; с 14.08.2026 есть переключатель в настройках Gemini (только для картинок, по Atlas Cloud). НЕСКОЛЬКО ИСТОЧНИКОВ по факту наличия, но ПРЕДПОЛОЖЕНИЕ по тому, на каких поверхностях и убирается ли настройкой для видео. https://erasio.io/blog/remove-google-omni-video-watermark ; https://www.atlascloud.ai/blog/tips/does-a-gemini-watermark-remover-remove-synthid
  - Убирается сторонними инструментами (расширения, обратное alpha-вычитание, inpainting). Они снимают только видимый знак, не SynthID. Решать самим с учётом политики Google и закона. Reddit-вопрос "How do I get rid of the Omni watermark" без ответа в сниппете. https://www.reddit.com/r/GeminiAI/comments/1u2jq67/how_do_i_get_rid_of_the_omni_watermark
  - Фраза "no watermark" в промпте не работает по заявлению стороннего сайта; но Fliki-шаблон включает "no logos or watermarks" (про лого в сцене). ПРЕДПОЛОЖЕНИЕ.

## 7. Типичный брак и починка; сравнения
- Брак:
  - Лишние планы и склейки: "single continuous shot / no scene cuts". ОФИЦИАЛЬНО.
  - Выдуманная музыка/звуки: "No music, just room tone", "no extra sound effects". НЕСКОЛЬКО ИСТОЧНИКОВ.
  - Повторы слов в речи: перегенерировать, короче реплика, проверять STT. ОДИН ИСТОЧНИК (форум Google).
  - Уплывание липсинка при нескольких планах: разбивать на отдельные генерации, ловить по каждой. ОДИН ИСТОЧНИК.
  - Лица "пережаренные", хуже стабильность между отдельными генерациями, чем у Seedance (Starrd, Reddit). НЕСКОЛЬКО ИСТОЧНИКОВ, не бенчмарк.
  - Глянцевая "кат-сцена"-картинка: референсы помогают, одних слов "текстура кожи" мало (Habr). ОДИН ИСТОЧНИК.
  - Драки/контакт/быстрый спорт/сложная физика: слабое место, Google признаёт. Разбить на планы с точным расстоянием и моментом контакта (Habr). ОФИЦИАЛЬНО + ОДИН ИСТОЧНИК.
  - Неуказанные тексты придумываются; кириллица нестабильна. ОДИН ИСТОЧНИК.
  - Правки: промах по области, накопление ошибок; цена правки 30 кредитов = нового клипа (TechGyro, Flow). ОДИН ИСТОЧНИК.
  - Reddit r/GoogleFlow: "те же промпты на 1.2 падают, на 1.1 работали" (комментарии: 1.2 переписывает промпты безопаснее/пресней, нужно переучиваться); r/GeminiAI: "убрали выбор Thinking Mode - результаты хуже". ОДИН-ДВА ИСТОЧНИКА, субъективно, заголовки подтверждены. https://www.reddit.com/r/GoogleFlow/comments/1xqkgmw/the_same_prompts_with_omniflash_12_fail_when_with
  - Дешёвый цикл: черновик 360p/720p, правка вместо перегенерации, апскейл удачного. ОФИЦИАЛЬНО.
- Сравнения:
  - vs Seedance 2.0/2.5: Reddit (r/aivideos, r/seedance2pro) и YouTube: Seedance лучше в экшене/боях/диалоговых сценах и "кинематографии"; Omni - чище, сильнее в правках и в следовании инструкциям. НЕСКОЛЬКО ИСТОЧНИКОВ, мнения; много от продавцов Seedance. https://www.reddit.com/r/aivideos/comments/1ticd2u/gemini_omni_flash_vs_seedance_20_sidebyside_not
  - vs Veo 3.1: Google закрыл превью Veo 3.1 в Gemini API 22.10.2026 (ocdevel; по Starrd "нет Veo 4"); Omni удобнее для итераций и 15 с, Veo - для одного готового кадра (Veo3ai). ПРЕДПОЛОЖЕНИЕ без своих тестов (сами авторы пишут "тестов 1.2 не делали"). https://www.veo3ai.io/blog/gemini-omni-1-2-flash-vs-veo-3-1
  - vs Kling 4.0 / MAGI-2: прямых тестов 1.2 vs MAGI-2 не найдено. Kling упоминается в таблицах (Flowith, Starrd, видео Marin Method 22.11 "Seedance 2.5 Flash vs Seedance 2.5 vs Omni 1.2 vs Kling 4.0" - без комментария).
  - Арена: Omni 1.2 Flash #1 в text-to-video и image-to-video (предварительно, отрыв ~12 очков от Seedance 2.5, на 08.11). ОДИН ИСТОЧНИК (YouTube-обзор, по лидерборду). https://www.youtube.com/watch?v=J_fF4NPYJWE

## Различение 1.1 / 1.2
- Только 1.2: 15 с (1.1 - 10 с), правки до 15 с, длительность по секундам, -30% API, "меньше склеек/глитчей", лучше референсы и речь по заявлению Google. Всё "лучше" - заявления Google, независимых цифр нет (Datanorth: "no benchmark published").
- Отзывы Reddit про 1.2 vs 1.1 в Flow: жёстче фильтр, дороже в кредитах, "хуже следует промптам" (жалобы). TechGyro: на 5 тестах 1.2 лучше в камере, удержании объекта, правке; ничья по диалогу; оба провалили длинное движение камеры. ОДИН ИСТОЧНИК. https://www.youtube.com/watch?v=dWHnuX_LiK4
- Многие советы (LUVI, Atlas "5 частей") написаны под 1.1 - помечено выше.

## Что не открылось / не найдено
- Reddit прямым путём (old.reddit.com) блокируется WebFetch; через Tavily extract открылись r/GoogleFlow посты (1xpjrco, 1xqkgmw, 1xvm5z2). Не открылись: r/Bard/1xtfly4 (1.2 vs 1.1 на трёх промптах, пустой ответ), r/GeminiAI/1xyu99m (Thinking Mode), r/GeminiAI/1u2jq67 (водяной знак), r/GoogleGeminiAI/1tjc80e ("prompt patterns that actually work" - пустой, ошибка TLS при повторе), r/VEO3 "ЯЗЫК GEMINI OMNI" (виден только фрагмент). Содержимое их комментариев в отчёте не используется, кроме заголовков и сниппетов.
- X: открылся только твит @GoogleAI (текст, метрики). Постов частных авторов про промпты 1.2 в поиске не нашлось.
- Русскоязычное: Habr (study_ai), DTF (Umnik AI), vc.ru (2 статьи), YouTube GoGPT (про 1.1) - получено. Telegram-каналы (t.me/s/...) и Pikabu не искались точечно и ничего не дали в общем поиске - пусто, не "нет информации".
- JSON-промпт под 1.2 с доказанным выигрышем: не найден.
- Ударения/акцент в русской речи: конкретных приёмов не нашёл.
- Видимая искра в именно 1.2 и её отсутствие в API/AI Studio: прямых подтверждений не нашёл.
- MAGI-2: сравнения не найдены.
