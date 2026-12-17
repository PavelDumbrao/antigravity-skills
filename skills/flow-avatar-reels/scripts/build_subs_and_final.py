#!/usr/bin/env python3
"""Build orphan-free RMS-tightened ASS subtitles, burn final 1080p MP4, extract clean cover & 720p QA copy."""
import argparse
import difflib
import json
import os
import re
import subprocess
import wave
import numpy as np
from PIL import Image, ImageDraw

FONTS_DIR = "/opt/claude-animation-skills/kit/fonts-cyr"
FUNC_WORDS = {
    "в", "во", "на", "с", "со", "к", "ко", "по", "из", "за", "от", "до",
    "для", "без", "при", "о", "об", "обо", "у", "про", "над", "под", "через",
    "и", "а", "но", "или", "да", "что", "как", "если", "когда", "чтобы", "не", "ни",
    "всё", "все", "их", "его", "её", "тут", "так", "уже",
}


def load_rms_envelope(wav_path, step=0.02):
    tmp16 = "/tmp/far_rms_16k.wav"
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", wav_path, "-vn", "-ac", "1", "-ar", "16000", tmp16], check=True)
    w = wave.open(tmp16)
    sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float)
    hop = int(step * sr)
    rms = [float(np.sqrt(np.mean(x[i:i + hop] ** 2))) for i in range(0, len(x) - hop + 1, hop)]
    return np.array(rms), step


def tighten_with_rms(timings, rms, step, seam_t, cam1_token_count):
    n_bins = len(rms)
    thr_on, thr_off = 250.0, 220.0
    out = []
    for idx, (s, e) in enumerate(timings):
        b0 = max(0, min(n_bins - 1, int(s / step)))
        b1 = max(b0, min(n_bins - 1, int(e / step)))
        ns = s
        while b0 < b1 and rms[b0] < thr_on and (e - (b0 + 1) * step) > 0.12:
            b0 += 1
            ns = b0 * step
        ne = e
        while b1 > b0 + 2 and rms[b1] < thr_off and rms[b1 - 1] < thr_off and rms[b1 - 2] < thr_off:
            b1 -= 1
            ne = (b1 + 1) * step
        while b1 > b0 and rms[b1] < thr_off and (b1 * step - ns) > 0.12:
            b1 -= 1
            ne = (b1 + 1) * step
        for b in range(b0 + 7, b1 - 1):
            if rms[b] < thr_off and rms[b + 1] < thr_off and rms[b + 2] < thr_off:
                ne = min(ne, b * step)
                break
        if idx < cam1_token_count:
            ns = min(ns, seam_t - 0.10)
            ne = min(ne, seam_t - 0.02)
        else:
            ns = max(ns, seam_t + 0.02)
            ne = max(ne, ns + 0.10)
        out.append([round(ns, 3), round(max(ns + 0.08, ne), 3)])
    return out


def norm_tok(s):
    return re.sub(r"[^a-zа-я0-9]+", "", s.lower().replace("ё", "е"))


def align_words(display_tokens, stt_words):
    d_norms = [norm_tok(t) for t in display_tokens]
    s_norms = [norm_tok(w["text"]) for w in stt_words]
    sm = difflib.SequenceMatcher(None, d_norms, s_norms, autojunk=False)
    aligned = [None] * len(display_tokens)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                w = stt_words[j1 + k]
                aligned[i1 + k] = [float(w["start"]), float(w["end"])]
        elif tag == "replace" and (j2 - j1) > 0 and (i2 - i1) > 0:
            t_start, t_end = float(stt_words[j1]["start"]), float(stt_words[j2 - 1]["end"])
            n = i2 - i1
            dt = (t_end - t_start) / n
            for k in range(n):
                aligned[i1 + k] = [t_start + k * dt, t_start + (k + 1) * dt]
    n = len(aligned)
    for i in range(n):
        if aligned[i] is None:
            prev_t = aligned[i - 1][1] if i > 0 and aligned[i - 1] else 0.0
            j = i + 1
            while j < n and aligned[j] is None:
                j += 1
            next_t = aligned[j][0] if j < n else prev_t + 0.35 * (j - i)
            cnt = j - i
            step = max(0.08, (next_t - prev_t) / cnt)
            for k in range(cnt):
                aligned[i + k] = [prev_t + k * step, prev_t + (k + 1) * step]
    return aligned


def group_tokens_no_orphans(tokens, raw_timings):
    """Split on raw_gap > 0.45s or sentence ends, then merge any 1-word mid-sentence orphans."""
    groups, cur = [], []
    for i, tok in enumerate(tokens):
        if cur:
            prev_i = cur[-1]
            raw_gap = raw_timings[i][0] - raw_timings[prev_i][1]
            cand_text = " ".join(tokens[x] for x in cur + [i])
            if raw_gap > 0.45:
                groups.append(cur)
                cur = [i]
            elif len(cur) >= 3 or len(cand_text) > 22:
                if len(cur) >= 2 and norm_tok(tokens[cur[-1]]) in FUNC_WORDS and raw_gap <= 0.25:
                    moved = cur.pop()
                    groups.append(cur)
                    cur = [moved, i]
                else:
                    groups.append(cur)
                    cur = [i]
            else:
                cur.append(i)
        else:
            cur = [i]
        if tok.endswith((".", "!", "?")):
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)

    merged = True
    while merged:
        merged = False
        for gi, g in enumerate(groups):
            if len(g) != 1:
                continue
            wi = g[0]
            tok = tokens[wi]
            is_func = norm_tok(tok) in FUNC_WORDS
            ends_sent = tok.endswith((".", "!", "?"))
            prev_ends = gi > 0 and tokens[groups[gi - 1][-1]].endswith((".", "!", "?"))
            can_next = (gi + 1 < len(groups)) and not ends_sent
            can_prev = (gi > 0) and not prev_ends
            if can_next and (is_func or not can_prev):
                groups[gi + 1] = [wi] + groups[gi + 1]
                groups.pop(gi)
                merged = True
                break
            elif can_prev:
                groups[gi - 1] = groups[gi - 1] + [wi]
                groups.pop(gi)
                merged = True
                break
            elif gi > 0 and len(groups[gi - 1]) >= 2 and not tokens[groups[gi - 1][-1]].endswith((".", "!", "?")):
                moved = groups[gi - 1].pop()
                groups[gi] = [moved, wi]
                merged = True
                break

    balanced = []
    for g in groups:
        if len(g) == 4 and len(" ".join(tokens[x] for x in g)) > 23:
            balanced.extend([g[:2], g[2:]])
        elif len(g) >= 5:
            mid = len(g) // 2
            balanced.extend([g[:mid], g[mid:]])
        else:
            balanced.append(g)
    return balanced


def fmt_ass_time(sec):
    cs = int(round(max(0.0, sec) * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def build_ass(display_tokens, timings, raw_timings, total_dur, seam_t, cam1_token_count, margin_v):
    g1 = group_tokens_no_orphans(display_tokens[:cam1_token_count], raw_timings[:cam1_token_count])
    g2 = group_tokens_no_orphans(display_tokens[cam1_token_count:], raw_timings[cam1_token_count:])
    groups = [(g, True) for g in g1] + [([x + cam1_token_count for x in g], False) for g in g2]
    orphans = [g for g, _ in groups if len(g) == 1]
    print(f"Subtitle groups: {len(groups)}, 1-word orphans: {len(orphans)}", flush=True)

    header = f"""[Script Info]
Title: Flow Avatar Reels
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Montserrat,56,&H00FFFFFF,&H0066E0FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3.5,2,2,60,60,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for g_pos, (g_idx, is_c1) in enumerate(groups):
        g_start = timings[g_idx[0]][0]
        g_end = timings[g_idx[-1]][1] + 0.08
        if g_pos + 1 < len(groups):
            g_end = min(g_end, timings[groups[g_pos + 1][0][0]][0])
        g_end = min(g_end, seam_t - 0.02) if is_c1 else g_end
        if not is_c1:
            g_start = max(g_start, seam_t + 0.02)
        g_end = min(g_end, total_dur - 0.05)
        if g_end <= g_start:
            g_end = g_start + 0.12
        for k, wi in enumerate(g_idx):
            ev_s = max(g_start, g_start if k == 0 else timings[wi][0])
            ev_e = min(g_end, timings[wi][1] + 0.06) if k + 1 == len(g_idx) else min(timings[g_idx[k + 1]][0], timings[wi][1] + 0.08)
            ev_e = min(g_end, max(ev_s + 0.04, ev_e))
            parts = [("{\\c&H66E0FF&}" + display_tokens[w_idx] + "{\\c&HFFFFFF&}") if m == k else display_tokens[w_idx] for m, w_idx in enumerate(g_idx)]
            events.append(f"Dialogue: 0,{fmt_ass_time(ev_s)},{fmt_ass_time(ev_e)},Default,,0,0,0,,{' '.join(parts)}")
            if k + 1 < len(g_idx) and ev_e < timings[g_idx[k + 1]][0]:
                pass_end = min(g_end, timings[g_idx[k + 1]][0])
                if pass_end > ev_e + 0.02:
                    events.append(f"Dialogue: 0,{fmt_ass_time(ev_e)},{fmt_ass_time(pass_end)},Default,,0,0,0,,{' '.join(display_tokens[w_idx] for w_idx in g_idx)}")
    return header + "\n".join(events) + "\n"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--workdir", required=True)
    p.add_argument("--scenes", default="scenes.json")
    p.add_argument("--master", default="master_1080p.mp4")
    p.add_argument("--audio", default="master_pavel_14lufs.wav")
    p.add_argument("--stt", default="final_stt.json")
    p.add_argument("--info", default="master_info.json")
    p.add_argument("--out", default="final_1080p.mp4")
    p.add_argument("--qa-out", default="qa_720p.mp4")
    p.add_argument("--margin-v", type=int, default=650)
    args = p.parse_args()

    w = args.workdir
    jpath = lambda x: x if os.path.isabs(x) else os.path.join(w, x)
    cfg = json.load(open(jpath(args.scenes)))
    info = json.load(open(jpath(args.info)))
    seam_t, total_dur = float(info["cam1_cam2_seam"]), float(info["total_dur"])

    cam1_tokens = " ".join(b["display"] for b in cfg["blocks"] if b["chain"] == "cam1").split()
    cam2_tokens = " ".join(b["display"] for b in cfg["blocks"] if b["chain"] == "cam2").split()
    display_tokens = cam1_tokens + cam2_tokens

    stt_words = [x for x in json.load(open(jpath(args.stt))).get("result", {}).get("words", []) if x.get("type", "word") == "word" and x.get("text", "").strip()]
    raw_timings = align_words(display_tokens, stt_words)
    rms, step = load_rms_envelope(jpath(args.audio), step=0.02)
    timings = tighten_with_rms(raw_timings, rms, step, seam_t, len(cam1_tokens))

    ass_path = os.path.join(w, "subs.ass")
    open(ass_path, "w", encoding="utf-8").write(build_ass(display_tokens, timings, raw_timings, total_dur, seam_t, len(cam1_tokens), args.margin_v))

    final_mp4 = jpath(args.out)
    subprocess.run(
        [
            "ffmpeg", "-nostdin", "-y", "-v", "error", "-i", jpath(args.master), "-i", jpath(args.audio),
            "-filter_complex", f"[0:v]subtitles={ass_path}:fontsdir={FONTS_DIR}[v];[1:a]apad=whole_dur={total_dur:.4f},atrim=duration={total_dur:.4f}[a]",
            "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", "30",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final_mp4,
        ],
        check=True,
    )

    qa_mp4 = jpath(args.qa_out)
    subprocess.run(
        ["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", final_mp4, "-vf", "scale=720:1280:flags=lanczos", "-r", "30",
         "-c:v", "libx264", "-crf", "24", "-preset", "fast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", qa_mp4],
        check=True,
    )
    qa2_dir = os.path.join(w, "qa2_dir")
    os.makedirs(qa2_dir, exist_ok=True)
    qa2_mp4 = os.path.join(qa2_dir, os.path.basename(qa_mp4))
    if os.path.exists(qa2_mp4):
        os.remove(qa2_mp4)
    os.link(qa_mp4, qa2_mp4)
    print("DONE:", final_mp4, qa_mp4, flush=True)


if __name__ == "__main__":
    main()
