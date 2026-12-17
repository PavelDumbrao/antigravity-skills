#!/usr/bin/env python3
import json, os, re, subprocess
import numpy as np
from PIL import Image

BASE = "/root/work/flow-vibecoding-canonical/native4k_test"
F4K = f"{BASE}/flow4k"
AUD = f"{BASE}/audio"
PRO = "/root/work/reels-vibecoding-pro"
PUB = f"{PRO}/public_native4k"
os.makedirs(f"{PUB}/media", exist_ok=True)
os.makedirs(f"{PUB}/fonts", exist_ok=True)

def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode().strip())

# 1. Measure exact RVC WAV durations & lock exact 24fps frame counts (0ms drift!)
SHOTS = [
    ("shot1_cam1", f"{F4K}/shot1_cam1_4k.mp4", f"{AUD}/shot1_cam1_rvc.wav"),
    ("shot2_cam2", f"{F4K}/shot2_cam2_4k.mp4", f"{AUD}/shot2_cam2_rvc.wav"),
    ("shot3_cam3", f"{F4K}/shot3_cam3_4k.mp4", f"{AUD}/shot3_cam3_rvc.wav"),
    ("shot4_cam1", f"{F4K}/shot4_cam1_4k.mp4", f"{AUD}/shot4_cam1_rvc.wav"),
]

# Measure studio background RGB (top-left/top-right 200x200 patches) on each 4K shot
bg_rgb = {}
for name, mp4, wav in SHOTS:
    fp = f"/tmp/bg_{name}.png"
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-ss", "2.0", "-i", mp4, "-frames:v", "1", fp], check=True)
    im = np.asarray(Image.open(fp).convert("RGB"), dtype=float)
    tl = im[60:260, 60:260].mean(axis=(0,1))
    tr = im[60:260, -260:-60].mean(axis=(0,1))
    bg_rgb[name] = (tl, tr)
    print(f"BG RGB {name}: TL={[round(x,1) for x in tl]} TR={[round(x,1) for x in tr]} | wav_dur={dur(wav):.3f}s mp4_dur={dur(mp4):.3f}s")

# 2. Exact 24fps frame-locked trim of video AND audio
concat_v = []
concat_a = []
total_frames = 0
cum_sec = 0.0
shot_bounds = []
for name, mp4, wav in SHOTS:
    dw = dur(wav)
    dm = dur(mp4)
    # Never exceed mp4 duration
    use_sec = min(dw, dm - 0.02)
    nf = int(round(use_sec * 24))
    exact_sec = nf / 24.0
    v_out = f"{BASE}/flow4k/{name}_exact24.mp4"
    a_out = f"{AUD}/{name}_exact24.wav"
    # High-bitrate visually lossless intermediate (CRF 12, preserves 100% Flow 4K microdetail!)
    subprocess.run([
        "ffmpeg", "-nostdin", "-y", "-v", "error", "-i", mp4,
        "-frames:v", str(nf), "-c:v", "libx264", "-crf", "12", "-preset", "fast",
        "-pix_fmt", "yuv420p", "-r", "24", "-an", v_out
    ], check=True)
    subprocess.run([
        "ffmpeg", "-nostdin", "-y", "-v", "error", "-i", wav,
        "-t", f"{exact_sec:.6f}", "-af", f"apad=whole_dur={exact_sec:.6f}",
        "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", a_out
    ], check=True)
    concat_v.append(v_out)
    concat_a.append(a_out)
    shot_bounds.append((name, round(cum_sec, 3), round(cum_sec + exact_sec, 3), nf))
    cum_sec += exact_sec
    total_frames += nf

print("SHOT BOUNDS (exact 24fps):", shot_bounds, "TOTAL_FRAMES:", total_frames, f"({cum_sec:.3f}s)")

with open(f"{BASE}/concat_v4k.txt", "w") as f:
    for p in concat_v: f.write(f"file '{p}'\n")
with open(f"{BASE}/concat_a4k.txt", "w") as f:
    for p in concat_a: f.write(f"file '{p}'\n")

subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", f"{BASE}/concat_v4k.txt", "-c:v", "copy", f"{PUB}/media/pavel_native_flow_4k.mp4"], check=True)
subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", f"{BASE}/concat_a4k.txt", "-c:a", "pcm_s16le", f"{AUD}/exact_concat.wav"], check=True)

# Final polished -14 LUFS master audio (exact frame-locked length, NO BGM)
voice_af = (
    "highpass=f=75,"
    "equalizer=f=240:t=q:w=1.2:g=-1.8,"
    "equalizer=f=3200:t=q:w=1.0:g=1.5,"
    "acompressor=threshold=-20dB:ratio=2.5:attack=10:release=120:makeup=1.5,"
    "loudnorm=I=-14:TP=-1.5:LRA=7"
)
master_exact = f"{AUD}/master_rvc_v2_exact_48k.wav"
subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", f"{AUD}/exact_concat.wav", "-af", voice_af, "-t", f"{cum_sec:.6f}", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", master_exact], check=True)

# Copy 3 native Flow 4K B-rolls + fonts into public_native4k
for b in ["broll1_laptop", "broll2_blueprint", "broll3_deploy"]:
    subprocess.run(["cp", f"{F4K}/{b}_4k.mp4", f"{PUB}/media/{b}_4k.mp4"], check=True)
subprocess.run(["cp", "-r", f"{PRO}/public/fonts/.", f"{PUB}/fonts/"], check=True)

# 3. Build clean karaoke captions TS from master_rvc_stt.json with display-text polish
stt = json.load(open(f"{AUD}/master_rvc_stt.json"))
raw_words = [w for w in (stt.get("result") or {}).get("words", []) if w.get("type") == "word"]

# Clean display spellings
cleaned = []
i = 0
while i < len(raw_words):
    w = raw_words[i]
    txt = w["text"].strip()
    low = txt.lower().strip(".,!?-—")
    # Merge "вайп" + "кодинг" -> "Вайб-кодинг" / "вайб-кодинг"
    if low in ("вайп", "вайб") and i + 1 < len(raw_words) and raw_words[i+1]["text"].lower().startswith("кодинг"):
        nxt = raw_words[i+1]
        cap = "Вайб-кодинг" if txt[0].isupper() else "вайб-кодинг"
        punct = re.search(r"[.,!?]+$", nxt["text"])
        cleaned.append({"text": cap + (punct.group(0) if punct else ""), "start": w["start"], "end": nxt["end"]})
        i += 2
        continue
    if low in ("вайпкодинг", "вайбкодинг", "вайп-кодинг"):
        cap = "Вайб-кодинг" if txt[0].isupper() else "вайб-кодинг"
        punct = re.search(r"[.,!?]+$", txt)
        cleaned.append({"text": cap + (punct.group(0) if punct else ""), "start": w["start"], "end": w["end"]})
        i += 1
        continue
    if low == "продукт":
        punct = re.search(r"[.,!?]+$", txt)
        cleaned.append({"text": "продакт" + (punct.group(0) if punct else ""), "start": w["start"], "end": w["end"]})
        i += 1
        continue
    cleaned.append({"text": txt, "start": w["start"], "end": w["end"]})
    i += 1

# Print word timings for key visual cues
print("\n=== KEY CUE TIMINGS ===")
for idx, w in enumerate(cleaned):
    if any(k in w["text"].lower() for k in ["вайб", "раньше", "вечер", "размытый", "шаге", "архитектур", "сценари", "проверок", "агент", "тесты", "продакт", "проекты", "рынок"]):
        print(f"  [{idx:03d}] {w['start']:6.2f}..{w['end']:6.2f}s : {w['text']}")

# Group into 3-word karaoke display groups (breaking on sentence punctuation)
groups = []
cur = []
for w in cleaned:
    cur.append(w)
    if len(cur) >= 3 or re.search(r"[.!?]$", w["text"]):
        groups.append(cur)
        cur = []
if cur:
    groups.append(cur)

cues = []
for g in groups:
    words_list = [x["text"] for x in g]
    for j, x in enumerate(g):
        s_t = round(x["start"], 3)
        e_t = round(g[j+1]["start"] if j + 1 < len(g) else x["end"] + 0.12, 3)
        cues.append({"startSec": s_t, "endSec": e_t, "words": words_list, "activeIndex": j})

# Prevent overlaps
for k in range(len(cues) - 1):
    if cues[k]["endSec"] > cues[k+1]["startSec"]:
        cues[k]["endSec"] = cues[k+1]["startSec"]

ts_path = f"{PRO}/src/data/captions_native_flow_4k.ts"
with open(ts_path, "w", encoding="utf-8") as f:
    f.write("export interface CaptionCue { startSec: number; endSec: number; words: string[]; activeIndex: number; }\n")
    f.write("export const CAPTIONS_NATIVE_FLOW_4K: CaptionCue[] = ")
    json.dump(cues, f, ensure_ascii=False, indent=2)
    f.write(";\n")
print(f"\nWrote {len(cues)} karaoke cues -> {ts_path}")
json.dump({"total_frames": total_frames, "duration_sec": round(cum_sec, 3), "shot_bounds": shot_bounds}, open(f"{BASE}/timeline_meta.json", "w"), indent=2)
