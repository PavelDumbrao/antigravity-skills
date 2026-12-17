#!/usr/bin/env python3
"""6 голосов vids-speech, один ~1-мин текст, последовательно. Качает WAV, меряет длительность, проверяет безлимит."""
import sys, json, time, os, io, wave, urllib.request, urllib.error
API, KEY = sys.argv[1], sys.argv[2]
OUT = "/tmp/voices"; os.makedirs(OUT, exist_ok=True)

TEXT = (
    "Привет! Это проверка синтеза речи через Google Vids. Сейчас я прочитаю небольшой текст, "
    "чтобы вы услышали, как звучит голос на длинной дистанции — с паузами, интонацией и живыми переходами. "
    "Представьте уютный хостел в горах: деревянные балки, тёплый свет ламп, запах свежего кофе по утрам. "
    "За окном — заснеженные вершины, а в общей гостиной тихо играет музыка. "
    "Люди из разных стран собираются у камина, делятся историями и планами на завтра. "
    "Кто-то едет кататься на лыжах, кто-то просто отдохнуть от города и шумной работы. "
    "Именно такие места дарят ощущение дома вдали от дома. "
    "Хороший голос должен звучать естественно: не торопиться, правильно расставлять ударения, передавать настроение. "
    "Если вы слышите меня чётко, ровно и без искажений на протяжении целой минуты — значит, синтез справляется с длинным текстом. "
    "Спасибо, что выслушали эту проверку до конца. Теперь вы знаете, на что способна эта технология."
)
VOICES = ["Puck", "Kore", "Charon", "Aoede", "Fenrir", "Zephyr"]

def req(method, path, body=None, idem=None, timeout=240):
    h = {"Authorization": "Bearer " + KEY}
    if body is not None: h["Content-Type"] = "application/json"
    if idem: h["Idempotency-Key"] = idem
    r = urllib.request.Request(API + path, data=(json.dumps(body).encode() if body is not None else None), headers=h, method=method)
    try:
        resp = urllib.request.urlopen(r, timeout=timeout)
        ct = resp.headers.get("Content-Type", "")
        data = resp.read()
        if "application/json" in ct: return resp.getcode(), json.loads(data), ct
        return resp.getcode(), data, ct
    except urllib.error.HTTPError as e:
        try: return e.code, json.load(e), "json"
        except Exception: return e.code, e.read()[:400], "err"

def wav_secs(raw):
    try:
        w = wave.open(io.BytesIO(raw), "rb"); return round(w.getnframes()/float(w.getframerate()), 2), w.getframerate(), w.getnchannels()
    except Exception as e: return "n/a(%s)" % repr(e)[:40], "?", "?"

print("текст: %d символов (~1 мин)" % len(TEXT), flush=True)
print("%-9s %-9s %-8s %-10s %s" % ("voice", "status", "sec", "bytes", "rate/ch"), flush=True)
for v in VOICES:
    idem = "pavel-tts-%s-%d" % (v, int(time.time()))
    code, d, ct = req("POST", "/v1/audio/speech", {"model": "vids-speech", "input": TEXT, "voice": v}, idem=idem)
    raw = None
    if isinstance(d, (bytes, bytearray)):
        raw = d
    elif isinstance(d, dict):
        rid = ((d.get("error") or {}).get("vids_receipt") or {}).get("id") or d.get("id")
        st = None; t0 = time.time()
        while rid and st not in ("completed", "failed", "error") and time.time()-t0 < 240:
            time.sleep(6); c, q, _ = req("GET", "/v1/vids/generations/" + rid); st = (q or {}).get("status")
        if st == "completed":
            c2, raw, ct2 = req("GET", "/v1/vids/generations/" + rid + "/content")
            if not isinstance(raw, (bytes, bytearray)): raw = None
    if raw:
        fn = os.path.join(OUT, "voice_%s.wav" % v); open(fn, "wb").write(raw)
        sec, rate, ch = wav_secs(raw)
        print("%-9s %-9s %-8s %-10d %s/%s" % (v, "OK", sec, len(raw), rate, ch), flush=True)
    else:
        print("%-9s %-9s %-8s %-10s %s" % (v, code, "-", "-", json.dumps(d, ensure_ascii=False)[:120] if isinstance(d, dict) else "bin"), flush=True)
print("ALL DONE", flush=True)
