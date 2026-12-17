#!/usr/bin/env python3
"""Проверка режимов vids-video: base(720p) -> upscale, edit(v2v), extend. Idempotency-Key обязателен.
Скачивает результаты в /tmp/vids_out2/, печатает сводку."""
import sys, json, time, os, urllib.request, urllib.error
API, KEY = sys.argv[1], sys.argv[2]
OUT = "/tmp/vids_out2"; os.makedirs(OUT, exist_ok=True)

def call(method, path, body=None, idem=None, timeout=120):
    h = {"Authorization": "Bearer " + KEY}
    if body is not None: h["Content-Type"] = "application/json"
    if idem: h["Idempotency-Key"] = idem
    r = urllib.request.Request(API + path, data=(json.dumps(body).encode() if body is not None else None), headers=h, method=method)
    try:
        resp = urllib.request.urlopen(r, timeout=timeout); return resp.getcode(), json.load(resp)
    except urllib.error.HTTPError as e:
        try: return e.code, json.load(e)
        except Exception: return e.code, {"raw": e.read().decode()[:400]}

def video(name, body, budget=420):
    for attempt in range(8):  # retry on busy (one account, one request)
        idem = "pavel-%s-%d-%d" % (name, int(time.time()), attempt)
        code, d = call("POST", "/v1/videos", body, idem=idem)
        if code == 429 and (d.get("detail", {}) or {}).get("error", {}).get("code") in ("busy", "account_busy"):
            time.sleep(15); continue
        err = d.get("detail") or d.get("error") or d
        if code not in (200, 202):
            print("  %-9s SUBMIT %s -> %s" % (name, code, json.dumps(err, ensure_ascii=False)[:200]), flush=True)
            return None
        break
    vid = d.get("id"); status = d.get("status")
    t0 = time.time()
    while vid and status not in ("completed", "failed", "error") and time.time() - t0 < budget:
        time.sleep(10); c, q = call("GET", "/v1/videos/" + vid); status = q.get("status"); d = q
    if status == "completed" and d.get("content_url"):
        try:
            raw = urllib.request.urlopen(urllib.request.Request(API + d["content_url"], headers={"Authorization": "Bearer " + KEY}), timeout=180).read()
            fn = os.path.join(OUT, name + ".mp4"); open(fn, "wb").write(raw)
            print("  %-9s OK  id=%s bytes=%d -> %s" % (name, vid[:16], len(raw), fn), flush=True)
            return vid
        except Exception as e:
            print("  %-9s completed но DL_ERR %s" % (name, repr(e)[:150]), flush=True)
            return vid
    print("  %-9s FAIL status=%s err=%s" % (name, status, json.dumps(d.get("error") or {}, ensure_ascii=False)[:200]), flush=True)
    return None

print("== base 720p ==", flush=True)
base = video("base720", {"model": "vids-video", "mode": "text", "prompt": "a red fox trotting across a sunny alpine meadow, cinematic, slow motion", "seconds": 4, "size": "1280x720"})
if not base:
    print("НЕТ базового видео — дальше нельзя", flush=True); sys.exit(1)
print("base_id =", base, flush=True)
print("== upscale -> 1080p ==", flush=True)
video("upscale", {"model": "vids-video", "mode": "upscale", "source_id": base, "prompt": "Upscale the video.", "size": "1920x1080"})
print("== edit (v2v) ==", flush=True)
video("edit_v2v", {"model": "vids-video", "mode": "edit", "source_id": base, "prompt": "make it a snowy winter scene with falling snow and cool blue light"})
print("== extend ==", flush=True)
video("extend", {"model": "vids-video", "mode": "extend", "source_id": base, "prompt": "the fox stops, turns, and looks toward the camera"})
print("ALL DONE", flush=True)
