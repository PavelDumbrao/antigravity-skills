#!/usr/bin/env python3
"""Find which Chromium browser/profile holds the live flow.google.com session and
decrypt its google.com cookies into the flow2api extension payload shape.
Prints only names/hosts/counts, never cookie values. Writes JSON to --out."""
import argparse, glob, json, os, shutil, sqlite3, subprocess, sys, tempfile
from hashlib import pbkdf2_hmac
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

FLOW_HOST = "flow.google.com"
FLOW_PATH = "/projects"
FLOW_SESSION = {"OSID", "__Secure-OSID"}
AUTH = {"SID","HSID","SSID","APISID","SAPISID","__Secure-1PSID","__Secure-3PSID"}
HOME = os.path.expanduser("~")

# name, app-support dir, keychain service, keychain account
BROWSERS = [
    ("Chrome",  "Google/Chrome",            "Chrome Safe Storage",         "Chrome"),
    ("Comet",   "Comet",                    "Comet Safe Storage",          "Comet"),
    ("Brave",   "BraveSoftware/Brave-Browser","Brave Safe Storage",        "Brave"),
    ("Edge",    "Microsoft Edge",           "Microsoft Edge Safe Storage", "Microsoft Edge"),
    ("Arc",     "Arc",                      "Arc Safe Storage",            "Arc"),
    ("Chromium","Chromium",                 "Chromium Safe Storage",       "Chromium"),
    ("Vivaldi", "Vivaldi",                  "Vivaldi Safe Storage",        "Vivaldi"),
]

def keychain_key(service, account):
    for args in ([ "-wa", account, "-s", service ], [ "-w", "-s", service ]):
        try:
            pw = subprocess.check_output(["security", "find-generic-password", *args],
                                         stderr=subprocess.DEVNULL).strip()
            if pw:
                return pbkdf2_hmac("sha1", pw, b"saltysalt", 1003, 16)
        except subprocess.CalledProcessError:
            continue
    return None

def ro_copy(db):
    tmp = tempfile.mkdtemp()
    dst = os.path.join(tmp, "Cookies")
    shutil.copy2(db, dst)
    for ext in ("-wal", "-shm"):
        if os.path.exists(db + ext):
            shutil.copy2(db + ext, dst + ext)
    return dst

def host_matches(h):
    h = h.lower()
    if h.startswith("."):
        base = h[1:]
        return FLOW_HOST == base or FLOW_HOST.endswith("." + base)
    return h == FLOW_HOST

def path_matches(p):
    p = p or "/"
    return FLOW_PATH == p or FLOW_PATH.startswith(p.rstrip("/") + "/") or p == "/"

def decrypt(enc, key):
    if not enc or enc[:3] not in (b"v10", b"v11"):
        return None
    d = Cipher(algorithms.AES(key), modes.CBC(b" " * 16)).decryptor()
    data = d.update(enc[3:]) + d.finalize()
    if data:
        data = data[:-data[-1]]
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data[32:].decode("utf-8", "replace")

def samesite(v):
    return {0: "no_restriction", 1: "lax", 2: "strict"}.get(v)

def find_dbs():
    found = []
    for name, sub, svc, acct in BROWSERS:
        root = os.path.join(HOME, "Library/Application Support", sub)
        for db in glob.glob(os.path.join(root, "*", "Cookies")) + \
                  glob.glob(os.path.join(root, "*", "*", "Cookies")):
            profile = os.path.relpath(os.path.dirname(db), root)
            found.append((name, profile, db, svc, acct))
    return found

def scan(db):
    """Name-only scan (no decryption): return (flow_session_names, flow_host_rows, google_rows)."""
    cp = ro_copy(db)
    con = sqlite3.connect(f"file:{cp}?mode=ro", uri=True)
    rows = con.execute("SELECT host_key,name FROM cookies WHERE host_key LIKE '%google.com%'").fetchall()
    con.close()
    sess = sorted({n for h, n in rows if host_matches(h) and n in FLOW_SESSION})
    flowrows = sorted({f"{n}@{h}" for h, n in rows if host_matches(h)})
    return sess, flowrows, len(rows)

def extract(db, key):
    cp = ro_copy(db)
    con = sqlite3.connect(f"file:{cp}?mode=ro", uri=True)
    rows = con.execute("SELECT host_key,name,encrypted_value,path,expires_utc,is_secure,is_httponly,samesite,is_persistent FROM cookies").fetchall()
    con.close()
    out, names, failed = [], [], 0
    for host, name, enc, path, exp, sec, http, ss, persist in rows:
        if not host_matches(host) or not path_matches(path):
            continue
        val = decrypt(enc, key)
        if val is None:
            failed += 1
            continue
        item = {"name": name, "value": val, "domain": host, "path": path or "/",
                "secure": bool(sec), "httpOnly": bool(http), "hostOnly": not host.startswith(".")}
        if persist and exp and exp > 0:
            item["expirationDate"] = exp / 1_000_000 - 11644473600
        s = samesite(ss)
        if s: item["sameSite"] = s
        out.append(item); names.append(f"{name}@{host}")
    return out, names, failed

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--browser", default="", help="force browser name (Chrome/Comet/…)")
    a = ap.parse_args()

    dbs = find_dbs()
    print("Сканирую браузеры (без расшифровки):")
    target = None
    for name, profile, db, svc, acct in dbs:
        if a.browser and a.browser.lower() != name.lower():
            continue
        try:
            sess, flowrows, g = scan(db)
        except Exception as e:
            print(f"  · {name}/{profile}: пропуск ({e})"); continue
        mark = "✅ есть сессия Flow" if sess else "—"
        print(f"  · {name}/{profile}: google-cookies={g}, flow-host={len(flowrows)}, OSID={sess or 'нет'} {mark}")
        if sess and target is None:
            target = (name, profile, db, svc, acct)

    if not target:
        print("\n❌ Ни в одном браузере нет OSID/__Secure-OSID на flow.google.com.")
        print("   Открой https://flow.google.com/projects, дождись загрузки проектов,")
        print("   НЕ закрывай вкладку, затем ⌘Q и запусти снова.")
        sys.exit(2)

    name, profile, db, svc, acct = target
    print(f"\nБеру cookie из: {name}/{profile} (окно Keychain «{svc}» → Allow)")
    key = keychain_key(svc, acct)
    if key is None:
        print(f"❌ Не удалось получить ключ «{svc}» из Keychain."); sys.exit(3)
    out, names, failed = extract(db, key)
    with open(a.out, "w") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    sess = sorted({n.split("@")[0] for n in names if n.split("@")[0] in FLOW_SESSION})
    auth = sorted({n.split("@")[0] for n in names if n.split("@")[0] in AUTH})
    print(f"cookies={len(out)} bytes={os.path.getsize(a.out)} decrypt_failed={failed}")
    print("flow_session=" + (",".join(sess) or "НЕТ"))
    print("auth=" + ",".join(auth))
    print("names=" + " ".join(sorted(names)))

if __name__ == "__main__":
    main()
