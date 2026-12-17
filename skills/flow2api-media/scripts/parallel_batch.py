#!/usr/bin/env python3
"""Parallel Hybrid Batch Engine for 60s 1080p videos (Google Flow 10x + Google Vids Nx).

Runs Flow (flow2api :8030) and Vids (vids2api :8031) concurrently with zero head-of-line blocking:
  - Stage 0 (optional): parallel Nano Banana 3 2K keyframes (0 credits, up to 10 threads).
  - Lane A (flow2api): 7-10 parallel Omni 1.2 Flash / Veo streams with launch jitter,
    multi-take expansion ("takes": 2), atomic native extend chains, and STREAMING
    as-completed 1080p promotion (Flow p0UkFb -> FlashVSR ZeroGPU -> ffmpeg lanczos)
    the instant each clip finishes (never waits for slower clips!).
  - Lane B (vids2api): N parallel lanes matching ready Google Vids accounts in pool
    (1 account = 1 locked lane, 2 accounts = 2 parallel 1080p lanes, auto-detected),
    with atomic base -> extend -> upscale chaining so active Vids document source_id
    is never clobbered, plus automatic Retry-After backoff on HTTP 429 busy.
  - Auto-spillover: if flow2api has 0 active tokens (expired cookie) and
    "spill_to_vids": true is set, jobs transparently spill to vids2api native 1080p.

Usage (best run directly on Hostinger VPS, 0 load on Mac):
  python3 parallel_batch.py --preflight
  python3 parallel_batch.py --spec batch.json --dry-run
  python3 parallel_batch.py --spec batch.json
"""
from __future__ import annotations

import argparse
import base64
import concurrent.futures
import json
import os
import sqlite3
import subprocess
import sys
import threading
import time
import tomllib
import urllib.error
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import generate as f2a_gen  # reuse battle-tested Flow + 1080p upscale cascade


def load_flow_credentials() -> tuple[str, str]:
    url = os.environ.get("FLOW2API_URL", "http://127.0.0.1:8030").rstrip("/")
    key = os.environ.get("FLOW2API_API_KEY", "")
    if not key:
        for env_path in (Path("/opt/flow2api/.secrets.env"), HERE / "f2a.env"):
            if env_path.exists():
                for line in env_path.read_text().splitlines():
                    if line.startswith("FLOW2API_API_KEY="):
                        key = line.split("=", 1)[1].strip().strip("'\"")
                    elif line.startswith("FLOW2API_URL=") and "FLOW2API_URL" not in os.environ:
                        url = line.split("=", 1)[1].strip().strip("'\"").rstrip("/")
                if key:
                    break
    return url, key


def load_vids_credentials() -> tuple[str, str]:
    url = os.environ.get("VIDS2API_URL", "http://127.0.0.1:8031").rstrip("/")
    key = os.environ.get("VIDS2API_API_KEY", "")
    if not key:
        toml_p = Path("/opt/vids2api/config/setting.toml")
        if toml_p.exists():
            key = tomllib.load(toml_p.open("rb")).get("global", {}).get("api_key", "")
    if not key:
        sec_p = Path("/opt/vids2api/.secrets.env")
        if sec_p.exists():
            for line in sec_p.read_text().splitlines():
                if line.startswith("VIDS2API_API_KEY="):
                    key = line.split("=", 1)[1].strip().strip("'\"")
    return url, key


def preflight_status(flow_url: str, vids_url: str) -> dict:
    info = {
        "flow": {"up": False, "active_tokens": 0, "detail": None},
        "vids": {"up": False, "ready_accounts": 0, "quota_video_sec": 0, "detail": None},
    }
    try:
        with urllib.request.urlopen(flow_url + "/health", timeout=5) as r:
            d = json.loads(r.read().decode())
            info["flow"] = {
                "up": bool(d.get("backend_running", True)),
                "active_tokens": int(d.get("active_tokens") or 0),
                "tokens_expired": int(d.get("tokens_expired") or 0),
                "captcha_method": d.get("captcha_method"),
            }
    except Exception as exc:
        info["flow"]["detail"] = str(exc)

    vids_db = Path("/opt/vids2api/data/vids2api.db")
    if vids_db.exists():
        try:
            c = sqlite3.connect(f"file:{vids_db}?mode=ro", uri=True)
            rows = c.execute(
                "select status, quota_video_available from accounts where video_enabled=1"
            ).fetchall()
            ready = [r for r in rows if r[0] == "ready" and (r[1] or 0) > 0]
            info["vids"]["ready_accounts"] = len(ready)
            info["vids"]["quota_video_sec"] = sum(int(r[1] or 0) for r in ready)
            info["vids"]["up"] = True
        except Exception as exc:
            info["vids"]["detail"] = str(exc)
    if not info["vids"]["up"]:
        try:
            with urllib.request.urlopen(vids_url + "/health", timeout=5) as r:
                d = json.loads(r.read().decode())
                info["vids"]["up"] = True
                info["vids"]["ready_accounts"] = max(1, int(d.get("ready_accounts") or 1))
        except Exception as exc:
            info["vids"]["detail"] = str(exc)
    return info


def probe_duration(path: str) -> float:
    try:
        out = subprocess.check_output(
            [
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "csv=p=0", path,
            ],
            stderr=subprocess.DEVNULL,
        ).decode().strip()
        return round(float(out), 2)
    except Exception:
        return 0.0


def vids_request(vids_url: str, vids_key: str, method: str, path: str, body=None, extra_headers=None, timeout=300):
    headers = {"Authorization": "Bearer " + vids_key}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(vids_url + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ct = resp.headers.get("Content-Type", "")
            raw = resp.read()
            return resp.getcode(), (json.loads(raw) if "json" in ct else raw), dict(resp.headers)
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = {"raw": raw[:400].decode("utf-8", "replace")}
        return e.code, parsed, dict(e.headers or {})


def vids_generate_video_step(vids_url: str, vids_key: str, payload: dict, out_path: str, timeout: int = 900) -> str:
    """Submit and poll a single vids2api video step; retries automatically on HTTP 429 busy."""
    for attempt in range(12):
        idem = {"Idempotency-Key": f"pb-{payload.get('mode','v')}-{uuid.uuid4().hex[:14]}"}
        code, d, hdrs = vids_request(vids_url, vids_key, "POST", "/v1/videos", payload, idem, timeout=300)
        if code == 429:
            retry_after = int(hdrs.get("Retry-After") or hdrs.get("retry-after") or 15)
            wait = min(max(5, retry_after), 30)
            print(f"[vids] busy (429), waiting {wait}s (attempt {attempt+1}/12)...", file=sys.stderr, flush=True)
            time.sleep(wait)
            continue
        break
    if code not in (200, 202) or not isinstance(d, dict):
        raise RuntimeError(f"vids2api submit HTTP {code}: {str(d)[:400]}")

    vid_id = d.get("id")
    status = d.get("status")
    t0 = time.time()
    while vid_id and status not in ("completed", "failed", "error") and (time.time() - t0) < timeout:
        time.sleep(1.5)
        _, d_poll, _ = vids_request(vids_url, vids_key, "GET", f"/v1/videos/{vid_id}", timeout=120)
        if isinstance(d_poll, dict):
            d = d_poll
            status = d.get("status")
    if status != "completed" or not d.get("content_url"):
        raise RuntimeError(f"vids2api job {vid_id} ended with status={status}: {str(d.get('error') or d)[:400]}")
    c_dl, raw_mp4, _ = vids_request(vids_url, vids_key, "GET", d["content_url"], timeout=300)
    if c_dl != 200 or not isinstance(raw_mp4, (bytes, bytearray)):
        raise RuntimeError(f"vids2api download HTTP {c_dl}")
    Path(out_path).write_bytes(raw_mp4)
    return str(vid_id)


class ParallelHybridOrchestrator:
    def __init__(self, spec: dict, flow_url: str, flow_key: str, vids_url: str, vids_key: str, preflight: dict):
        self.spec = spec
        self.flow_url = flow_url
        self.flow_key = flow_key
        self.vids_url = vids_url
        self.vids_key = vids_key
        self.preflight = preflight

        self.out_dir = Path(spec.get("out_dir", "./out_batch")).resolve()
        self.out_dir.mkdir(parents=True, exist_ok=True)

        flow_conc = int(spec.get("flow_concurrency", 10))
        vids_conc_cfg = spec.get("vids_concurrency", "auto")
        if vids_conc_cfg == "auto":
            vids_conc = max(1, int(preflight["vids"].get("ready_accounts") or 1))
        else:
            vids_conc = max(1, int(vids_conc_cfg))

        self.flow_sem = threading.Semaphore(flow_conc)
        self.vids_sem = threading.Semaphore(vids_conc)
        self.flashvsr_sem = threading.Semaphore(int(spec.get("flashvsr_concurrency", 2)))
        self.ffmpeg_sem = threading.Semaphore(int(spec.get("ffmpeg_concurrency", 3)))
        self.jitter_sec = float(spec.get("jitter_sec", 0.35))
        self.default_upscale = spec.get("upscale", "1080p")
        self.default_upscale_method = spec.get("upscale_method", "auto")
        self.spill_to_vids = bool(spec.get("spill_to_vids", False))
        self.vids_conc = vids_conc
        self.flow_conc = flow_conc

    def expand_jobs(self) -> tuple[list[dict], list[dict]]:
        """Split into Stage-0 image jobs and Stage-1 video jobs (expanding multi-takes)."""
        img_jobs = []
        vid_jobs = []
        for raw in self.spec.get("jobs", []):
            engine = raw.get("engine", "flow").lower()
            if engine == "flow_image":
                img_jobs.append(dict(raw))
                continue
            takes = max(1, int(raw.get("takes", 1)))
            for t_idx in range(1, takes + 1):
                item = dict(raw)
                base_id = item["id"]
                item["scene_id"] = base_id
                item["take"] = t_idx
                item["id"] = f"{base_id}__t{t_idx}" if takes > 1 else base_id
                vid_jobs.append(item)
        return img_jobs, vid_jobs

    def run_image_job(self, idx: int, job: dict) -> dict:
        t0 = time.time()
        jid = job["id"]
        ext = job.get("ext", ".jpg")
        out_path = str(self.out_dir / f"{jid}{ext}")
        if idx > 0 and self.jitter_sec > 0:
            time.sleep(min(idx * 0.15, 2.0))
        with self.flow_sem:
            url, _ = f2a_gen.call_flow_completion(
                api=self.flow_url,
                key=self.flow_key,
                model=job.get("model", "gemini-nano-banana-3-portrait-2k"),
                prompt=job["prompt"],
                images=job.get("images", []),
                extend_id="",
                upsample_id="",
                timeout=int(job.get("timeout", 180)),
                gen_retries=int(job.get("gen_retries", 2)),
            )
            data = f2a_gen.download_with_retries(url, attempts=4)
            Path(out_path).write_bytes(data)
        return {
            "id": jid,
            "kind": "image",
            "engine": "flow_image",
            "status": "ok",
            "file": out_path,
            "bytes": len(data),
            "wall_s": round(time.time() - t0, 2),
        }

    def _upscale_streaming(self, video_path: str, tier: str, method: str, is_portrait: bool, media_id: str, timeout: int) -> tuple[str, str]:
        """Streaming 1080p promotion immediately after a single Flow clip finishes."""
        w, h = f2a_gen.probe_video_dims(video_path)
        if w and h:
            is_portrait = h > w
        target_w, target_h, min_short = f2a_gen.target_dims_for_upscale(tier, is_portrait)
        if min(w, h) >= min_short:
            return "already_target", media_id

        # 1) Native Flow p0UkFb runs concurrently on Google's backend (uses flow_sem)
        if method in ("auto", "flow") and media_id and self.flow_key:
            orient = "portrait" if is_portrait else "landscape"
            up_model = f"omni-1.2-flash-upscale-{tier}-{orient}"
            try:
                with self.flow_sem:
                    up_url, up_txt = f2a_gen.call_flow_completion(
                        api=self.flow_url,
                        key=self.flow_key,
                        model=up_model,
                        prompt="upscale",
                        images=[],
                        extend_id="",
                        upsample_id=media_id,
                        timeout=timeout,
                        gen_retries=2,
                    )
                    up_bytes = f2a_gen.download_with_retries(up_url, attempts=4)
                tmp_p = video_path + ".flow1080.mp4"
                Path(tmp_p).write_bytes(up_bytes)
                uw, uh = f2a_gen.probe_video_dims(tmp_p)
                if min(uw, uh) >= min_short:
                    os.replace(tmp_p, video_path)
                    import re
                    m = re.search(r"data-media-id=['\"]([^'\"]+)['\"]", up_txt)
                    return "flow_p0UkFb", (m.group(1) if m else media_id)
                os.unlink(tmp_p)
            except Exception as exc:
                print(f"[{Path(video_path).stem}] Flow p0UkFb fallback ({exc})", file=sys.stderr, flush=True)
                if method == "flow":
                    raise

        # 2) FlashVSR+ ZeroGPU bounded by flashvsr_sem
        if method in ("auto", "flashvsr") and tier == "1080p":
            with self.flashvsr_sem:
                if f2a_gen.run_flashvsr_upscale(video_path, video_path, target_w, target_h):
                    uw, uh = f2a_gen.probe_video_dims(video_path)
                    if min(uw, uh) >= min_short:
                        return "flashvsr_zerogpu", media_id
            if method == "flashvsr":
                raise RuntimeError("FlashVSR upscale failed")

        # 3) Local ffmpeg Lanczos bounded by ffmpeg_sem (-threads 2 inside)
        if method in ("auto", "ffmpeg"):
            with self.ffmpeg_sem:
                if f2a_gen.run_ffmpeg_lanczos_upscale(video_path, video_path, target_w, target_h):
                    return "ffmpeg_lanczos", media_id
            if method == "ffmpeg":
                raise RuntimeError("ffmpeg upscale failed")

        raise RuntimeError(f"Upscale failed for {video_path}")

    def run_video_job(self, idx: int, job: dict) -> dict:
        t0 = time.time()
        jid = job["id"]
        engine = job.get("engine", "flow").lower()
        out_path = str(self.out_dir / f"{jid}.mp4")
        timeout = int(job.get("timeout", 1500))

        # Auto-spillover if Flow session is currently expired and spill_to_vids is enabled
        if engine == "flow" and self.preflight["flow"]["active_tokens"] == 0 and self.spill_to_vids:
            print(f"[{jid}] flow2api has 0 active tokens -> spilling over to vids2api 1080p lane", file=sys.stderr, flush=True)
            engine = "vids"

        if engine == "vids":
            if not self.vids_key:
                raise RuntimeError("VIDS2API_API_KEY not found")
            size = job.get("size")
            if not size:
                is_port = "landscape" not in job.get("model", "").lower()
                size = "1080x1920" if is_port else "1920x1080"
            mode = job.get("mode")
            imgs = job.get("images", [])
            if not mode:
                mode = "animate" if len(imgs) == 1 else ("ingredients" if len(imgs) > 1 else "text")
            secs = int(job.get("seconds", 8))
            payload = {
                "model": "vids-video",
                "mode": mode,
                "prompt": job["prompt"],
                "seconds": secs,
                "size": size,
            }
            if mode == "animate" and imgs:
                payload["image_base64"] = base64.b64encode(Path(imgs[0]).read_bytes()).decode()
            elif mode == "ingredients" and imgs:
                payload["images_base64"] = [base64.b64encode(Path(p).read_bytes()).decode() for p in imgs]

            # Hold vids_sem across base + extends + upscale so source_id in active Vids doc never collides!
            phase_ms = {}
            t_gen = time.time()
            with self.vids_sem:
                src_id = vids_generate_video_step(self.vids_url, self.vids_key, payload, out_path, timeout=timeout)
                for ex in job.get("extends", []):
                    ex_payload = {
                        "model": "vids-video",
                        "mode": "extend",
                        "prompt": ex["prompt"],
                        "seconds": int(ex.get("seconds", 6)),
                        "size": size,
                        "source_id": src_id,
                    }
                    src_id = vids_generate_video_step(self.vids_url, self.vids_key, ex_payload, out_path, timeout=timeout)
                phase_ms["generate_and_download_ms"] = int((time.time() - t_gen) * 1000)
                t_up = time.time()
                w, h = f2a_gen.probe_video_dims(out_path)
                if min(w, h) < 1050 and job.get("upscale", self.default_upscale) == "1080p":
                    up_size = "1080x1920" if h >= w else "1920x1080"
                    up_payload = {
                        "model": "vids-video",
                        "mode": "upscale",
                        "prompt": job["prompt"],
                        "seconds": max(3, min(10, round(probe_duration(out_path) or secs))),
                        "size": up_size,
                        "source_id": src_id,
                    }
                    src_id = vids_generate_video_step(self.vids_url, self.vids_key, up_payload, out_path, timeout=timeout)
                    phase_ms["upscale_ms"] = int((time.time() - t_up) * 1000)
                else:
                    phase_ms["upscale_ms"] = 0

            t_pr = time.time()
            w, h = f2a_gen.probe_video_dims(out_path)
            dur_s = probe_duration(out_path)
            phase_ms["probe_ms"] = int((time.time() - t_pr) * 1000)
            return {
                "id": jid,
                "scene_id": job.get("scene_id", jid),
                "take": job.get("take", 1),
                "engine": "vids",
                "status": "ok",
                "file": out_path,
                "res": f"{w}x{h}",
                "duration_s": dur_s,
                "source_id": src_id,
                "upscale_method": "native_vids_1080p",
                "phase_ms": phase_ms,
                "wall_s": round(time.time() - t0, 2),
            }

        # Flow lane (parallel generation + atomic extend + streaming as-completed upscale)
        if not self.flow_key:
            raise RuntimeError("FLOW2API_API_KEY not found")
        if idx > 0 and self.jitter_sec > 0:
            time.sleep(min(idx * self.jitter_sec, 4.5))

        model = job.get("model", "omni-1.2-flash-8s-portrait")
        is_portrait = "portrait" in model.lower()
        phase_ms = {"jitter_ms": int((time.time() - t0) * 1000)}
        import re
        with self.flow_sem:
            t_gen = time.time()
            url, txt = f2a_gen.call_flow_completion(
                api=self.flow_url,
                key=self.flow_key,
                model=model,
                prompt=job["prompt"],
                images=job.get("images", []),
                extend_id=job.get("extend", ""),
                upsample_id="",
                timeout=timeout,
                gen_retries=int(job.get("gen_retries", 2)),
            )
            phase_ms["flow_generate_ms"] = int((time.time() - t_gen) * 1000)
            t_dl = time.time()
            data = f2a_gen.download_with_retries(url, attempts=4)
            Path(out_path).write_bytes(data)
            phase_ms["download_ms"] = int((time.time() - t_dl) * 1000)
            m = re.search(r"data-media-id=['\"]([^'\"]+)['\"]", txt)
            media_id = m.group(1) if m else ""

            for ex in job.get("extends", []):
                if not media_id:
                    raise RuntimeError(f"[{jid}] cannot extend without MEDIA_ID")
                ex_orient = "portrait" if is_portrait else "landscape"
                ex_secs = int(ex.get("seconds", 4))
                ex_model = ex.get("model") or f"omni-1.2-flash-extend-{ex_secs}s-{ex_orient}"
                t_ex = time.time()
                url, txt = f2a_gen.call_flow_completion(
                    api=self.flow_url,
                    key=self.flow_key,
                    model=ex_model,
                    prompt=ex["prompt"],
                    images=[],
                    extend_id=media_id,
                    upsample_id="",
                    timeout=timeout,
                    gen_retries=2,
                )
                data = f2a_gen.download_with_retries(url, attempts=4)
                Path(out_path).write_bytes(data)
                phase_ms["extend_ms"] = phase_ms.get("extend_ms", 0) + int((time.time() - t_ex) * 1000)
                m = re.search(r"data-media-id=['\"]([^'\"]+)['\"]", txt)
                media_id = m.group(1) if m else media_id

        # Immediately stream into 1080p upscale without waiting for other clips!
        upscale_tier = job.get("upscale", self.default_upscale)
        upscale_method_used = "none"
        t_up = time.time()
        if upscale_tier and upscale_tier != "none":
            upscale_method_used, media_id = self._upscale_streaming(
                video_path=out_path,
                tier=upscale_tier,
                method=job.get("upscale_method", self.default_upscale_method),
                is_portrait=is_portrait,
                media_id=media_id,
                timeout=timeout,
            )
        phase_ms["upscale_ms"] = int((time.time() - t_up) * 1000)

        t_pr = time.time()
        w, h = f2a_gen.probe_video_dims(out_path)
        dur_s = probe_duration(out_path)
        phase_ms["probe_ms"] = int((time.time() - t_pr) * 1000)
        return {
            "id": jid,
            "scene_id": job.get("scene_id", jid),
            "take": job.get("take", 1),
            "engine": "flow",
            "status": "ok",
            "file": out_path,
            "res": f"{w}x{h}",
            "duration_s": dur_s,
            "media_id": media_id,
            "upscale_method": upscale_method_used,
            "phase_ms": phase_ms,
            "wall_s": round(time.time() - t0, 2),
        }

    def run(self) -> dict:
        t_start = time.time()
        img_jobs, vid_jobs = self.expand_jobs()
        results_img = []
        results_vid = []

        # Stage 0: Keyframes in parallel
        if img_jobs:
            print(f"=== Stage 0: Launching {len(img_jobs)} Nano Banana keyframes in parallel ===", file=sys.stderr, flush=True)
            with concurrent.futures.ThreadPoolExecutor(max_workers=min(len(img_jobs), self.flow_conc)) as pool:
                futs = {pool.submit(self.run_image_job, i, j): j for i, j in enumerate(img_jobs)}
                for fut in concurrent.futures.as_completed(futs):
                    j = futs[fut]
                    try:
                        res = fut.result()
                        results_img.append(res)
                        print(f"  [IMG OK] {res['id']} ({res['wall_s']}s) -> {res['file']}", file=sys.stderr, flush=True)
                    except Exception as exc:
                        results_img.append({"id": j["id"], "kind": "image", "status": "failed", "error": str(exc)})
                        print(f"  [IMG FAIL] {j['id']}: {exc}", file=sys.stderr, flush=True)

        # Stage 1: Flow + Vids dual-engine fan-out + streaming as-completed 1080p upscale
        if vid_jobs:
            total_workers = self.flow_conc + self.vids_conc + 2
            print(
                f"=== Stage 1: Launching {len(vid_jobs)} video jobs in parallel "
                f"(Flow lanes={self.flow_conc}, Vids 1080p lanes={self.vids_conc}) ===",
                file=sys.stderr,
                flush=True,
            )
            with concurrent.futures.ThreadPoolExecutor(max_workers=total_workers) as pool:
                futs = {pool.submit(self.run_video_job, i, j): j for i, j in enumerate(vid_jobs)}
                for fut in concurrent.futures.as_completed(futs):
                    j = futs[fut]
                    try:
                        res = fut.result()
                        results_vid.append(res)
                        print(
                            f"  [VID OK] {res['id']} [{res['engine']}] {res['res']} "
                            f"{res['duration_s']}s upscale={res['upscale_method']} ({res['wall_s']}s)",
                            file=sys.stderr,
                            flush=True,
                        )
                    except Exception as exc:
                        results_vid.append(
                            {
                                "id": j["id"],
                                "scene_id": j.get("scene_id", j["id"]),
                                "take": j.get("take", 1),
                                "engine": j.get("engine", "flow"),
                                "status": "failed",
                                "error": str(exc),
                            }
                        )
                        print(f"  [VID FAIL] {j['id']}: {exc}", file=sys.stderr, flush=True)

        wall_total = round(time.time() - t_start, 2)
        sum_worker_s = round(
            sum(r.get("wall_s", 0.0) for r in results_img + results_vid if r.get("status") == "ok"), 2
        )
        ok_vids = [r for r in results_vid if r.get("status") == "ok"]
        report = {
            "wall_total_s": wall_total,
            "sum_job_wall_s": sum_worker_s,
            "parallel_speedup_x": round(sum_worker_s / wall_total, 2) if wall_total > 0 and sum_worker_s > 0 else 1.0,
            "flow_lanes": self.flow_conc,
            "vids_lanes": self.vids_conc,
            "images_ok": sum(1 for r in results_img if r.get("status") == "ok"),
            "images_total": len(img_jobs),
            "videos_ok": len(ok_vids),
            "videos_total": len(vid_jobs),
            "total_video_duration_s": round(sum(r.get("duration_s", 0.0) for r in ok_vids), 2),
            "preflight": self.preflight,
            "images": sorted(results_img, key=lambda x: x["id"]),
            "videos": sorted(results_vid, key=lambda x: x["id"]),
        }
        report_path = self.out_dir / "batch_report.json"
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2))
        return report


def main():
    ap = argparse.ArgumentParser(description="Parallel Hybrid Batch Engine (Flow 10x + Vids Nx 1080p)")
    ap.add_argument("--spec", help="path to batch JSON manifest")
    ap.add_argument("--preflight", action="store_true", help="check live Flow + Vids parallel capacity and exit")
    ap.add_argument("--dry-run", action="store_true", help="validate manifest, expand parallel lanes/takes, and exit")
    a = ap.parse_args()

    flow_url, flow_key = load_flow_credentials()
    vids_url, vids_key = load_vids_credentials()
    pf = preflight_status(flow_url, vids_url)

    if a.preflight:
        print(json.dumps(pf, ensure_ascii=False, indent=2))
        return

    if not a.spec:
        sys.exit("Pass --spec batch.json or --preflight")

    spec = json.loads(Path(a.spec).read_text())
    orch = ParallelHybridOrchestrator(spec, flow_url, flow_key, vids_url, vids_key, pf)
    img_jobs, vid_jobs = orch.expand_jobs()

    if a.dry_run:
        flow_vids = [j for j in vid_jobs if j.get("engine", "flow").lower() == "flow"]
        vids_vids = [j for j in vid_jobs if j.get("engine", "flow").lower() == "vids"]
        print(
            json.dumps(
                {
                    "dry_run": True,
                    "out_dir": str(orch.out_dir),
                    "preflight": pf,
                    "parallel_capacity": {
                        "flow_lanes": orch.flow_conc,
                        "vids_1080p_lanes": orch.vids_conc,
                        "max_concurrent_videos": orch.flow_conc + orch.vids_conc,
                    },
                    "expanded_counts": {
                        "stage0_keyframes": len(img_jobs),
                        "flow_video_jobs": len(flow_vids),
                        "vids_video_jobs": len(vids_vids),
                        "total_video_jobs": len(vid_jobs),
                    },
                    "video_job_ids": [j["id"] for j in vid_jobs],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return

    report = orch.run()
    print(
        json.dumps(
            {k: v for k, v in report.items() if k not in ("images", "videos")},
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
