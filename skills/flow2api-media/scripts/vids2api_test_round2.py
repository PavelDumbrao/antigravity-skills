#!/usr/bin/env python3
"""Round 2: upscale(video_base64), image->animate, ingredients(multi-img), speech. Все с Idempotency-Key."""
import sys, json, time, os, base64, urllib.request, urllib.error
API, KEY = sys.argv[1], sys.argv[2]
OUT = "/tmp/vids_out2"; os.makedirs(OUT, exist_ok=True)

def call(method, path, body=None, idem=None, timeout=180, raw_resp=False):
    h = {"Authorization": "Bearer " + KEY}
    if body is not None: h["Content-Type"] = "application/json"
    if idem: h["Idempotency-Key"] = idem
    r = urllib.request.Request(API + path, data=(json.dumps(body).encode() if body is not None else None), headers=h, method=method)
    try:
        resp = urllib.request.urlopen(r, timeout=timeout)
        if raw_resp: return resp.getcode(), resp.read(), resp.headers.get("Content-Type", "")
        ct = resp.headers.get("Content-Type", "")
        if "application/json" in ct: return resp.getcode(), json.load(resp)
        return resp.getcode(), {"_binary": resp.read(), "_ct": ct}
    except urllib.error.HTTPError as e:
        try: return e.code, json.load(e)
        except Exception: return e.code, {"raw": e.read().decode()[:400]}

def dl_video(name, d):
    raw = urllib.request.urlopen(urllib.request.Request(API + d["content_url"], headers={"Authorization": "Bearer " + KEY}), timeout=180).read()
    fn = os.path.join(OUT, name + ".mp4"); open(fn, "wb").write(raw); return len(raw)

def video(name, body, budget=420):
    for attempt in range(8):
        idem = "pavel-%s-%d-%d" % (name, int(time.time()), attempt)
        code, d = call("POST", "/v1/videos", body, idem=idem)
        if code == 429: time.sleep(15); continue
        break
    if code not in (200, 202):
        print("  %-10s SUBMIT %s %s" % (name, code, json.dumps(d.get("detail") or d.get("error") or d, ensure_ascii=False)[:200]), flush=True); return None
    vid = d.get("id"); status = d.get("status"); t0 = time.time()
    while vid and status not in ("completed", "failed", "error") and time.time() - t0 < budget:
        time.sleep(10); c, q = call("GET", "/v1/videos/" + vid); status = q.get("status"); d = q
    if status == "completed" and d.get("content_url"):
        try: print("  %-10s OK bytes=%d" % (name, dl_video(name, d)), flush=True); return vid
        except Exception as e: print("  %-10s completed DL_ERR %s" % (name, repr(e)[:150]), flush=True); return vid
    print("  %-10s FAIL status=%s err=%s" % (name, status, json.dumps(d.get("error") or {}, ensure_ascii=False)[:180]), flush=True); return None

# 1) upscale через video_base64
print("== upscale (video_base64) ==", flush=True)
b = open(os.path.join(OUT, "base720.mp4"), "rb").read()
video("upscale_vb", {"model": "vids-video", "mode": "upscale", "video_base64": base64.b64encode(b).decode(), "prompt": "Upscale the video.", "size": "1920x1080"})

# 2) image gen -> b64
print("== image ==", flush=True)
img_b64 = None
for attempt in range(6):
    idem = "pavel-img-%d-%d" % (int(time.time()), attempt)
    code, d = call("POST", "/v1/images/generations", {"prompt": "a cute red fox portrait, studio light, photorealistic", "n": 1, "response_format": "b64_json"}, idem=idem)
    if code == 429: time.sleep(12); continue
    break
if code == 200 and isinstance(d, dict) and d.get("data"):
    img_b64 = d["data"][0].get("b64_json")
    open(os.path.join(OUT, "image.png"), "wb").write(base64.b64decode(img_b64))
    print("  image OK bytes=%d" % len(base64.b64decode(img_b64)), flush=True)
else:
    print("  image resp %s %s" % (code, json.dumps(d, ensure_ascii=False)[:200]), flush=True)

# 3) animate (1 image) + 4) ingredients (multi image) — raw base64 без префикса
if img_b64:
    print("== animate ==", flush=True)
    video("animate", {"model": "vids-video", "mode": "animate", "image_base64": img_b64, "prompt": "gentle camera push-in, subtle head motion", "seconds": 4, "size": "1280x720"})
    print("== ingredients ==", flush=True)
    video("ingredients", {"model": "vids-video", "mode": "ingredients", "images_base64": [img_b64, img_b64], "prompt": "smooth cinematic sequence from the references", "seconds": 4, "size": "1280x720"})
else:
    print("  animate/ingredients пропущены (нет картинки)", flush=True)

# 5) speech
print("== speech ==", flush=True)
code, d = call("POST", "/v1/audio/speech", {"model": "vids-speech", "input": "Привет, Павел. Это проверка синтеза речи через Google Vids.", "voice": "Puck"}, idem="pavel-tts-%d" % int(time.time()))
if isinstance(d, dict) and d.get("_binary"):
    open(os.path.join(OUT, "speech.wav"), "wb").write(d["_binary"]); print("  speech OK (сразу) bytes=%d" % len(d["_binary"]), flush=True)
else:
    rid = ((d.get("error") or {}).get("vids_receipt") or {}).get("id") or d.get("id")
    st = None; t0 = time.time()
    while rid and st not in ("completed", "failed", "error") and time.time() - t0 < 180:
        time.sleep(8); c, q = call("GET", "/v1/vids/generations/" + rid); st = q.get("status")
    if st == "completed":
        try:
            c2, raw, ct = call("GET", "/v1/vids/generations/" + rid + "/content", raw_resp=True)
            ext = ".wav" if "wav" in ct or "audio" in ct else ".bin"
            open(os.path.join(OUT, "speech" + ext), "wb").write(raw); print("  speech OK bytes=%d ct=%s" % (len(raw), ct), flush=True)
        except Exception as e: print("  speech DL_ERR %s" % repr(e)[:150], flush=True)
    else:
        print("  speech status=%s %s" % (st, json.dumps(d, ensure_ascii=False)[:160]), flush=True)
print("ALL DONE", flush=True)
