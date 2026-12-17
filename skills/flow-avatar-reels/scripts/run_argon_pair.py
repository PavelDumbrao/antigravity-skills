#!/usr/bin/env python3
"""Run 2 parallel Google Gemini 4 Argon QA sessions on isolated dirs (-w1 & -w2) via native read_file."""
import argparse
import os
import subprocess
import time


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--workdir", required=True)
    p.add_argument("--video", required=True, help="Video filename present in workdir AND workdir/qa2_dir")
    p.add_argument("--tag", default="argon_qa")
    p.add_argument("--w1", type=int, default=1)
    p.add_argument("--w2", type=int, default=8)
    p.add_argument("--timeout", type=int, default=420)
    args = p.parse_args()

    w = args.workdir
    print("agy-watch --running:\n" + subprocess.check_output(["agy-watch", "--running"], text=True).strip(), flush=True)

    prompt_1 = (
        f"Inspect the video {args.video} directly using read_file (it reads both video and audio natively). "
        "Do NOT spawn subagents and do NOT run scripts to extract bulk contact sheets or waveforms — inspect the video directly with read_file. "
        "(At most 1 quick targeted ffmpeg single-frame check ONLY if you spot something uncertain.) "
        "Perform a strict visual continuity and AI-slop audit for this vertical 9:16 Reels video (~60s): "
        "1. Extra fingers, extra hands, distorted anatomy, or spontaneous rings/watches/jewelry appearing or disappearing. "
        "2. Internal jump-cuts, hand/body teleports, or freeze-frames around ~10s, ~20s, ~40s, ~50s, and on the camera cut around ~30s. "
        "3. Abrupt lighting/color shift on the camera angle change around ~30s. "
        "4. Subtitles overlapping the speaker's chin, mouth, or hands/fingers, or lingering on screen during pauses. "
        "Return ONLY valid JSON with MM:SS-MM:SS timestamps: "
        '{"verdict": "PASS|NEEDS_FIX|FAIL", "summary": "...", '
        '"issues": [{"ts": "MM:SS-MM:SS", "severity": "CRITICAL|MAJOR|MINOR", "category": "...", "description": "..."}]}'
    )

    prompt_2 = (
        f"Inspect the video {args.video} directly using read_file (it decodes both video and audio natively). "
        "Do NOT spawn subagents and do NOT run scripts to slice audio or video — evaluate the full video directly with read_file as an independent blind QA reviewer. "
        "Audit end-to-end: "
        "1. Russian voiceover clarity, stutters, unintended word repetitions or echoes, clipped word endings, unnatural pauses or breathing clicks. "
        "2. Lip-sync alignment with the speaker's mouth across the whole ~60s clip. "
        "3. Burned-in karaoke subtitles: spelling/typos, Cyrillic accuracy, karaoke highlight sync with spoken words, disappearing promptly in pauses, zero hand/face overlap. "
        "4. Overall visual realism and readiness to publish on Instagram Reels / Telegram. "
        "Return ONLY valid JSON with MM:SS-MM:SS timestamps: "
        '{"verdict": "PASS|NEEDS_FIX|FAIL", "summary": "...", '
        '"issues": [{"ts": "MM:SS-MM:SS", "severity": "CRITICAL|MAJOR|MINOR", "category": "...", "description": "..."}]}'
    )

    out1, err1 = os.path.join(w, f"{args.tag}_1.json"), os.path.join(w, f"{args.tag}_1.err")
    out2, err2 = os.path.join(w, f"{args.tag}_2.json"), os.path.join(w, f"{args.tag}_2.err")

    cmd1 = ["agy-worker", "-w", str(args.w1), "-d", w, "--no-failover", "-m", "gemini-pro-orchestrator-argon", "-n", "-t", str(args.timeout), "-p", prompt_1]
    cmd2 = ["agy-worker", "-w", str(args.w2), "-d", os.path.join(w, "qa2_dir"), "--no-failover", "-m", "gemini-pro-orchestrator-argon", "-n", "-t", str(args.timeout), "-p", prompt_2]

    t0 = time.time()
    f1_o, f1_e = open(out1, "w"), open(err1, "w")
    f2_o, f2_e = open(out2, "w"), open(err2, "w")
    p1 = subprocess.Popen(cmd1, stdout=f1_o, stderr=f1_e)
    p2 = subprocess.Popen(cmd2, stdout=f2_o, stderr=f2_e)
    rc1, rc2 = p1.wait(), p2.wait()
    f1_o.close(); f1_e.close(); f2_o.close(); f2_e.close()
    print(f"Finished in {time.time() - t0:.1f}s: w{args.w1} rc={rc1}, w{args.w2} rc={rc2}", flush=True)

    for tag, op, ep in ((f"w{args.w1}", out1, err1), (f"w{args.w2}", out2, err2)):
        print(f"\n=== {tag} ({op}) ===", flush=True)
        print(open(op).read().strip() or "(EMPTY STDOUT)", flush=True)
        err = open(ep).read().strip()
        if err:
            print(f"[{tag} stderr]: {err[-400:]}", flush=True)


if __name__ == "__main__":
    main()
