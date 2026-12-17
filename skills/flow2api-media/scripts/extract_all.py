#!/usr/bin/env python3
"""Scan ALL Chromium profiles, and for every profile that has a live flow.google.com
session (OSID/__Secure-OSID), decrypt its google cookies. Output a JSON list of
{browser,profile,google_cookies} to --out. Prints only hosts/counts, never values."""
import argparse, glob, json, os, shutil, sqlite3, subprocess, sys, tempfile
from hashlib import pbkdf2_hmac
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

FLOW_HOST = "flow.google.com"; FLOW_PATH = "/projects"
FLOW_SESSION = {"OSID", "__Secure-OSID"}
HOME = os.path.expanduser("~")
BROWSERS = [
    ("Chrome","Google/Chrome","Chrome Safe Storage","Chrome"),
    ("Comet","Comet","Comet Safe Storage","Comet"),
    ("Brave","BraveSoftware/Brave-Browser","Brave Safe Storage","Brave"),
    ("Edge","Microsoft Edge","Microsoft Edge Safe Storage","Microsoft Edge"),
    ("Arc","Arc","Arc Safe Storage","Arc"),
    ("Chromium","Chromium","Chromium Safe Storage","Chromium"),
    ("Vivaldi","Vivaldi","Vivaldi Safe Storage","Vivaldi"),
]

def keychain_key(service, account):
    for args in (["-wa",account,"-s",service],["-w","-s",service]):
        try:
            pw=subprocess.check_output(["security","find-generic-password",*args],stderr=subprocess.DEVNULL).strip()
            if pw: return pbkdf2_hmac("sha1",pw,b"saltysalt",1003,16)
        except subprocess.CalledProcessError: continue
    return None

def ro_copy(db):
    tmp=tempfile.mkdtemp(); dst=os.path.join(tmp,"Cookies"); shutil.copy2(db,dst)
    for e in ("-wal","-shm"):
        if os.path.exists(db+e): shutil.copy2(db+e,dst+e)
    return dst

def host_matches(h):
    h=h.lower()
    if h.startswith("."):
        b=h[1:]; return FLOW_HOST==b or FLOW_HOST.endswith("."+b)
    return h==FLOW_HOST

def path_matches(p):
    p=p or "/"; return FLOW_PATH==p or FLOW_PATH.startswith(p.rstrip("/")+"/") or p=="/"

def decrypt(enc,key):
    if not enc or enc[:3] not in (b"v10",b"v11"): return None
    d=Cipher(algorithms.AES(key),modes.CBC(b" "*16)).decryptor()
    data=d.update(enc[3:])+d.finalize()
    if data: data=data[:-data[-1]]
    try: return data.decode("utf-8")
    except UnicodeDecodeError: return data[32:].decode("utf-8","replace")

def samesite(v): return {0:"no_restriction",1:"lax",2:"strict"}.get(v)

def find_dbs():
    out=[]
    for name,sub,svc,acct in BROWSERS:
        root=os.path.join(HOME,"Library/Application Support",sub)
        for db in glob.glob(os.path.join(root,"*","Cookies"))+glob.glob(os.path.join(root,"*","*","Cookies")):
            out.append((name,os.path.relpath(os.path.dirname(db),root),db,svc,acct))
    return out

def has_session(db):
    cp=ro_copy(db); con=sqlite3.connect(f"file:{cp}?mode=ro",uri=True)
    rows=con.execute("SELECT host_key,name FROM cookies WHERE host_key LIKE '%google.com%'").fetchall(); con.close()
    return sorted({n for h,n in rows if host_matches(h) and n in FLOW_SESSION})

def extract(db,key):
    cp=ro_copy(db); con=sqlite3.connect(f"file:{cp}?mode=ro",uri=True)
    rows=con.execute("SELECT host_key,name,encrypted_value,path,expires_utc,is_secure,is_httponly,samesite,is_persistent FROM cookies").fetchall(); con.close()
    out=[]
    for host,name,enc,path,exp,sec,http,ss,persist in rows:
        if not host_matches(host) or not path_matches(path): continue
        val=decrypt(enc,key)
        if val is None: continue
        it={"name":name,"value":val,"domain":host,"path":path or "/","secure":bool(sec),"httpOnly":bool(http),"hostOnly":not host.startswith(".")}
        if persist and exp and exp>0: it["expirationDate"]=exp/1_000_000-11644473600
        s=samesite(ss)
        if s: it["sameSite"]=s
        out.append(it)
    return out

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--out",required=True); a=ap.parse_args()
    results=[]; keys={}
    print("Сканирую все профили на сессию Flow (без расшифровки):")
    hits=[]
    for name,profile,db,svc,acct in find_dbs():
        try: sess=has_session(db)
        except Exception as e: print(f"  · {name}/{profile}: пропуск ({e})"); continue
        if sess:
            print(f"  · {name}/{profile}: ✅ OSID {sess}")
            hits.append((name,profile,db,svc,acct))
        else:
            print(f"  · {name}/{profile}: —")
    if not hits:
        print("\n❌ Нет ни одного профиля с открытой сессией Flow."); sys.exit(2)
    print(f"\nНашёл {len(hits)} профил(ь/я) с Flow. Расшифровываю (Keychain по каждому браузеру → Allow):")
    for name,profile,db,svc,acct in hits:
        if svc not in keys:
            keys[svc]=keychain_key(svc,acct)
        key=keys[svc]
        if key is None:
            print(f"  · {name}/{profile}: ❌ нет ключа «{svc}», пропуск"); continue
        cookies=extract(db,key)
        results.append({"browser":name,"profile":profile,"google_cookies":json.dumps(cookies,ensure_ascii=False,separators=(",",":"))})
        print(f"  · {name}/{profile}: cookies={len(cookies)} ✅")
    json.dump(results,open(a.out,"w"),ensure_ascii=False)
    print(f"\nЗаписано профилей: {len(results)} → {a.out}")

if __name__=="__main__": main()
