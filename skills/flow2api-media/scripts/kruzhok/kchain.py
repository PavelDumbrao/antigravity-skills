"""Кружок через vids2api: фото -> animate -> extend -> extend (каждое продление от последних <=10 с прошлого выхода).

  python3 kchain.py <cfg.json> <outdir>
cfg: {"photo": "...jpg", "size": "1080x1920", "base": {"seconds": 8, "prompt": "..."},
      "extends": [{"seconds": 8, "prompt": "..."}, ...]}
Пишет outdir/step0.mp4, step1.mp4, ... и outdir/log.json (длительности).
"""
import base64, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vids


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode().strip())


def tail(src, dst, sec=9.9):
    d = dur(src)
    start = max(0.0, d - sec)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.3f}", "-i", src, "-c:v", "libx264", "-preset", "fast", "-crf", "16",
                    "-c:a", "aac", "-b:a", "192k", dst], check=True)
    return start


cfg = json.load(open(sys.argv[1]))
out = sys.argv[2]
os.makedirs(out, exist_ok=True)
log = {"steps": []}
size = cfg.get("size", "1080x1920")
p0 = os.path.join(out, "step0.mp4")
prev_id = None
if True:
    ok = prev_id = vids.video({"model": "vids-video", "mode": "animate", "prompt": cfg["base"]["prompt"], "seconds": cfg["base"]["seconds"],
                     "size": size, "image_base64": vids.b64(cfg["photo"])}, p0)
    if not ok:
        sys.exit("base failed")
log["steps"].append({"file": p0, "dur": dur(p0)})
prev = p0
for i, ex in enumerate(cfg["extends"], 1):
    pi = os.path.join(out, f"step{i}.mp4")
    ok = vids.video({"model": "vids-video", "mode": "extend", "prompt": ex["prompt"], "seconds": ex["seconds"], "size": size,
                     "source_id": prev_id}, pi)
    if not ok:
        log["steps"].append({"file": pi, "failed": True, "via": "source_id"})
        break
    log["steps"].append({"file": pi, "dur": dur(pi), "via": "source_id"})
    prev, prev_id = pi, ok
json.dump(log, open(os.path.join(out, "log.json"), "w"), indent=1)
print(json.dumps(log, indent=1))
