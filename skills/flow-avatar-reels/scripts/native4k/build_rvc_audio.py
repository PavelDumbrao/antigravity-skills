#!/usr/bin/env python3
import concurrent.futures, json, os, re, subprocess, time, urllib.request, uuid

BASE = "/root/work/flow-vibecoding-canonical/native4k_test"
RAW = f"{BASE}/raw720"
AUD = f"{BASE}/audio"
APP = "/root/work/applio/Applio"
PTH = "/root/work/or-heygen/rvc/model2/pavel2/pavel2_200e_22000s.pth"
IDX = "/root/work/or-heygen/rvc/model2/pavel2/pavel2.index"

# Exact frame-aligned 24fps trim windows (24fps native Flow!)
# 11.875s = 285 frames, 12.375s = 297 frames (cuts right before repeat tail at 12.40s!),
# 14.375s = 345 frames, 15.000s = 360 frames -> total = 1287 frames = 53.625s!
CLIPS = [
    ("shot1_cam1", f"{RAW}/shot1_cam1_t1.mp4", 0.0, 11.875, 285),
    ("shot2_cam2", f"{RAW}/shot2_cam2.mp4",    0.0, 12.375, 297),
    ("shot3_cam3", f"{RAW}/shot3_cam3.mp4",    0.0, 14.375, 345),
    ("shot4_cam1", f"{RAW}/shot4_cam1.mp4",    0.0, 15.000, 360),
]

def convert_one(c):
    name, mp4, ss, dur, frames = c
    raw_wav = f"{AUD}/{name}_raw.wav"
    rvc_wav = f"{AUD}/{name}_rvc.wav"
    t0 = time.time()
    # Extract exact trimmed 48k mono WAV with 15ms micro-fade at ends to prevent clicks at cuts
    af = f"afade=t=in:st=0:d=0.015,afade=t=out:st={dur-0.025:.3f}:d=0.025"
    subprocess.run(
        ["ffmpeg", "-nostdin", "-y", "-v", "error", "-ss", str(ss), "-t", str(dur), "-i", mp4,
         "-vn", "-ac", "1", "-ar", "48000", "-af", af, "-c:a", "pcm_s16le", raw_wav],
        check=True,
    )
    print(f"[{name}] Extracted {dur:.3f}s WAV, running Personal RVC v2...", flush=True)
    r = subprocess.run(
        [f"{APP}/.venv/bin/python", "core.py", "infer",
         "--input-path", raw_wav, "--output-path", rvc_wav,
         "--pth-path", PTH, "--index-path", IDX,
         "--pitch", "0", "--index-rate", "0.75", "--protect", "0.33",
         "--f0-method", "rmvpe", "--export-format", "WAV"],
        cwd=APP, capture_output=True, text=True, check=True,
    )
    print(f"[{name}] RVC v2 done in {time.time()-t0:.1f}s -> {rvc_wav}", flush=True)
    return rvc_wav

t_all = time.time()
# 2 concurrent RVC workers (each uses 4 CPU threads cleanly on 8-core VPS)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
    rvc_files = list(ex.map(convert_one, CLIPS))

# Concatenate exact durations and polish voice (-14 LUFS, gentle studio voice chain, NO BGM)
concat_txt = f"{AUD}/concat_rvc.txt"
with open(concat_txt, "w") as f:
    for p in rvc_files:
        f.write(f"file '{p}'\n")

raw_concat = f"{AUD}/rvc_concat_raw.wav"
subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "1", raw_concat], check=True)

# Clean studio voice polish + exact -14.0 LUFS (NO BGM per Pavel's rule!)
master_wav = f"{AUD}/master_rvc_v2_48k.wav"
master_mp3 = f"{AUD}/master_rvc_v2_audit.mp3"
voice_af = (
    "highpass=f=75,"
    "equalizer=f=240:t=q:w=1.2:g=-1.8,"
    "equalizer=f=3200:t=q:w=1.0:g=1.5,"
    "acompressor=threshold=-20dB:ratio=2.5:attack=10:release=120:makeup=1.5,"
    "loudnorm=I=-14:TP=-1.5:LRA=7"
)
subprocess.run(
    ["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", raw_concat,
     "-af", voice_af, "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", master_wav],
    check=True,
)
subprocess.run(
    ["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", master_wav,
     "-c:a", "libmp3lame", "-b:a", "192k", master_mp3],
    check=True,
)

# Run Vibi Scribe v2 word timestamps on master_rvc_v2_48k.wav
wav16 = f"{AUD}/master_rvc_16k.wav"
subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", master_wav, "-ac", "1", "-ar", "16000", wav16], check=True)
vibi_key = re.search(r'VIBI_API_KEY=([^\s"\']+)', open("/root/.secrets/vibi.env").read()).group(1)
boundary = "----vibi" + uuid.uuid4().hex
parts = [
    f'--{boundary}\r\nContent-Disposition: form-data; name="{n}"\r\n\r\n{v}\r\n'.encode()
    for n, v in (("model_id", "scribe_v2"), ("language_code", "ru"), ("timestamps_granularity", "word"))
]
parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="master.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode() + open(wav16, "rb").read() + b"\r\n")
parts.append(f"--{boundary}--\r\n".encode())
req = urllib.request.Request(
    "https://api.vibi.pro/v1/speech-to-text", data=b"".join(parts),
    headers={"xi-api-key": vibi_key, "User-Agent": "vibi-stt/1.0", "Content-Type": f"multipart/form-data; boundary={boundary}"},
    method="POST",
)
sub = json.loads(urllib.request.urlopen(req, timeout=150).read().decode())
tid = sub.get("task_id")
res = sub
for _ in range(60):
    if res.get("status") in ("completed", "failed"): break
    time.sleep(1.5)
    res = json.loads(urllib.request.urlopen(urllib.request.Request(
        f"https://api.vibi.pro/v1/speech-to-text/{tid}",
        headers={"xi-api-key": vibi_key, "User-Agent": "vibi-stt/1.0"},
    ), timeout=30).read().decode())
json.dump(res, open(f"{AUD}/master_rvc_stt.json", "w"), ensure_ascii=False, indent=2)

dur_m = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", master_wav]).decode().strip())
print(f"\n=== RVC MASTER READY in {time.time()-t_all:.1f}s | dur={dur_m:.3f}s ===", flush=True)
print("STT:", (res.get("result") or {}).get("text", ""), flush=True)
