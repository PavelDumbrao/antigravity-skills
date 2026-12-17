#!/usr/bin/env python3
"""Generate an image or video via flow2api (OpenAI-compatible endpoint) and download it.

Env: FLOW2API_URL (default http://127.0.0.1:8030), FLOW2API_API_KEY (required unless --upscale-only).
Usage:
  python3 generate.py --kind image --model gemini-nano-banana-3-landscape-2k --prompt "..." --out out.jpg
  python3 generate.py --kind video --model omni-1.2-flash-8s-portrait --prompt "..." --upscale 1080p --out out.mp4
  # image-to-X / reference: pass --image file.png (repeatable, up to 3 for r2v)
  # native video extend: pass --extend <MEDIA_ID> (printed as MEDIA_ID by previous run)
  # standalone native Flow upsample (rpc p0UkFb):
  python3 generate.py --kind video --model omni-1.2-flash-upscale-1080p-portrait --upsample <MEDIA_ID> --out out_1080p.mp4
  # standalone script upscale of an existing 720p MP4 (FlashVSR ZeroGPU -> ffmpeg lanczos fallback):
  python3 generate.py --upscale-only in_720p.mp4 --upscale 1080p --out out_1080p.mp4

Notes (gotchas baked in):
  - The content is markdown `![](URL)` (image) or `<video src='URL'>` (video). The URL has NO
    file extension and a signed query string, and is short-lived — download immediately.
  - Strip surrounding quotes/`<>` from the URL or the signature breaks (403).
"""
import argparse, base64, http.client, json, mimetypes, os, re, shutil, ssl, subprocess, sys, tempfile, time, urllib.error, urllib.request
from pathlib import Path

_RETRYABLE_NET_ERRORS = (
    urllib.error.URLError,
    ssl.SSLError,
    http.client.RemoteDisconnected,
    http.client.IncompleteRead,
    http.client.HTTPException,
    ConnectionResetError,
    TimeoutError,
    OSError,
)


def data_uri(path: str) -> str:
    mt = mimetypes.guess_type(path)[0] or "image/png"
    return f"data:{mt};base64," + base64.b64encode(open(path, "rb").read()).decode()


def probe_video_dims(path: str) -> tuple[int, int]:
    """Return (width, height) of the first video stream via ffprobe, or (0, 0) on error."""
    try:
        out = subprocess.check_output(
            [
                "ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=width,height", "-of", "json", path,
            ],
            stderr=subprocess.DEVNULL,
        ).decode("utf-8", "replace")
        streams = json.loads(out).get("streams") or []
        if streams:
            return int(streams[0].get("width") or 0), int(streams[0].get("height") or 0)
    except Exception:
        pass
    return 0, 0


def target_dims_for_upscale(tier: str, is_portrait: bool) -> tuple[int, int, int]:
    """Return (target_w, target_h, min_short_side) for 1080p or 4k."""
    if tier == "4k":
        return (2160, 3840, 2100) if is_portrait else (3840, 2160, 2100)
    return (1080, 1920, 1050) if is_portrait else (1920, 1080, 1050)


def download_with_retries(url: str, attempts: int = 4, timeout: int = 180) -> bytes:
    last_err = None
    total = max(1, attempts)
    for i in range(total):
        try:
            req = urllib.request.Request(url, headers={"Connection": "close"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except _RETRYABLE_NET_ERRORS as exc:
            last_err = exc
            if i < total - 1:
                wait = 2 * (2 ** i)
                print(f"download retry {i + 1}/{total} after {exc}", file=sys.stderr, flush=True)
                time.sleep(wait)
    curl_res = subprocess.run(
        ["curl", "-fsSL", "--retry", "2", "--max-time", str(timeout), url],
        capture_output=True,
    )
    if curl_res.returncode == 0 and curl_res.stdout:
        return curl_res.stdout
    curl_err = (curl_res.stderr or b"").decode("utf-8", "replace").strip()[:200]
    print("URL " + url, file=sys.stderr, flush=True)
    raise RuntimeError(f"Download failed after {total} attempts + curl fallback ({last_err}; curl={curl_err})")


def call_flow_completion(
    *,
    api: str,
    key: str,
    model: str,
    prompt: str,
    images: list[str],
    extend_id: str,
    upsample_id: str,
    timeout: int,
    gen_retries: int,
) -> tuple[str, str]:
    """Call /v1/chat/completions stream and return (media_url, full_text)."""
    content = [{"type": "text", "text": prompt or "upscale"}]
    for img in images:
        content.append({"type": "image_url", "image_url": {"url": data_uri(img)}})
    if extend_id:
        content.append({"type": "image_url", "image_url": {"url": f"extend://{extend_id}"}})
    if upsample_id:
        content.append({"type": "image_url", "image_url": {"url": f"upsample://{upsample_id}"}})
    use_list = bool(images or extend_id or upsample_id)
    body = json.dumps(
        {
            "model": model,
            "stream": True,
            "messages": [{"role": "user", "content": content if use_list else prompt}],
        }
    ).encode()

    max_gen_attempts = max(1, gen_retries + 1)
    txt = ""
    for attempt in range(max_gen_attempts):
        attempt_t0 = time.time()
        req = urllib.request.Request(
            api + "/v1/chat/completions",
            data=body,
            headers={
                "Authorization": "Bearer " + key,
                "Content-Type": "application/json",
                "Connection": "close",
            },
        )
        buf = []
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                for raw in r:
                    l = raw.decode("utf-8", "replace").strip()
                    if l.startswith("data:"):
                        buf.append(l[5:].strip())
        except _RETRYABLE_NET_ERRORS as exc:
            dt = time.time() - attempt_t0
            if dt < 5.0 and attempt < max_gen_attempts - 1:
                wait = 3 + 2 * attempt
                print(
                    f"gen retry {attempt + 1}/{gen_retries} after immediate disconnect ({dt:.1f}s): {exc}",
                    file=sys.stderr,
                    flush=True,
                )
                time.sleep(wait)
                continue
            raise RuntimeError(
                f"Connection aborted after {dt:.1f}s (not retrying to avoid double billing): {exc}"
            ) from exc

        txt = ""
        reasoning = ""
        err = ""
        for c in buf:
            if not c or c == "[DONE]" or not c.lstrip().startswith("{"):
                continue
            try:
                obj = json.loads(c)
            except ValueError:
                continue
            if isinstance(obj.get("error"), dict):
                err = obj["error"].get("message") or str(obj["error"])
                continue
            delta = (obj.get("choices") or [{}])[0].get("delta") or {}
            txt += delta.get("content") or ""
            reasoning += delta.get("reasoning_content") or ""

        m = re.search(r"https?://[^\s)'\"<>]+", txt)
        if not m:
            msg = err or reasoning.strip() or txt[:400] or "(empty response)"
            if "Failed to obtain reCAPTCHA token" in msg and attempt < max_gen_attempts - 1:
                wait = 3 + 2 * attempt
                print(
                    f"gen retry {attempt + 1}/{gen_retries} after reCAPTCHA error",
                    file=sys.stderr,
                    flush=True,
                )
                time.sleep(wait)
                continue
            raise RuntimeError("No media URL. Upstream said: " + msg[:600])
        return m.group(0), txt
    raise RuntimeError("Generation attempts exhausted")


def find_flashvsr_cmd() -> list[str] | None:
    """Locate a Python command that has gradio_client + HfApi.get_zero_gpu_quota."""
    home = Path.home()
    candidates = [
        sys.executable,
        "/opt/audio-sep/venv/bin/python",
        str(home / "Documents/Cline/Projects/flashvsr-plus-studio/.venv/bin/python"),
    ]
    for p in home.glob("Projects/*/.venv/bin/python"):
        candidates.append(str(p))
    probe_code = (
        "import gradio_client, huggingface_hub; "
        "assert hasattr(huggingface_hub.HfApi, 'get_zero_gpu_quota')"
    )
    seen = set()
    for py in candidates:
        if not py or py in seen or not os.path.exists(py):
            continue
        seen.add(py)
        res = subprocess.run([py, "-c", probe_code], capture_output=True)
        if res.returncode == 0:
            return [py]
    for cand_uv in (shutil.which("uv"), "/usr/local/bin/uv", "/opt/homebrew/bin/uv"):
        if cand_uv and os.path.exists(cand_uv):
            uv_cmd = [
                cand_uv, "run",
                "--with", "huggingface_hub>=2.0",
                "--with", "gradio_client",
                "--with", "httpx",
                "python",
            ]
            res = subprocess.run(uv_cmd + ["-c", probe_code], capture_output=True)
            if res.returncode == 0:
                return uv_cmd
    return None


def run_flashvsr_upscale(src_mp4: str, dst_mp4: str, target_w: int, target_h: int) -> bool:
    """Try upscaling via private ZeroGPU Space FlashVSR+ Turbo (respects 300s quota reserve)."""
    home = Path.home()
    script_candidates = [
        home / ".agents/skills/flashvsr-zerogpu-upscale/scripts/flashvsr_client.py",
        home / ".claude/skills/flashvsr-zerogpu-upscale/scripts/flashvsr_client.py",
        Path("/root/work/relayvsr-test/flashvsr_client.py"),
    ]
    client_script = next((p for p in script_candidates if p.exists()), None)
    if not client_script:
        print("FlashVSR script not found, skipping ZeroGPU upscale", file=sys.stderr, flush=True)
        return False
    py_cmd = find_flashvsr_cmd()
    if not py_cmd:
        print("No Python/uv with gradio_client+huggingface_hub>=2.0 found, skipping ZeroGPU upscale", file=sys.stderr, flush=True)
        return False
    with tempfile.TemporaryDirectory(prefix="f2a_fvsr_") as tmpdir:
        cmd = py_cmd + [
            str(client_script),
            src_mp4,
            "-o",
            tmpdir,
            "--preset",
            "Fast",
            "--width",
            str(target_w),
            "--height",
            str(target_h),
            "--reserve",
            "300",
        ]
        print(f"Running FlashVSR+ ZeroGPU upscale ({target_w}x{target_h})...", file=sys.stderr, flush=True)
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            err_tail = (res.stderr or res.stdout or "").strip()[-400:]
            print(f"FlashVSR upscale exited with {res.returncode}: {err_tail}", file=sys.stderr, flush=True)
            return False
        mp4s = sorted(Path(tmpdir).glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not mp4s:
            return False
        shutil.move(str(mp4s[0]), dst_mp4)
        return True


def run_ffmpeg_lanczos_upscale(src_mp4: str, dst_mp4: str, target_w: int, target_h: int) -> bool:
    """SIMD-accelerated Lanczos + subtle detail-preserving sharpen fallback via local ffmpeg."""
    vf = f"scale={target_w}:{target_h}:flags=lanczos,unsharp=3:3:0.45:3:3:0.0"
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False, dir=str(Path(dst_mp4).parent)) as tf:
        tmp_out = tf.name
    try:
        cmd = [
            "ffmpeg", "-nostdin", "-y", "-v", "error", "-threads", "3", "-i", src_mp4,
            "-vf", vf,
            "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-movflags", "+faststart",
            tmp_out,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            print(f"ffmpeg lanczos upscale failed: {res.stderr[:300]}", file=sys.stderr, flush=True)
            if os.path.exists(tmp_out):
                os.unlink(tmp_out)
            return False
        shutil.move(tmp_out, dst_mp4)
        return True
    except Exception as exc:
        print(f"ffmpeg lanczos exception: {exc}", file=sys.stderr, flush=True)
        if os.path.exists(tmp_out):
            os.unlink(tmp_out)
        return False


def promote_video_resolution(
    *,
    video_path: str,
    tier: str,
    method: str,
    is_portrait: bool,
    media_id: str,
    api: str,
    key: str | None,
    timeout: int,
    download_retries: int,
    gen_retries: int,
) -> tuple[str, str]:
    """Ensure video_path reaches target 1080p/4k resolution.

    Order in 'auto' mode:
      1. Native Google Flow p0UkFb upsample (0 credits for <=10s) if media_id and api key exist.
      2. FlashVSR+ Turbo on Hugging Face ZeroGPU (free within 40 GPU-min/day PRO quota).
      3. Local ffmpeg Lanczos + subtle unsharp (0 credits, always available).
    Returns (method_used, new_media_id_or_original).
    """
    w, h = probe_video_dims(video_path)
    if w and h:
        is_portrait = h > w
    target_w, target_h, min_short = target_dims_for_upscale(tier, is_portrait)
    if min(w, h) >= min_short:
        return "already_target", media_id

    orient = "portrait" if is_portrait else "landscape"

    # 1) Native Flow p0UkFb upsample
    if method in ("auto", "flow") and media_id and key:
        upscale_model = f"omni-1.2-flash-upscale-{tier}-{orient}"
        print(
            f"Attempting native Flow upsample ({upscale_model}, media_id={media_id[:12]}...)...",
            file=sys.stderr,
            flush=True,
        )
        try:
            up_url, up_txt = call_flow_completion(
                api=api,
                key=key,
                model=upscale_model,
                prompt="upscale",
                images=[],
                extend_id="",
                upsample_id=media_id,
                timeout=timeout,
                gen_retries=gen_retries,
            )
            up_bytes = download_with_retries(up_url, attempts=download_retries)
            with tempfile.NamedTemporaryFile(
                suffix=".mp4", delete=False, dir=str(Path(video_path).parent)
            ) as tf:
                tmp_flow = tf.name
                tf.write(up_bytes)
            uw, uh = probe_video_dims(tmp_flow)
            if min(uw, uh) >= min_short:
                shutil.move(tmp_flow, video_path)
                up_mid = re.search(r"data-media-id=['\"]([^'\"]+)['\"]", up_txt)
                return "flow_p0UkFb", (up_mid.group(1) if up_mid else media_id)
            print(
                f"Flow upsample returned {uw}x{uh} (< {min_short}p), falling back to script upscale...",
                file=sys.stderr,
                flush=True,
            )
            os.unlink(tmp_flow)
        except Exception as exc:
            print(f"Native Flow upsample failed ({exc}); falling back to script upscale...", file=sys.stderr, flush=True)
            if method == "flow":
                raise

    # 2) FlashVSR+ Turbo on ZeroGPU (for 1080p / 2K)
    if method in ("auto", "flashvsr") and tier == "1080p":
        if run_flashvsr_upscale(video_path, video_path, target_w, target_h):
            uw, uh = probe_video_dims(video_path)
            if min(uw, uh) >= min_short:
                return "flashvsr_zerogpu", media_id
        if method == "flashvsr":
            raise RuntimeError("FlashVSR upscale failed")

    # 3) Local ffmpeg Lanczos + unsharp fallback
    if method in ("auto", "ffmpeg"):
        if run_ffmpeg_lanczos_upscale(video_path, video_path, target_w, target_h):
            return "ffmpeg_lanczos", media_id
        if method == "ffmpeg":
            raise RuntimeError("ffmpeg upscale failed")

    raise RuntimeError(f"Unable to upscale {video_path} to {tier} via method={method}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", choices=["image", "video"], default="video")
    ap.add_argument("--model", default="")
    ap.add_argument("--prompt", default="")
    ap.add_argument("--image", action="append", default=[], help="input image path (repeatable)")
    ap.add_argument("--extend", default="", help="source video media_id to extend (passes extend://<id>)")
    ap.add_argument("--upsample", default="", help="source video media_id to upsample natively in Flow (passes upsample://<id>)")
    ap.add_argument("--upscale", choices=["none", "1080p", "4k"], default="none", help="auto-upscale 720p video to 1080p/4k (Flow p0UkFb -> FlashVSR -> ffmpeg)")
    ap.add_argument("--upscale-method", choices=["auto", "flow", "flashvsr", "ffmpeg"], default="auto", help="upscale backend selection")
    ap.add_argument("--upscale-only", default="", help="upscale an existing local MP4 file to --upscale tier without generating")
    ap.add_argument("--out", required=True)
    ap.add_argument("--timeout", type=int, default=0, help="0 = auto (120 image / 1500 video)")
    ap.add_argument("--download-retries", type=int, default=4, help="retry attempts when downloading final media URL")
    ap.add_argument("--gen-retries", type=int, default=2, help="retry attempts on safe pre-billing failures (reCAPTCHA / immediate disconnect)")
    a = ap.parse_args()

    api = os.environ.get("FLOW2API_URL", "http://127.0.0.1:8030").rstrip("/")
    key = os.environ.get("FLOW2API_API_KEY")

    Path(a.out).parent.mkdir(parents=True, exist_ok=True)

    # Standalone local file upscale mode
    if a.upscale_only:
        tier = a.upscale if a.upscale != "none" else "1080p"
        if os.path.abspath(a.upscale_only) != os.path.abspath(a.out):
            shutil.copy2(a.upscale_only, a.out)
        w0, h0 = probe_video_dims(a.out)
        t0 = time.time()
        try:
            used_method, _ = promote_video_resolution(
                video_path=a.out,
                tier=tier,
                method=a.upscale_method if a.upscale_method != "flow" else "auto",
                is_portrait=(h0 >= w0),
                media_id=a.upsample,
                api=api,
                key=key,
                timeout=a.timeout or 1500,
                download_retries=a.download_retries,
                gen_retries=a.gen_retries,
            )
        except Exception as exc:
            sys.exit(str(exc))
        w1, h1 = probe_video_dims(a.out)
        print(f"OK upscale-only method={used_method} {w0}x{h0}->{w1}x{h1} secs={time.time()-t0:.1f} -> {a.out}")
        print(f"UPSCALE_METHOD {used_method}")
        return

    if not a.model:
        sys.exit("--model is required (unless --upscale-only is used)")
    if not a.prompt and not a.upsample:
        sys.exit("--prompt is required (unless --upsample or --upscale-only is used)")
    if not key:
        sys.exit("FLOW2API_API_KEY not set")

    timeout = a.timeout or (1500 if a.kind == "video" else 120)
    t0 = time.time()
    try:
        url, txt = call_flow_completion(
            api=api,
            key=key,
            model=a.model,
            prompt=a.prompt,
            images=a.image,
            extend_id=a.extend,
            upsample_id=a.upsample,
            timeout=timeout,
            gen_retries=a.gen_retries,
        )
        data = download_with_retries(url, attempts=a.download_retries)
    except Exception as exc:
        sys.exit(str(exc))

    open(a.out, "wb").write(data)
    mid_match = re.search(r"data-media-id=['\"]([^'\"]+)['\"]", txt)
    media_id = mid_match.group(1) if mid_match else ""

    upscale_method_used = ""
    if a.kind == "video" and a.upscale != "none":
        is_portrait = "portrait" in a.model.lower()
        try:
            upscale_method_used, media_id = promote_video_resolution(
                video_path=a.out,
                tier=a.upscale,
                method=a.upscale_method,
                is_portrait=is_portrait,
                media_id=media_id,
                api=api,
                key=key,
                timeout=timeout,
                download_retries=a.download_retries,
                gen_retries=a.gen_retries,
            )
        except Exception as exc:
            sys.exit(f"Video saved at 720p ({a.out}), but upscale to {a.upscale} failed: {exc}")

    dim_info = ""
    if a.kind == "video":
        vw, vh = probe_video_dims(a.out)
        if vw and vh:
            dim_info = f" res={vw}x{vh}"

    print(
        f"OK {a.kind} model={a.model}{dim_info}"
        + (f" upscale={upscale_method_used}" if upscale_method_used else "")
        + f" secs={time.time()-t0:.0f} bytes={os.path.getsize(a.out)} -> {a.out}"
    )
    if media_id:
        print("MEDIA_ID " + media_id)
    if upscale_method_used:
        print("UPSCALE_METHOD " + upscale_method_used)
    print("URL " + url)


if __name__ == "__main__":
    main()
