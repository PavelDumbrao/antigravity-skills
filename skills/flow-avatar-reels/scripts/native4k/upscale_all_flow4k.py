#!/usr/bin/env python3
import concurrent.futures
import json
import os
import re
import subprocess
import time
import urllib.request

BASE = "/root/work/flow-vibecoding-canonical/native4k_test"
OUT_DIR = f"{BASE}/flow4k"
API_URL = "http://127.0.0.1:8030/v1/chat/completions"

API_KEY = ""
for l in open("/opt/flow2api/.secrets.env"):
    if l.startswith("FLOW2API_API_KEY="):
        API_KEY = l.split("=", 1)[1].strip().strip("'\"")
        break

state = json.load(open(f"{BASE}/shots_state.json"))
s1_takes = json.load(open(f"{BASE}/raw720/shot1_13s_takes.json"))
s1_mid = s1_takes[0]["mid"]  # Take 1 ear-approved!

JOBS = [
    ("shot1_cam1", s1_mid),
    ("shot2_cam2", state["aroll"]["shot2_cam2"]["media_id"]),
    ("shot3_cam3", state["aroll"]["shot3_cam3"]["media_id"]),
    ("shot4_cam1", state["aroll"]["shot4_cam1"]["media_id"]),
    ("broll1_laptop", state["broll"]["broll1_laptop"]["media_id"]),
    ("broll2_blueprint", state["broll"]["broll2_blueprint"]["media_id"]),
    ("broll3_deploy", state["broll"]["broll3_deploy"]["media_id"]),
]

def upscale_one(job):
    name, mid = job
    out_mp4 = f"{OUT_DIR}/{name}_4k.mp4"
    if os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 2_000_000:
        w, h = map(int, subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", out_mp4]).decode().strip().split("x"))
        if w >= 2160:
            print(f"[{name}] Already 4K ({w}x{h}), skipping", flush=True)
            return {"name": name, "ok": True, "file": out_mp4, "res": f"{w}x{h}"}

    for attempt in range(1, 3):
        t0 = time.time()
        print(f"[{name}] Submitting native Flow 4K upscale (mid={mid[:12]}, attempt {attempt}/2)...", flush=True)
        payload = {
            "model": "omni-1.2-flash-upscale-4k-portrait",
            "stream": True,
            "messages": [{"role": "user", "content": [
                {"type": "text", "text": "Upscale to 4K"},
                {"type": "image_url", "image_url": {"url": f"upsample://{mid}"}},
            ]}],
        }
        req = urllib.request.Request(
            API_URL,
            data=json.dumps(payload).encode(),
            headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        )
        chunks = []
        try:
            with urllib.request.urlopen(req, timeout=420) as resp:
                for raw in resp:
                    s = raw.decode("utf-8", "replace").strip()
                    if s.startswith("data: ") and s != "data: [DONE]":
                        o = json.loads(s[6:])
                        d = (o.get("choices") or [{}])[0].get("delta") or {}
                        c = d.get("content") or d.get("reasoning_content") or ""
                        if c:
                            chunks.append(c)
                            if any(k in c.lower() for k in ["http", "err", "fail", "错误", "风控"]):
                                print(f"  [{name}] {c.strip()[:220]}", flush=True)
                        elif "error" in o:
                            chunks.append(str(o["error"]))
                            print(f"  [{name}] ERR: {str(o['error'])[:250]}", flush=True)
            full = "".join(chunks)
            m = re.search(r"src=['\"](https?://[^'\"<>]+)['\"]", full) or re.search(r"(https?://(?:storage\.googleapis\.com|flow-content\.google)/[^\s)'\"<>]+)", full)
            if m:
                url = m.group(1)
                subprocess.run(["curl", "-sSLf", "--retry", "3", "-o", out_mp4, url], check=True)
                probe = json.loads(subprocess.check_output([
                    "ffprobe", "-v", "error", "-select_streams", "v:0",
                    "-show_entries", "stream=width,height,r_frame_rate,bit_rate:format=duration,size",
                    "-of", "json", out_mp4
                ]).decode())
                st = probe["streams"][0]
                fm = probe["format"]
                w, h = int(st["width"]), int(st["height"])
                mb = int(fm["size"]) / 1e6
                bps = int(st.get("bit_rate") or fm.get("bit_rate") or 0) / 1e6
                dur = float(fm["duration"])
                print(f"[{name}] OK in {time.time()-t0:.1f}s -> {w}x{h} @ {st['r_frame_rate']} | {dur:.2f}s | {bps:.1f} Mbps | {mb:.1f} MB", flush=True)
                if w >= 2160:
                    return {"name": name, "ok": True, "file": out_mp4, "res": f"{w}x{h}", "dur": round(dur, 2), "mbps": round(bps, 1), "mb": round(mb, 1)}
            else:
                print(f"[{name}] No URL in {time.time()-t0:.1f}s: {full[-300:]}", flush=True)
        except Exception as e:
            print(f"[{name}] EXC in {time.time()-t0:.1f}s: {e}", flush=True)
        time.sleep(4)
    return {"name": name, "ok": False, "mid": mid}

t_all = time.time()
results = []
# Run 3 concurrent workers with 2.5s launch stagger (safe for Google Flow p0UkFb)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
    futs = []
    for job in JOBS:
        futs.append(ex.submit(upscale_one, job))
        time.sleep(2.5)
    for f in concurrent.futures.as_completed(futs):
        results.append(f.result())

json.dump(results, open(f"{BASE}/flow4k_results.json", "w"), ensure_ascii=False, indent=2)
ok_cnt = sum(1 for r in results if r.get("ok"))
print(f"\n=== FLOW 4K UPSCALE SUMMARY: {ok_cnt}/{len(JOBS)} OK in {time.time()-t_all:.1f}s ===", flush=True)
for r in sorted(results, key=lambda x: x["name"]):
    print(" ", r)
