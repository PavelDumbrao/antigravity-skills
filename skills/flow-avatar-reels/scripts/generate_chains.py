#!/usr/bin/env python3
"""Generate two seamless 30s Google Flow chains (CAM1 + CAM2) with per-step Vibi STT + stutter gate."""
import argparse
import difflib
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
import uuid
from PIL import Image, ImageDraw

GEN_PY = "/opt/flow2api/scripts/generate.py"
COMMON_SHORT_PREFIX_IGNORE = {
    "пред", "прид", "пере", "прод", "прое", "рабо", "разр", "наст", "силь", "сбор", "собр",
}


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


def dur(path):
    return float(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
            text=True,
        ).strip()
    )


def dims(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", path],
        text=True,
    )
    s = json.loads(out)["streams"][0]
    return int(s["width"]), int(s["height"])


def build_prompt(block, total_blocks):
    is_base = (block["step"] == 0)
    is_final = (block["id"] == total_blocks - 1)
    framing = "waist-up framing" if block["chain"] == "cam1" else "3/4 medium close-up framing"

    hand_rules = (
        "Bare hands with NO rings, NO jewelry, NO watch. "
        "Relaxed natural open-hand conversational gestures kept low near lower chest and stomach "
        "(never raised high near upper chest or chin, never counting on fingers, never holding fingers up stiffly, "
        "keeping upper black turtleneck completely clear), five natural fingers."
    )

    if is_final:
        tail = (
            "[9.0-10s] He finishes speaking cleanly, lowers his hands comfortably, closes his mouth "
            "into a warm confident smile looking directly into the camera with subtle natural breathing. No words."
        )
    else:
        tail = (
            "[8.8-10s] He completes the sentence cleanly with natural eye contact "
            "and continuous subtle motion, seamlessly ready to continue speaking without freezing "
            "and without clasping hands together."
        )

    if is_base:
        return (
            f"In a single continuous shot, no scene cuts. Vertical 9:16. "
            f"Use this image as the starting frame. Keep the exact man, face, bald head, beard, black turtleneck clothing, "
            f"dark studio background, lighting, and {framing} from the image. "
            f"Filmed on a Sony FX3 with a 50mm lens, natural skin texture, locked static camera. "
            f"[0-0.3s] He looks directly into the camera with lively, confident energy and immediately starts speaking. "
            f"[0.3-9.0s] {block['action']}. {hand_rules} "
            f"He speaks at a steady, clear, natural conversational pace, without hesitation or stuttering, in Russian: {block['spoken']} "
            f"{tail} "
            f"Sound: his voice and quiet room tone only. No music, no extra sound effects. "
            f"No subtitles, no captions, no on-screen text, no logos, no watermarks."
        )

    return (
        f"Continue seamlessly in a single continuous shot, no scene cuts, with the exact same man, face, bald head, beard, "
        f"black turtleneck clothing, dark studio background, lighting, and locked static camera. "
        f"Maintain smooth continuous body and hand momentum across 0s with zero jump cuts and zero freeze frames. "
        f"[0-9.0s] {block['action']}. {hand_rules} "
        f"He continues speaking at a steady, clear, natural conversational pace, without hesitation, repeating words, or stuttering, "
        f"with the exact same energetic male voice in Russian: {block['spoken']} "
        f"{tail} "
        f"Sound: his voice and quiet room tone only. No music, no extra sound effects. "
        f"No subtitles, no captions, no on-screen text, no logos, no watermarks."
    )


def run_vibi_stt(wav_path, vibi_key, save_json=None):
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
        res = json.loads(
            urllib.request.urlopen(
                urllib.request.Request(f"https://api.vibi.pro/v1/speech-to-text/{tid}", headers={"xi-api-key": vibi_key, "User-Agent": "vibi-stt/1.0"}),
                timeout=30,
            ).read().decode()
        )
    if save_json:
        json.dump(res, open(save_json, "w"), ensure_ascii=False, indent=2)
    return res


def stt_tail(workdir, mp4_path, tag, step_idx, vibi_key):
    d = dur(mp4_path)
    ss = max(0.0, d - 10.2) if step_idx > 0 else 0.0
    wav = os.path.join(workdir, f"{tag}_tail.wav")
    subprocess.run(
        ["ffmpeg", "-nostdin", "-y", "-v", "error", "-ss", f"{ss:.3f}", "-i", mp4_path, "-vn", "-ac", "1", "-ar", "16000", wav],
        check=True,
    )
    return run_vibi_stt(wav, vibi_key, save_json=os.path.join(workdir, f"{tag}_tail_stt.json"))


def norm(s):
    return re.sub(r"[^a-zа-я0-9 ]+", " ", s.lower().replace("ё", "е"))


def check_speech(spoken, stt_res, must_end):
    r = stt_res.get("result", {})
    stt_text = r.get("text", "").strip()
    words_meta = [w for w in r.get("words", []) if w.get("type", "word") == "word" and w.get("text", "").strip()]

    if re.search(r"\b([а-яё]{2,})-\1", stt_text.lower()):
        return False, 0.0, f"hyphen_stutter:{stt_text}"

    n_ref = norm(spoken).split()
    n_stt = norm(stt_text).split()
    if not n_stt:
        return False, 0.0, "empty"

    ratio = difflib.SequenceMatcher(None, n_ref, n_stt, autojunk=False).ratio()
    tail_zone = " ".join(n_stt[-5:])
    has_end = must_end.lower().replace("ё", "е") in tail_zone

    for n_gram in (1, 2, 3):
        for i in range(len(n_stt) - 2 * n_gram + 1):
            a = n_stt[i:i + n_gram]
            b = n_stt[i + n_gram:i + 2 * n_gram]
            if a == b and (n_gram > 1 or len(a[0]) > 2):
                return False, round(ratio, 3), f"dup{n_gram}:{' '.join(a)}"
    for skip in (2, 3):
        for i in range(len(n_stt) - skip):
            if len(n_stt[i]) >= 4 and n_stt[i] == n_stt[i + skip]:
                return False, round(ratio, 3), f"skip_dup:{n_stt[i]}"

    for i in range(len(n_stt) - 1):
        w1, w2 = n_stt[i], n_stt[i + 1]
        if len(w1) >= 4 and len(w2) >= 5 and w1[:4] == w2[:4] and w1[:4] not in COMMON_SHORT_PREFIX_IGNORE:
            pair_ok = any(n_ref[j] == w1 and n_ref[j + 1] == w2 for j in range(len(n_ref) - 1))
            if not pair_ok:
                return False, round(ratio, 3), f"prefix_stutter:{w1}->{w2}"

    max_gap = max((float(words_meta[i + 1]["start"]) - float(words_meta[i]["end"]) for i in range(len(words_meta) - 1)), default=0.0)
    if max_gap > 1.15:
        return False, round(ratio, 3), f"long_gap:{max_gap:.2f}s"
    if not has_end:
        return False, round(ratio, 3), f"missing_end:{must_end}"
    if len(n_stt) != len(n_ref):
        return False, round(ratio, 3), f"len_mismatch:{len(n_stt)}!={len(n_ref)}"
    if ratio < 0.98:
        return False, round(ratio, 3), f"low_ratio:{ratio:.3f}"
    return True, round(ratio, 3), f"ok(gap={max_gap:.2f}s)"


def make_contact_sheet(workdir, mp4_path, out_jpg, times):
    d = dur(mp4_path)
    tmp = os.path.join(workdir, "tmp_frames")
    os.makedirs(tmp, exist_ok=True)
    cols = 3
    rows = (len(times) + cols - 1) // cols
    cw, ch = 360, 640
    canvas = Image.new("RGB", (cols * cw, rows * ch), (15, 15, 15))
    draw = ImageDraw.Draw(canvas)
    for i, t in enumerate(times):
        t_clamped = min(max(0.05, t), d - 0.05)
        fp = os.path.join(tmp, f"{os.path.basename(mp4_path)}_{i}.jpg")
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-ss", f"{t_clamped:.2f}", "-i", mp4_path, "-frames:v", "1", "-q:v", "2", fp], check=True)
        im = Image.open(fp).resize((cw - 4, ch - 4))
        c, r = i % cols, i // cols
        canvas.paste(im, (c * cw + 2, r * ch + 2))
        draw.text((c * cw + 10, r * ch + 10), f"{t_clamped:.2f}s", fill=(255, 255, 0))
    canvas.save(out_jpg, quality=88)


def run_chain(workdir, state_path, chain_name, blocks, total_blocks, ref_image, env, vibi_key, state, force_from_step=None):
    prev_mid = ""
    for block in blocks:
        s = block["step"]
        key = f"{chain_name}_step{s}"
        out_mp4 = os.path.join(workdir, f"{key}.mp4")

        reuse = (
            (force_from_step is None or s < force_from_step)
            and key in state["steps"]
            and os.path.exists(state["steps"][key]["file"])
        )
        if reuse:
            prev_mid = state["steps"][key]["media_id"]
            print(f"{key} reused (dur={state['steps'][key]['dur']}s, mid={prev_mid[:16]}...)", flush=True)
            continue

        prompt = build_prompt(block, total_blocks)
        ok_step = False
        for attempt in range(3):
            cmd = ["python3", GEN_PY, "--kind", "video", "--prompt", prompt, "--out", out_mp4]
            if s == 0:
                cmd.extend(["--model", "omni-1.2-flash-10s-portrait", "--image", ref_image])
            else:
                cmd.extend(["--model", "omni-1.2-flash-extend-10s-portrait", "--extend", prev_mid])

            print(f"\n>>> {key} (block {block['id']}, attempt {attempt + 1}/3)...", flush=True)
            r = subprocess.run(cmd, env=env, capture_output=True, text=True)
            print(r.stdout.strip(), flush=True)
            if r.stderr.strip():
                print(r.stderr.strip(), file=sys.stderr, flush=True)
            if r.returncode != 0:
                time.sleep(5)
                continue

            m = re.search(r"MEDIA_ID\s+(\S+)", r.stdout)
            mid = m.group(1) if m else ""
            w, h = dims(out_mp4)
            d = dur(out_mp4)
            stt_res = stt_tail(workdir, out_mp4, key, s, vibi_key)
            stt_text = stt_res.get("result", {}).get("text", "").strip()
            ok, ratio, reason = check_speech(block["spoken"], stt_res, block["must_end_with"])
            print(f"{key} QA: res={w}x{h} dur={d:.2f}s ratio={ratio} ok={ok} ({reason})", flush=True)
            if ok and mid:
                state["steps"][key] = {"file": out_mp4, "media_id": mid, "dur": round(d, 2), "ratio": ratio, "reason": reason, "stt": stt_text}
                json.dump(state, open(state_path, "w"), ensure_ascii=False, indent=2)
                prev_mid = mid
                ok_step = True
                break
            print(f"{key} FAILED speech gate ({reason}), retrying...", flush=True)

        if not ok_step:
            sys.exit(f"CHAIN {chain_name} FAILED AT STEP {s}")

    final_mp4 = os.path.join(workdir, f"{chain_name}_step{blocks[-1]['step']}.mp4")
    sheet = os.path.join(workdir, f"{chain_name}_check.jpg")
    make_contact_sheet(workdir, final_mp4, sheet, [1.5, 5.0, 9.5, 10.2, 15.0, 19.5, 20.2, 25.0, 28.5])
    print(f"Saved visual check sheet: {sheet}", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--workdir", required=True)
    p.add_argument("--scenes", default="scenes.json")
    p.add_argument("--chain", choices=["cam1", "cam2", "all"], default="all")
    p.add_argument("--force-step", type=int, default=None)
    args = p.parse_args()

    scenes_path = args.scenes if os.path.isabs(args.scenes) else os.path.join(args.workdir, args.scenes)
    cfg = json.load(open(scenes_path))
    state_path = os.path.join(args.workdir, "chain_state.json")
    state = json.load(open(state_path)) if os.path.exists(state_path) else {"steps": {}}

    env = load_flow_env()
    vibi_key = get_vibi_key()
    total_blocks = len(cfg["blocks"])

    if args.chain in ("cam1", "all"):
        cam1_blocks = [b for b in cfg["blocks"] if b["chain"] == "cam1"]
        run_chain(args.workdir, state_path, "cam1", cam1_blocks, total_blocks, cfg["cam1_ref"], env, vibi_key, state,
                  force_from_step=args.force_step if args.chain == "cam1" else None)

    if args.chain in ("cam2", "all"):
        cam2_blocks = [b for b in cfg["blocks"] if b["chain"] == "cam2"]
        run_chain(args.workdir, state_path, "cam2", cam2_blocks, total_blocks, cfg["cam2_ref"], env, vibi_key, state,
                  force_from_step=args.force_step if args.chain == "cam2" else None)


if __name__ == "__main__":
    main()
