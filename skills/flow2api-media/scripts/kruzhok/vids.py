"""Мини-клиент vids2api (127.0.0.1:8031). Ключ читается из /opt/vids2api/config/setting.toml, не печатается.

  python3 vids.py edit <in.jpg> <out.jpg> "<prompt>"                      картинка по картинке
  python3 vids.py animate <in.jpg> <out.mp4> "<prompt>" [seconds] [size]   фото -> видео (по умолчанию 8, 1080x1920)
  python3 vids.py ingredients <out.mp4> "<prompt>" <seconds> <size> img1 [img2 ...]
"""
import base64, json, mimetypes, sys, time, tomllib, urllib.error, urllib.request, uuid

API = "http://127.0.0.1:8031"
KEY = tomllib.load(open("/opt/vids2api/config/setting.toml", "rb"))["global"]["api_key"]


def call(method, path, body=None, headers=None, timeout=300):
    h = {"Authorization": "Bearer " + KEY}
    data = None
    if isinstance(body, (bytes, bytearray)):
        data = bytes(body)
    elif body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    h.update(headers or {})
    r = urllib.request.Request(API + path, data=data, headers=h, method=method)
    try:
        resp = urllib.request.urlopen(r, timeout=timeout)
        ct = resp.headers.get("Content-Type", "")
        raw = resp.read()
        return resp.getcode(), (json.loads(raw) if "json" in ct else raw)
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"raw": raw[:400].decode(errors="replace")}


def idem(tag):
    return {"Idempotency-Key": f"sk-{tag}-{uuid.uuid4().hex[:12]}"}


def b64(path):
    return base64.b64encode(open(path, "rb").read()).decode()


def edit(inp, out, prompt):
    boundary = "----sk" + uuid.uuid4().hex
    mt = mimetypes.guess_type(inp)[0] or "image/jpeg"
    parts = []
    for name, val in (("prompt", prompt), ("model", "vids-image"), ("response_format", "b64_json")):
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{val}\r\n'.encode())
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="in.jpg"\r\nContent-Type: {mt}\r\n\r\n'.encode()
                 + open(inp, "rb").read() + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    for attempt in range(6):
        code, d = call("POST", "/v1/images/edits", b"".join(parts),
                       {"Content-Type": f"multipart/form-data; boundary={boundary}", **idem("edit")})
        if code == 429:
            time.sleep(15)
            continue
        break
    if code == 200 and isinstance(d, dict) and d.get("data"):
        item = d["data"][0]
        if item.get("b64_json"):
            open(out, "wb").write(base64.b64decode(item["b64_json"]))
        elif item.get("url"):
            open(out, "wb").write(urllib.request.urlopen(item["url"], timeout=120).read())
        print("edit OK", out)
        return True
    print("edit FAIL", code, json.dumps(d, ensure_ascii=False)[:400] if isinstance(d, dict) else str(d)[:200])
    return False


def video(body, out, budget=900):
    for attempt in range(8):
        code, d = call("POST", "/v1/videos", body, idem(body.get("mode", "v")))
        if code == 429:
            time.sleep(20)
            continue
        break
    if code not in (200, 202):
        print("video SUBMIT", code, json.dumps(d, ensure_ascii=False)[:400])
        return None
    vid, status, t0 = d.get("id"), d.get("status"), time.time()
    while vid and status not in ("completed", "failed", "error") and time.time() - t0 < budget:
        time.sleep(10)
        _, d = call("GET", "/v1/videos/" + vid)
        status = d.get("status")
    if status == "completed" and d.get("content_url"):
        code, raw = call("GET", d["content_url"], timeout=300)
        open(out, "wb").write(raw)
        print("video OK", out, len(raw), "id", vid)
        return vid
    print("video FAIL", status, json.dumps(d.get("error") or d, ensure_ascii=False)[:400])
    return None


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "edit":
        sys.exit(0 if edit(sys.argv[2], sys.argv[3], sys.argv[4]) else 1)
    if cmd == "animate":
        secs = int(sys.argv[5]) if len(sys.argv) > 5 else 8
        size = sys.argv[6] if len(sys.argv) > 6 else "1080x1920"
        ok = video({"model": "vids-video", "mode": "animate", "prompt": sys.argv[4], "seconds": secs, "size": size,
                    "image_base64": b64(sys.argv[2])}, sys.argv[3])
        sys.exit(0 if ok else 1)
    if cmd == "ingredients":
        out, prompt, secs, size, imgs = sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5], sys.argv[6:]
        ok = video({"model": "vids-video", "mode": "ingredients", "prompt": prompt, "seconds": secs, "size": size,
                    "images_base64": [b64(p) for p in imgs]}, out)
        sys.exit(0 if ok else 1)
