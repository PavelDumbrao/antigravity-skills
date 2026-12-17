#!/usr/bin/env python3
"""Faithful upscale test: свежий 720p -> СРАЗУ upscale его (source_id), ничего между.
seconds==round(duration), size=1920x1080. Ловим точную ошибку."""
import sys, json, time, os, urllib.request, urllib.error
API, KEY = sys.argv[1], sys.argv[2]
OUT = "/tmp/vids_out2"; os.makedirs(OUT, exist_ok=True)

def call(method, path, body=None, idem=None, timeout=180):
    h = {"Authorization": "Bearer " + KEY}
    if body is not None: h["Content-Type"] = "application/json"
    if idem: h["Idempotency-Key"] = idem
    r = urllib.request.Request(API + path, data=(json.dumps(body).encode() if body is not None else None), headers=h, method=method)
    try:
        resp = urllib.request.urlopen(r, timeout=timeout); return resp.getcode(), json.load(resp)
    except urllib.error.HTTPError as e:
        try: return e.code, json.load(e)
        except Exception: return e.code, {"raw": e.read().decode()[:400]}

def submit_poll(name, body, budget=420):
    for attempt in range(8):
        idem = "pavel-%s-%d-%d" % (name, int(time.time()), attempt)
        code, d = call("POST", "/v1/videos", body, idem=idem)
        if code == 429: time.sleep(15); continue
        break
    print("  %s SUBMIT %s %s" % (name, code, json.dumps(d.get("detail") or {"id":d.get("id"),"status":d.get("status"),"error":d.get("error")}, ensure_ascii=False)[:260]), flush=True)
    if code not in (200, 202): return None, d
    vid = d.get("id"); status = d.get("status"); t0 = time.time()
    while vid and status not in ("completed", "failed", "error") and time.time()-t0 < budget:
        time.sleep(10); c, q = call("GET", "/v1/videos/"+vid); status = q.get("status"); d = q
    return vid, d

# 1) свежий 720p
vid, d = submit_poll("base_fresh", {"model":"vids-video","mode":"text","prompt":"a lone lighthouse on a cliff at golden hour, slow aerial push-in, cinematic","seconds":4,"size":"1280x720"})
if d.get("status") != "completed":
    print("нет свежего базового видео:", json.dumps(d.get("error") or {}, ensure_ascii=False)[:200]); sys.exit(1)
# скачать базу
try:
    raw = urllib.request.urlopen(urllib.request.Request(API+d["content_url"], headers={"Authorization":"Bearer "+KEY}), timeout=180).read()
    open(OUT+"/base_fresh.mp4","wb").write(raw); print("  base_fresh bytes=%d id=%s" % (len(raw), vid), flush=True)
except Exception as e: print("  base dl err", repr(e)[:150])

# 2) СРАЗУ upscale этого же source_id, seconds=4 (round(4.032)), size=1920x1080
uvid, ud = submit_poll("upscale", {"model":"vids-video","mode":"upscale","source_id":vid,"prompt":"Upscale the video.","seconds":4,"size":"1920x1080"})
print("  UPSCALE FINAL status=%s err=%s" % (ud.get("status"), json.dumps(ud.get("error") or {}, ensure_ascii=False)[:220]), flush=True)
if ud.get("status") == "completed" and ud.get("content_url"):
    try:
        raw = urllib.request.urlopen(urllib.request.Request(API+ud["content_url"], headers={"Authorization":"Bearer "+KEY}), timeout=180).read()
        open(OUT+"/upscaled.mp4","wb").write(raw); print("  UPSCALED OK bytes=%d" % len(raw), flush=True)
    except Exception as e: print("  upscale dl err", repr(e)[:150])
print("DONE", flush=True)
