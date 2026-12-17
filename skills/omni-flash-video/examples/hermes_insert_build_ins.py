#!/usr/bin/env python3
"""Вставка 10 с «Что умеет Гермес» (1080x1920, 30 к/с) для трейлера.
Тайминги — из words.json озвучки (ElevenLabs /with-timestamps), руками секунды не вписаны.
  python3 build_ins.py <words.json> <voice.mp3> <proj_dir>
"""
import json, math, random, re, subprocess, sys

WORDS, VOICE, PROJ = sys.argv[1], sys.argv[2], sys.argv[3]
FONTS = open("/root/om-work/HERMES10/fonts.css", encoding="utf-8").read()
FPS, VO, TAIL = 30, 0.3, 0.45
q = lambda x: round(x * FPS) / FPS

vd = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                    "-of", "csv=p=0", VOICE]).decode())
T = math.ceil((VO + vd + TAIL) * FPS) / FPS
raw = json.load(open(WORDS, encoding="utf-8"))["words"]
W = [w for w in raw if "[" not in w["w"] and "]" not in w["w"] and re.sub(r"[—–\-.,!?]", "", w["w"])]
norm = lambda s: re.sub(r"[^а-яёa-z0-9]", "", s.lower())
def at(word, after=0):
    for i in range(after, len(W)):
        if norm(W[i]["w"]) == word:
            return i
    sys.exit("нет слова " + word)

ITEMS = [  # слово в озвучке, подпись, статус, иконка
    ("почта", "Почта", "входящие разобраны", "mail"),
    ("отчёты", "Отчёты", "отчёт за неделю готов", "chart"),
    ("задачи", "Задачи", "задачи разложены по дням", "check"),
    ("клиенты", "Клиенты", "клиенту ответил", "people"),
    ("календарь", "Календарь", "15 декабря · 19:00", "cal"),
    ("таблицы", "Таблицы", "таблица обновлена", "grid"),
    ("код", "Код", "скрипт запущен", "code"),
    ("поиск", "Поиск", "нашёл 5 источников", "search"),
    ("telegram", "Telegram", "сообщение отправлено", "plane"),
]
EXTRA = ["напоминания", "счета", "посты", "заявки", "звонки", "договоры", "CRM", "рассылки", "аналитика",
         "переводы", "итоги встреч", "бэкапы", "документы", "лиды", "расписание", "новости", "цены конкурентов",
         "отзывы", "презентации", "файлы", "поддержка"]

ICON = {
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2.5"/><polyline points="3.5,6.5 12,13 20.5,6.5"/>',
    "chart": '<line x1="3" y1="20" x2="21" y2="20"/><line x1="6.5" y1="17" x2="6.5" y2="12"/><line x1="12" y1="17" x2="12" y2="6"/><line x1="17.5" y1="17" x2="17.5" y2="9.5"/>',
    "check": '<rect x="3.5" y="3.5" width="17" height="17" rx="4"/><polyline points="8,12.3 11,15.2 16.5,8.8"/>',
    "people": '<circle cx="9" cy="8" r="3.2"/><path d="M3 20c0-3.4 2.7-6 6-6s6 2.6 6 6"/><circle cx="17.2" cy="9" r="2.4"/><path d="M16.2 14.2c2.8 0 4.8 2.2 4.8 5"/>',
    "cal": '<rect x="3" y="5" width="18" height="16" rx="2.5"/><line x1="3" y1="10" x2="21" y2="10"/><line x1="8" y1="3" x2="8" y2="7"/><line x1="16" y1="3" x2="16" y2="7"/><circle cx="15.5" cy="15.5" r="1.6"/>',
    "grid": '<rect x="3" y="4" width="18" height="16" rx="2.5"/><line x1="3" y1="9.4" x2="21" y2="9.4"/><line x1="3" y1="14.7" x2="21" y2="14.7"/><line x1="9" y1="4" x2="9" y2="20"/><line x1="15" y1="4" x2="15" y2="20"/>',
    "code": '<polyline points="8,7 3,12 8,17"/><polyline points="16,7 21,12 16,17"/><line x1="13.8" y1="5" x2="10.2" y2="19"/>',
    "search": '<circle cx="10.5" cy="10.5" r="6.2"/><line x1="15.2" y1="15.2" x2="20.5" y2="20.5"/>',
    "plane": '<path d="M21.5 3.5 2.5 10.8l6.6 2.4 2.4 6.8 3.3-4.3 4.6 3.4z"/><line x1="9.1" y1="13.2" x2="21.5" y2="3.5"/>',
}

# ---- времена (время фильма) --------------------------------------------------
idx = []
last = 0
for key, *_ in ITEMS:
    i = at(key, last); idx.append(i); last = i + 1
t_in = [q(VO + W[i]["s"] - 0.05) for i in idx]
iI, iVse, iSam, iKr, iSut = at("и", last), at("всё", last), at("сам", last), at("круглые", last), at("сутки", last)
tA = q(VO + W[iI]["s"] - 0.06)          # конец перечисления, «И всё это — сам.»
tVse = q(VO + W[iVse]["s"] - 0.03)
tSam = q(VO + W[iSam]["s"] - 0.03)
tB = q(VO + W[iKr]["s"] - 0.06)          # «24/7»
tSut = q(VO + W[iSut]["s"])
t_out = t_in[1:] + [tA]

def fs(word):  # кегль по длине слова, чтобы влезало в 860 px
    return min(230, int(860 / (len(word) * 0.6)))

items_html = []
for k, (key, label, status, icon) in enumerate(ITEMS):
    items_html.append(f'''
    <div class="it" id="it{k}"><div class="itw" id="itw{k}">
      <svg class="ic" id="ic{k}" viewBox="0 0 24 24">{ICON[icon].replace("/>", ' pathLength="1"/>')}</svg>
      <div class="wm"><div class="wi" id="wi{k}" style="font-size:{fs(label)}px">{label}</div></div>
      <div class="st"><span class="dot" id="dt{k}"></span><span class="stx" id="st{k}" data-full="{status}"></span></div>
    </div></div>''')

rnd = random.Random(20261215)
cloud = []
for k, t in enumerate(EXTRA):
    while True:
        x, y = rnd.uniform(60, 1020), rnd.uniform(380, 1600)
        if not (300 < x < 780 and 560 < y < 1220):  # не лезем в центр слова
            break
    cloud.append((t, x, y, rnd.uniform(26, 40), rnd.uniform(0.10, 0.22)))
cloud_html = "".join(
    f'<div class="cc" id="cc{k}" style="left:{x:.0f}px;top:{y:.0f}px;font-size:{s:.0f}px" data-o="{o:.2f}">{t}</div>'
    for k, (t, x, y, s, o) in enumerate(cloud))

all_caps = [i[1] for i in ITEMS] + EXTRA
roll = (all_caps * 2)[:36]
roll_html = "".join(f'<div class="rl{" rk" if j % 4 == 0 else ""}">{t}</div>' for j, t in enumerate(roll))
cnt_html = "".join(f'<span class="cn" id="cn{k}">{k+1:02d}</span>' for k in range(len(ITEMS)))

DATA = dict(T=T, tin=t_in, tout=t_out, tA=tA, tVse=tVse, tSam=tSam, tB=tB, tSut=tSut,
            n=len(ITEMS), nc=len(EXTRA))

scene = f'''<template>
  <style>
{FONTS}
    #root{{position:absolute;inset:0;overflow:hidden;background:#04060A;color:#F2F5F7;font-family:'Inter Tight',sans-serif}}
    #glow{{position:absolute;left:-200px;top:260px;width:1480px;height:1400px;opacity:.4;
      background:radial-gradient(closest-side,rgba(52,214,255,.32),rgba(52,214,255,.08) 55%,rgba(4,6,10,0) 100%)}}
    #amber{{position:absolute;left:380px;top:1300px;width:900px;height:900px;opacity:.35;
      background:radial-gradient(closest-side,rgba(255,170,80,.22),rgba(4,6,10,0) 100%)}}
    #gridbg{{position:absolute;left:-60px;top:-60px;width:1200px;height:2100px;opacity:.07;
      background-image:linear-gradient(rgba(140,220,255,.9) 1px,transparent 1px),linear-gradient(90deg,rgba(140,220,255,.9) 1px,transparent 1px);
      background-size:60px 60px}}
    #opener{{position:absolute;left:108px;top:959px;width:864px;height:3px;background:#5FE3FF;transform-origin:50% 50%;
      box-shadow:0 0 24px rgba(95,227,255,.9)}}
    .cc{{position:absolute;white-space:nowrap;font-weight:700;color:#9FB4C4;opacity:0}}
    #hud{{position:absolute;left:108px;right:108px;top:236px;height:60px;font-family:'JetBrains Mono',monospace;font-size:30px;
      letter-spacing:.14em;color:#5FE3FF;opacity:0}}
    #hud .lb{{position:absolute;left:0;top:0}}
    #hud .cnt{{position:absolute;right:0;top:0;width:200px;height:40px;text-align:right;color:#C9D6DF}}
    .cn{{position:absolute;right:92px;top:0;opacity:0}}
    #hud .of{{position:absolute;right:0;top:0;color:#55636E}}
    #bar{{position:absolute;left:0;right:0;top:58px;height:2px;background:rgba(255,255,255,.12)}}
    #barf{{position:absolute;left:0;top:0;width:100%;height:2px;background:#5FE3FF;transform-origin:0 50%;
      box-shadow:0 0 12px rgba(95,227,255,.8)}}
    .it{{position:absolute;left:0;top:0;width:1080px;height:1920px;opacity:0}}
    .itw{{position:absolute;left:0;top:560px;width:1080px;text-align:center}}
    .ic{{width:150px;height:150px;fill:none;stroke:#5FE3FF;stroke-width:1.3;stroke-linecap:round;stroke-linejoin:round;
      filter:drop-shadow(0 0 14px rgba(95,227,255,.75))}}
    .ic *{{stroke-dasharray:1;stroke-dashoffset:1}}
    .wm{{overflow:hidden;margin:14px 0 -60px;padding:20px 0 60px;line-height:1.08}}
    .wi{{font-weight:900;letter-spacing:-.045em;color:#FFFFFF;white-space:nowrap}}
    .st{{margin-top:34px;height:52px;font-family:'JetBrains Mono',monospace;font-size:36px;color:#9DB0BE;letter-spacing:.02em}}
    .dot{{display:inline-block;width:16px;height:16px;border-radius:50%;background:#3EE6A5;margin-right:18px;vertical-align:middle;
      box-shadow:0 0 14px rgba(62,230,165,.9);transform:scale(0)}}
    .stx{{vertical-align:middle}}
    #rollw{{position:absolute;left:0;top:0;width:1080px;height:1920px;opacity:0;
      -webkit-mask-image:linear-gradient(transparent 6%,#000 30%,#000 70%,transparent 94%);mask-image:linear-gradient(transparent 6%,#000 30%,#000 70%,transparent 94%)}}
    #roll{{position:absolute;left:0;top:0;width:1080px;text-align:center}}
    .rl{{height:104px;font-size:76px;font-weight:700;letter-spacing:-.03em;color:#33404A;line-height:104px}}
    .rk{{color:#5FE3FF;opacity:.4}}
    #scrim{{position:absolute;left:-100px;top:560px;width:1280px;height:820px;opacity:0;
      background:radial-gradient(closest-side,rgba(4,6,10,1),rgba(4,6,10,.92) 55%,rgba(4,6,10,0))}}
    #vse{{position:absolute;left:0;top:760px;width:1080px;text-align:center;font-weight:700;font-size:112px;letter-spacing:-.035em;opacity:0}}
    #sam{{position:absolute;left:0;top:880px;width:1080px;text-align:center;font-weight:900;font-size:300px;letter-spacing:-.06em;
      color:#5FE3FF;opacity:0;text-shadow:0 0 60px rgba(95,227,255,.55)}}
    #fin{{position:absolute;left:0;top:0;width:1080px;height:1920px;opacity:0}}
    #ring{{position:absolute;left:140px;top:500px;width:800px;height:800px}}
    #ring circle{{fill:none;stroke-width:5;stroke-linecap:round}}
    #rbg{{stroke:rgba(255,255,255,.08)}}
    #rfg{{stroke:#5FE3FF;stroke-dasharray:1;stroke-dashoffset:1;filter:drop-shadow(0 0 16px rgba(95,227,255,.9))}}
    #rhead{{position:absolute;left:140px;top:500px;width:800px;height:800px;transform-origin:50% 50%}}
    #rdot{{position:absolute;left:388px;top:-12px;width:24px;height:24px;border-radius:50%;background:#FFFFFF;
      box-shadow:0 0 24px 6px rgba(95,227,255,.95)}}
    #h247{{position:absolute;left:0;top:742px;width:1080px;text-align:center;font-weight:900;font-size:300px;letter-spacing:-.06em;line-height:1}}
    #sut{{position:absolute;left:0;top:1400px;width:1080px;text-align:center;font-family:'JetBrains Mono',monospace;font-size:44px;
      letter-spacing:.32em;color:#9DB0BE;opacity:0}}
  </style>
  <div id="root" data-composition-id="ins" data-width="1080" data-height="1920">
    <div id="glow"></div><div id="amber"></div><div id="gridbg"></div>
    {cloud_html}
    <div id="opener"></div>
    <div id="hud"><span class="lb">ГЕРМЕС · АГЕНТ</span><div class="cnt">{cnt_html}<span class="of">/ {len(ITEMS):02d}</span></div><div id="bar"><div id="barf"></div></div></div>
    {"".join(items_html)}
    <div id="rollw"><div id="roll">{roll_html}</div></div>
    <div id="scrim"></div>
    <div id="vse">И всё это —</div>
    <div id="sam">сам.</div>
    <div id="fin">
      <svg id="ring" viewBox="0 0 800 800"><circle id="rbg" cx="400" cy="400" r="388"/><circle id="rfg" cx="400" cy="400" r="388" pathLength="1" transform="rotate(-90 400 400)"/></svg>
      <div id="rhead"><div id="rdot"></div></div>
      <div id="h247">24/7</div>
      <div id="sut">круглые сутки</div>
    </div>
  </div>
  <script>
  (function(){{
    const D = {json.dumps(DATA)};
    const $ = id => document.getElementById(id);
    const tl = gsap.timeline({{paused:true}});
    // открытие: линия-вспышка
    tl.fromTo('#opener',{{scaleX:0.12,opacity:1}},{{scaleX:1,duration:0.22,ease:'expo.out'}},0)
      .to('#opener',{{opacity:0,scaleY:0.2,duration:0.14,ease:'power2.in'}},Math.max(0.2,D.tin[0]-0.02));
    tl.fromTo('#gridbg',{{y:0}},{{y:-240,duration:D.T,ease:'none'}},0);
    tl.fromTo('#glow',{{scale:0.92}},{{scale:1.12,duration:D.T,ease:'sine.inOut'}},0);
    tl.set('#barf',{{scaleX:0}},0);
    tl.to('#hud',{{opacity:1,duration:0.25,ease:'power2.out'}},D.tin[0]);
    // облако умений на заднем плане — «много всего»
    for (let k=0;k<D.nc;k++) {{
      const el=$('cc'+k), t0=D.tin[0]+k*(D.tA-D.tin[0]-0.3)/D.nc;
      const dx=(parseFloat(el.style.left)-540)*0.22, dy=(parseFloat(el.style.top)-960)*0.22;
      tl.fromTo(el,{{opacity:0,scale:0.85,xPercent:-50,yPercent:-50,x:0,y:0}},
        {{opacity:parseFloat(el.dataset.o),scale:1,duration:0.35,ease:'power2.out'}},t0)
        .to(el,{{x:dx,y:dy,scale:1.25,duration:D.tA-t0+0.4,ease:'none'}},t0)
        .to(el,{{opacity:0,duration:0.25}},D.tA+0.1);
    }}
    // перечисление
    for (let k=0;k<D.n;k++) {{
      const a=D.tin[k], b=D.tout[k], it=$('it'+k), w=$('wi'+k), st=$('st'+k), full=st.dataset.full;
      tl.set(it,{{opacity:1}},a).set(it,{{opacity:0}},b);
      tl.fromTo('#itw'+k,{{scale:1.06,y:0}},{{scale:1,duration:b-a,ease:'power1.out'}},a);
      tl.fromTo(w,{{yPercent:108}},{{yPercent:0,duration:0.32,ease:'expo.out'}},a);
      tl.fromTo('#ic'+k,{{scale:0.7,opacity:0}},{{scale:1,opacity:1,duration:0.36,ease:'expo.out'}},a);
      tl.to('#ic'+k+' *',{{strokeDashoffset:0,duration:0.34,ease:'power2.inOut',stagger:0.03}},a);
      tl.fromTo('#dt'+k,{{scale:0}},{{scale:1,duration:0.2,ease:'back.out(3)'}},a+0.14);
      const p={{n:0}};
      tl.to(p,{{n:full.length,duration:Math.min(0.32,(b-a)*0.45),ease:'none',
        onUpdate:()=>{{st.textContent=full.slice(0,Math.round(p.n));}}}},a+0.12);
      tl.to('#itw'+k,{{y:-36,opacity:0,duration:0.1,ease:'power2.in'}},b-0.1);
      tl.set('#cn'+k,{{opacity:1}},a).set('#cn'+k,{{opacity:0}},k<D.n-1?b:D.tA);
      tl.to('#barf',{{scaleX:(k+1)/D.n,duration:0.3,ease:'expo.out'}},a);
      tl.fromTo('#glow',{{opacity:0.62}},{{opacity:0.4,duration:0.45,ease:'power2.out',immediateRender:false}},a);
    }}
    // «И всё это — сам.»
    tl.to('#hud',{{opacity:0,duration:0.18}},D.tA);
    tl.set('#rollw',{{opacity:1}},D.tA);
    tl.fromTo('#roll',{{y:700}},{{y:-2500,duration:D.tB-D.tA+0.2,ease:'power2.in'}},D.tA);
    tl.fromTo('#scrim',{{opacity:0}},{{opacity:1,duration:0.25}},D.tVse-0.05);
    tl.fromTo('#vse',{{opacity:0,y:40}},{{opacity:1,y:0,duration:0.32,ease:'expo.out'}},D.tVse);
    tl.fromTo('#sam',{{opacity:0,scale:1.35}},{{opacity:1,scale:1,duration:0.38,ease:'expo.out'}},D.tSam);
    tl.to('#vse',{{y:-50,duration:0.38,ease:'expo.out'}},D.tSam);
    tl.to(['#rollw','#scrim','#vse','#sam'],{{opacity:0,scale:1.08,duration:0.16,ease:'power2.in'}},D.tB-0.1);
    // «24/7 — круглые сутки»
    tl.set('#fin',{{opacity:1}},D.tB);
    tl.fromTo('#h247',{{scale:0.82,opacity:0}},{{scale:1,opacity:1,duration:0.45,ease:'expo.out'}},D.tB);
    tl.to('#rfg',{{strokeDashoffset:0,duration:D.T-D.tB-0.25,ease:'sine.inOut'}},D.tB);
    tl.fromTo('#rhead',{{rotation:0}},{{rotation:360,duration:D.T-D.tB-0.25,ease:'sine.inOut'}},D.tB);
    tl.fromTo('#sut',{{opacity:0,y:30}},{{opacity:1,y:0,duration:0.45,ease:'expo.out'}},D.tSut);
    tl.fromTo('#glow',{{opacity:0.4}},{{opacity:0.7,duration:0.6,ease:'power2.out',immediateRender:false}},D.tB);
    window.__timelines = window.__timelines || {{}};
    window.__timelines["ins"] = tl;
  }})();
  </script>
</template>
'''

index = f'''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=1080, height=1920">
<title>Гермес · что умеет (вставка 10 с)</title>
<script src="assets/gsap.min.js"></script>
<style>
{FONTS}
html,body{{margin:0;padding:0;background:#04060A}}
#main{{position:relative;width:1080px;height:1920px;overflow:hidden;background:#04060A}}
.scene{{position:absolute;left:0;top:0;width:1080px;height:1920px}}
</style></head>
<body>
<div id="main" data-composition-id="main" data-start="0" data-duration="{T}" data-width="1080" data-height="1920" data-fps="30">
  <div id="ins" class="scene" data-composition-id="ins" data-composition-src="compositions/ins.html" data-start="0" data-duration="{T}" data-track-index="1" data-track-kind="graphics" data-width="1080" data-height="1920"></div>
</div>
<script>window.__timelines = window.__timelines || {{}}; window.__timelines["main"] = gsap.timeline({{paused:true}});</script>
</body></html>
'''
open(PROJ + "/compositions/ins.html", "w", encoding="utf-8").write(scene)
open(PROJ + "/index.html", "w", encoding="utf-8").write(index)
json.dump(DATA | {"vo_start": VO, "voice_dur": vd}, open(PROJ + "/../timing.json", "w"), indent=1)
print("T", T, "tin", t_in, "tA", tA, "tSam", tSam, "tB", tB, "tSut", tSut)
