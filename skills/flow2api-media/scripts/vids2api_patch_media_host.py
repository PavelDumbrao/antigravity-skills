#!/usr/bin/env python3
"""Патч vids2api client.py: Google сменил host media-URL видео на новый *.usercontent.google.com.
Добавляем его в оба белых списка (download_video + _download_media) и дамп URL на случай промаха."""
import ast, sys

p = "/opt/vids2api/src/services/vids/client.py"
s = open(p).read()

if "usercontent.google.com\")  # vids2api-patch" in s:
    print("already patched (media host)")
    sys.exit(0)

# --- Правка 1: download_video — расширить host + дамп реального url ---
old1 = (
    '                host == "contribution-rt.usercontent.google.com"\n'
    '                or host.endswith(".googleusercontent.com")\n'
    '            )\n'
    '        ):\n'
    '            raise ValueError("Unexpected Vids media URL")\n'
)
new1 = (
    '                host == "contribution-rt.usercontent.google.com"\n'
    '                or host.endswith(".googleusercontent.com")\n'
    '                or host.endswith(".usercontent.google.com")  # vids2api-patch\n'
    '            )\n'
    '        ):\n'
    '            try:\n'
    '                with open("/tmp/vids_url_debug.txt", "a") as _dbg:\n'
    '                    _dbg.write(repr(video.get("url", ""))[:500] + "\\n")\n'
    '            except Exception:\n'
    '                pass\n'
    '            raise ValueError("Unexpected Vids media URL")\n'
)

# --- Правка 2: _download_media — тот же новый host во внутренней проверке ---
old2 = (
    '                    host.endswith(".googleusercontent.com")\n'
    '                    or (\n'
    '                        host == "docs.google.com"\n'
)
new2 = (
    '                    host.endswith(".googleusercontent.com")\n'
    '                    or host.endswith(".usercontent.google.com")\n'
    '                    or (\n'
    '                        host == "docs.google.com"\n'
)

errors = []
if old1 in s:
    s = s.replace(old1, new1, 1)
else:
    errors.append("ANCHOR 1 (download_video) NOT FOUND")
if old2 in s:
    s = s.replace(old2, new2, 1)
else:
    errors.append("ANCHOR 2 (_download_media) NOT FOUND")

if errors:
    print("; ".join(errors))
    sys.exit(2)

ast.parse(s)
open(p, "w").write(s)
print("media host patch applied; syntax ok")
