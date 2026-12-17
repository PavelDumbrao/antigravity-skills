#!/usr/bin/env python3
import concurrent.futures
import difflib
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
import uuid

BASE_DIR = "/root/work/flow-vibecoding-canonical/native4k_test"
RAW_DIR = f"{BASE_DIR}/raw720"
REF_DIR = f"{BASE_DIR}/refs"
GEN_PY = "/opt/flow2api/scripts/generate.py"
STATE_JSON = f"{BASE_DIR}/shots_state.json"

IDENTITY_LOCK = (
    "Strictly preserve his exact striking gray-green eyes with warm golden-amber central heterochromia ring around pupils, "
    "exact clean-shaven bald head proportions, neatly trimmed dark beard, fitted black turtleneck, "
    "warm neutral 5600K studio white balance, and identical warm dark studio background with soft amber lamp bokeh and acoustic panels. "
    "NO green or teal color cast on background or skin."
)

HAND_RULES = (
    "Bare hands with NO rings, NO jewelry, NO watch. "
    "Relaxed natural open-hand conversational gestures kept low near lower chest and desk level "
    "(never raised high near upper chest or chin, never counting on fingers, never holding fingers up stiffly, "
    "keeping upper black turtleneck completely clear), five natural fingers."
)

AROLL_SHOTS = [
    {
        "id": "shot1_cam1",
        "cam": "cam1",
        "ref": f"{REF_DIR}/pavel_master_scene1_front_varA.png",
        "framing": "front medium studio podcast framing seated at dark desk with Shure SM7B microphone on left",
        "action": "Seated at the dark studio desk with the Shure SM7B mic on the left, he looks warmly into the camera and gestures naturally with relaxed open hands near desk level",
        "spoken": "Вайб кодинг полностью меняет разработку. Раньше на запуск одного сервиса уходили месяцы и команда программистов. Сегодня идею собирают за вечер. Главный сдвиг очень простой: ты больше не пишешь каждую строчку вручную.",
        "display": "Вайб-кодинг полностью меняет разработку. Раньше на запуск одного сервиса уходили месяцы и команда программистов. Сегодня идею собирают за вечер. Главный сдвиг очень простой: ты больше не пишешь каждую строчку вручную.",
        "must_end_with": "вручную",
        "final": False,
    },
    {
        "id": "shot2_cam2",
        "cam": "cam2",
        "ref": f"{REF_DIR}/pavel_master_scene2_dynamic34.png",
        "framing": "3/4 medium close-up studio podcast framing seated at dark desk with Shure SM7B microphone on right",
        "action": "From this 3/4 podcast studio camera angle with the Shure SM7B mic on the right, he leans slightly with confident earnest energy and relaxed open-hand gestures near desk level",
        "spoken": "Ты формулируешь цель, а нейросеть сразу собирает рабочий код. Но это совсем не волшебная кнопка. Если дать размытый запрос, на выходе получится хрупкий черновик, который сломается на первом шаге.",
        "display": "Ты формулируешь цель, а нейросеть сразу собирает рабочий код. Но это совсем не волшебная кнопка. Если дать размытый запрос, на выходе получится хрупкий черновик, который сломается на первом шаге.",
        "must_end_with": "шаге",
        "final": False,
    },
    {
        "id": "shot3_cam3",
        "cam": "cam3",
        "ref": f"{REF_DIR}/pavel_master_scene3_closeup.png",
        "framing": "tight dramatic close-up studio podcast framing with Shure SM7B microphone on lower right",
        "action": "In this tight cinematic close-up with direct steady eye contact and subtle natural head and shoulder emphasis, hands stay calmly resting out of frame at the desk",
        "spoken": "Настоящий вайб кодинг строится на системной работе. Сначала ты описываешь архитектуру, сценарии пользователя и чёткий список проверок. Дальше агент пишет код, запускает тесты, находит ошибки и аккуратно правит детали.",
        "display": "Настоящий вайб-кодинг строится на системной работе. Сначала ты описываешь архитектуру, сценарии пользователя и чёткий список проверок. Дальше агент пишет код, запускает тесты, находит ошибки и аккуратно правит детали.",
        "must_end_with": "детали",
        "final": False,
    },
    {
        "id": "shot4_cam1",
        "cam": "cam1",
        "ref": f"{REF_DIR}/pavel_master_scene1_front_varA.png",
        "framing": "front medium studio podcast framing seated at dark desk with Shure SM7B microphone on left",
        "action": "Seated at the dark studio desk with the Shure SM7B mic on the left, he speaks with calm authoritative conviction and relaxed low open-palm gestures near desk level, ending with a warm confident smile",
        "spoken": "Твоя главная роль теперь не кодер, а сильный продакт. Этот навык уже решает скорость запуска любого дела. Начинай собирать рабочие проекты вместе с агентами прямо сейчас и обгони весь рынок.",
        "display": "Твоя главная роль теперь не кодер, а сильный продакт. Этот навык уже решает скорость запуска любого дела. Начинай собирать рабочие проекты вместе с агентами прямо сейчас и обгони весь рынок.",
        "must_end_with": "рынок",
        "final": True,
    },
]

BROLL_SHOTS = [
    {
        "id": "broll1_laptop",
        "prompt": (
            "Vertical 9:16 cinematic macro B-roll, filmed on Sony FX3 50mm f/1.4, warm dark minimalist studio lighting (5600K with soft amber bokeh). "
            "Close-up of clean bare hands (no rings, no watch) typing smoothly on a dark aluminum laptop keyboard as crisp code lines and clean dark UI components assemble smoothly on the screen in shallow depth of field. "
            "Smooth slow slider camera drift. No readable text logos, no watermarks, quiet ambient room tone only, no speech, no music."
        ),
    },
    {
        "id": "broll2_blueprint",
        "prompt": (
            "Vertical 9:16 cinematic studio B-roll, filmed on Sony FX3 50mm f/1.4, dark architectural aesthetic with warm amber rim light. "
            "Minimalist dark glass display showing glowing clean amber and white geometric architecture nodes connecting automatically into a structured system pipeline, subtle camera push-in, crisp optical bokeh, zero watermarks, zero readable gibberish text, quiet room tone only, no speech, no music."
        ),
    },
    {
        "id": "broll3_deploy",
        "prompt": (
            "Vertical 9:16 cinematic macro B-roll, filmed on Sony FX3 50mm f/1.4, warm dark tech studio with amber lamp bokeh. "
            "Modern dark workstation desk showing a sleek smartphone and monitor lighting up with a clean dark-mode mobile product interface and subtle green deployment checkmarks completing smoothly, gentle camera arc. "
            "No brand logos, no watermarks, quiet room tone only, no speech, no music."
        ),
    },
]

def load_flow_env():
    env = os.environ.copy()
    env["FLOW2API_URL"] = "http://127.0.0.1:8030"
    for line in open("/opt/flow2api/.secrets.env"):
        if line.startswith("FLOW2API_API_KEY="):
            env["FLOW2API_API_KEY"] = line.split("=", 1)[1].strip().strip("'\"")
            break
    return env

def get_vibi_key():
    return re.search(r'VIBI_API_KEY=([^\s"\']+)', open("/root/.secrets/vibi.env").read()).group(1)

def norm_words(s):
    s = s.lower().replace("ё", "е")
    s = re.sub(r"\bvibe\s*coding\b", "вайб кодинг", s)
    s = re.sub(r"\bвайп[\s-]*кодинг", "вайб кодинг", s)
    s = re.sub(r"\bвайб[\s-]*кодинг", "вайб кодинг", s)
    s = re.sub(r"\bпродукт\b", "продакт", s)
    return re.findall(r"[а-яa-z0-9]+", s)

def run_vibi_stt(wav_path, vibi_key):
    boundary = "----vibi" + uuid.uuid4().hex
    parts = [
        f'--{boundary}\r\nContent-Disposition: form-data; name="{n}"\r\n\r\n{v}\r\n'.encode()
        for n, v in (("model_id", "scribe_v2"), ("language_code", "ru"), ("timestamps_granularity", "word"))
    ]
    parts.append(
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="audio.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode()
        + open(wav_path, "rb").read()
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    req = urllib.request.Request(
        "https://api.vibi.pro/v1/speech-to-text",
        data=b"".join(parts),
        headers={"xi-api-key": vibi_key, "User-Agent": "vibi-stt/1.0", "Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    sub = json.loads(urllib.request.urlopen(req, timeout=150).read().decode())
    tid = sub.get("task_id")
    res = sub
    for _ in range(60):
        if res.get("status") in ("completed", "failed"):
            break
        time.sleep(1.5)
        res = json.loads(urllib.request.urlopen(urllib.request.Request(
            f"https://api.vibi.pro/v1/speech-to-text/{tid}",
            headers={"xi-api-key": vibi_key, "User-Agent": "vibi-stt/1.0"},
        ), timeout=30).read().decode())
    return res

def check_speech(ref_text, stt_res, must_end):
    txt = (stt_res.get("result") or {}).get("text", "").strip()
    words = [w for w in (stt_res.get("result") or {}).get("words", []) if w.get("type") == "word"]
    n_ref = norm_words(ref_text)
    n_stt = norm_words(txt)
    ratio = difflib.SequenceMatcher(None, n_ref, n_stt).ratio()
    # Check suspicious long word durations (hidden Flow stutters smoothed by Vibi!)
    long_words = [(w["text"], round(w["end"] - w["start"], 2)) for w in words if (w["end"] - w["start"]) > 1.05]
    # Check word-level consecutive duplicates
    dups = [n_stt[i] for i in range(1, len(n_stt)) if n_stt[i] == n_stt[i-1]]
    has_end = bool(n_stt and must_end in n_stt[-1])
    t_start = words[0]["start"] if words else 0.0
    t_end = words[-1]["end"] if words else 0.0
    reasons = []
    if dups: reasons.append(f"dups:{dups}")
    if long_words: reasons.append(f"long_words:{long_words}")
    if not has_end: reasons.append(f"missing_end:{must_end}")
    if abs(len(n_stt) - len(n_ref)) > 1: reasons.append(f"len:{len(n_stt)}!={len(n_ref)}")
    if ratio < 0.96: reasons.append(f"ratio:{ratio:.3f}")
    ok = (not dups) and (not long_words) and has_end and (ratio >= 0.96) and (abs(len(n_stt) - len(n_ref)) <= 1)
    return ok, round(ratio, 3), (",".join(reasons) if reasons else "OK"), txt, round(t_start, 2), round(t_end, 2)

def build_aroll_prompt(s):
    tail = (
        "[14.0-15.0s] He finishes speaking cleanly, closes his mouth into a warm confident smile looking directly into the camera with subtle natural breathing. No words."
        if s["final"] else
        "[14.0-15.0s] He finishes the final word cleanly with calm confident eye contact and subtle natural breathing. No extra words."
    )
    hand_clause = "" if s["cam"] == "cam3" else f" {HAND_RULES}"
    return (
        f"In a single continuous shot, no scene cuts. Vertical 9:16. "
        f"Use this image as the starting frame. Keep the exact man, face, {s['framing']} from the image. {IDENTITY_LOCK} "
        f"Filmed on a Sony FX3 with a 50mm lens, natural skin texture, locked static camera. "
        f"[0-0.3s] He looks directly into the camera with lively, confident energy and immediately begins speaking. "
        f"[0.3-14.0s] {s['action']}.{hand_clause} "
        f"He speaks at a steady, clear, natural conversational pace, without hesitation, repeating words, or stuttering, in Russian: {s['spoken']} "
        f"{tail} "
        f"Sound: his voice and quiet room tone only. No music, no extra sound effects. "
        f"No subtitles, no captions, no on-screen text, no logos, no watermarks."
    )

def gen_aroll(shot, env, vibi_key):
    sid = shot["id"]
    out_mp4 = f"{RAW_DIR}/{sid}.mp4"
    out_mp3 = f"{RAW_DIR}/{sid}_audit.mp3"
    prompt = build_aroll_prompt(shot)
    for attempt in range(1, 4):
        t0 = time.time()
        print(f"[{sid}] Generating 15s shot (attempt {attempt}/3)...", flush=True)
        r = subprocess.run(
            ["python3", GEN_PY, "--kind", "video", "--model", "omni-1.2-flash-15s-portrait",
             "--image", shot["ref"], "--prompt", prompt, "--out", out_mp4],
            env=env, capture_output=True, text=True,
        )
        if r.returncode != 0:
            print(f"[{sid}] GEN ERR (attempt {attempt}): {r.stdout[-200:]} {r.stderr[-200:]}", flush=True)
            time.sleep(3)
            continue
        m = re.search(r"MEDIA_ID\s+(\S+)", r.stdout)
        mid = m.group(1) if m else ""
        # Extract 16k WAV for Vibi STT + MP3 for ear audit
        wav = f"{RAW_DIR}/{sid}_16k.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", out_mp4, "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", out_mp4, "-vn", "-ac", "1", "-ar", "44100", "-b:a", "128k", out_mp3], check=True)
        stt_res = run_vibi_stt(wav, vibi_key)
        json.dump(stt_res, open(f"{RAW_DIR}/{sid}_stt.json", "w"), ensure_ascii=False, indent=2)
        ok, ratio, reason, txt, ts, te = check_speech(shot["spoken"], stt_res, shot["must_end_with"])
        dur_s = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out_mp4]).decode().strip())
        print(f"[{sid}] Done in {time.time()-t0:.1f}s | dur={dur_s:.2f}s speech=[{ts}..{te}s] ratio={ratio} ok={ok} ({reason}) mid={mid[:12]}", flush=True)
        print(f"  [{sid}] STT: {txt}", flush=True)
        if ok and mid:
            return {"id": sid, "cam": shot["cam"], "file": out_mp4, "audit_mp3": out_mp3, "media_id": mid, "dur": round(dur_s, 2), "speech_start": ts, "speech_end": te, "ratio": ratio, "reason": reason, "stt": txt, "ok": True}
        print(f"[{sid}] Failed gate ({reason}), retrying...", flush=True)
    return {"id": sid, "ok": False, "file": out_mp4, "media_id": mid if 'mid' in locals() else "", "reason": reason if 'reason' in locals() else "failed"}

def gen_broll(b, env):
    bid = b["id"]
    out_mp4 = f"{RAW_DIR}/{bid}.mp4"
    t0 = time.time()
    print(f"[{bid}] Generating 4s B-roll...", flush=True)
    r = subprocess.run(
        ["python3", GEN_PY, "--kind", "video", "--model", "omni-1.2-flash-4s-portrait",
         "--prompt", b["prompt"], "--out", out_mp4],
        env=env, capture_output=True, text=True,
    )
    if r.returncode != 0:
        print(f"[{bid}] ERR: {r.stdout[-200:]} {r.stderr[-200:]}", flush=True)
        return {"id": bid, "ok": False}
    m = re.search(r"MEDIA_ID\s+(\S+)", r.stdout)
    mid = m.group(1) if m else ""
    dur_s = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out_mp4]).decode().strip())
    print(f"[{bid}] Done in {time.time()-t0:.1f}s | dur={dur_s:.2f}s mid={mid[:12]}", flush=True)
    return {"id": bid, "file": out_mp4, "media_id": mid, "dur": round(dur_s, 2), "ok": bool(mid)}

def main():
    env = load_flow_env()
    vibi_key = get_vibi_key()
    t_all = time.time()
    results = {"aroll": {}, "broll": {}}
    with concurrent.futures.ThreadPoolExecutor(max_workers=7) as ex:
        futs = {}
        for i, s in enumerate(AROLL_SHOTS):
            time.sleep(0.4)
            futs[ex.submit(gen_aroll, s, env, vibi_key)] = ("aroll", s["id"])
        for b in BROLL_SHOTS:
            time.sleep(0.4)
            futs[ex.submit(gen_broll, b, env)] = ("broll", b["id"])
        for f in concurrent.futures.as_completed(futs):
            kind, sid = futs[f]
            results[kind][sid] = f.result()
    json.dump(results, open(STATE_JSON, "w"), ensure_ascii=False, indent=2)
    print(f"\n=== ALL 7 STREAMS FINISHED in {time.time()-t_all:.1f}s ===", flush=True)
    for k, v in results["aroll"].items():
        print(f"  AROLL {k}: ok={v.get('ok')} dur={v.get('dur')} speech=[{v.get('speech_start')}..{v.get('speech_end')}] mid={v.get('media_id','')[:12]} ({v.get('reason')})")
    for k, v in results["broll"].items():
        print(f"  BROLL {k}: ok={v.get('ok')} dur={v.get('dur')} mid={v.get('media_id','')[:12]}")

if __name__ == "__main__":
    main()
