#!/usr/bin/env python3
"""Find the Chromium profile logged into Google for a target host (e.g. docs.google.com
for Google Vids) and decrypt its cookies into the extension payload shape — reading the
cookie DB directly (works even where the browser's extension cookie API hides httpOnly).
Prints only names/hosts/counts, never values. Writes a JSON cookie list to --out."""
import argparse, glob, json, os, shutil, sqlite3, subprocess, sys, tempfile
from hashlib import pbkdf2_hmac
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

AUTH = {"SID","HSID","SSID","APISID","SAPISID","__Secure-1PSID","__Secure-3PSID"}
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

def host_matches(h, target):
    h=h.lower()
    if h.startswith("."):
        base=h[1:]; return target==base or target.endswith("."+base)
    return h==target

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

def scan_auth(db, target):
    """Return (master_auth_names, docs_host_cookie_count) — docs host cookies mean the
    target service (e.g. Vids) was actually opened in this profile."""
    cp=ro_copy(db); con=sqlite3.connect(f"file:{cp}?mode=ro",uri=True)
    rows=con.execute("SELECT host_key,name FROM cookies WHERE host_key LIKE '%google.com%'").fetchall(); con.close()
    names={n for h,n in rows}
    docs=sum(1 for h,n in rows if h.lower().lstrip(".")==target)
    return (names & AUTH), docs

def extract(db,key,target):
    cp=ro_copy(db); con=sqlite3.connect(f"file:{cp}?mode=ro",uri=True)
    rows=con.execute("SELECT host_key,name,encrypted_value,path,expires_utc,is_secure,is_httponly,samesite,is_persistent FROM cookies WHERE host_key LIKE '%google.com%'").fetchall(); con.close()
    out=[]
    for host,name,enc,path,exp,sec,http,ss,persist in rows:
        if not host_matches(host,target): continue
        val=decrypt(enc,key)
        if val is None: continue
        it={"name":name,"value":val,"domain":host,"path":path or "/","secure":bool(sec),"httpOnly":bool(http),"hostOnly":not host.startswith(".")}
        if persist and exp and exp>0: it["expirationDate"]=exp/1_000_000-11644473600
        s=samesite(ss)
        if s: it["sameSite"]=s
        out.append(it)
    return out

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",default="")
    ap.add_argument("--host",default="docs.google.com")
    ap.add_argument("--browser",default="",help="limit to one browser name")
    ap.add_argument("--profile",default="",help="limit to one profile dir name")
    ap.add_argument("--list",action="store_true",help="just print candidate 'browser\\tprofile' lines (docs session), most cookies first")
    a=ap.parse_args()
    if a.list:
        cands=[]
        for name,profile,db,svc,acct in find_dbs():
            try: auth,docs=scan_auth(db,a.host)
            except Exception: continue
            if {"SID","HSID"} <= auth and docs>0: cands.append((docs,name,profile))
        cands.sort(key=lambda c:-c[0])
        for _,name,profile in cands: print(f"{name}\t{profile}")
        return
    if not a.out:
        sys.exit("--out required unless --list")
    print(f"Ищу профиль с открытым {a.host} (куки хоста = сервис реально открыт):")
    candidates=[]  # (docs_count, name, profile, db, svc, acct)
    for name,profile,db,svc,acct in find_dbs():
        if a.browser and a.browser.lower()!=name.lower(): continue
        if a.profile and a.profile.lower()!=profile.lower(): continue
        try: auth,docs=scan_auth(db,a.host)
        except Exception as e: print(f"  · {name}/{profile}: пропуск ({e})"); continue
        ok={"SID","HSID"} <= auth
        mark=(f"✅ вход+сессия ({docs} кук {a.host})" if ok and docs else ("вход, но {} не открыт".format(a.host) if ok else "—"))
        print(f"  · {name}/{profile}: {mark}")
        if ok: candidates.append((docs,name,profile,db,svc,acct))
    # предпочитаем профиль, где сервис реально открыт (больше всего host-кук)
    candidates.sort(key=lambda c:-c[0])
    target=next((c for c in candidates if c[0]>0), None)
    if target is None:
        print(f"\n❌ Нет профиля, где открыт {a.host}. Открой {a.host} в нужном профиле под нужным аккаунтом и повтори.")
        sys.exit(2)
    _,name,profile,db,svc,acct=target
    print(f"\nБеру cookie из: {name}/{profile} (Keychain «{svc}» → Allow)")
    key=keychain_key(svc,acct)
    if key is None: print(f"❌ нет ключа «{svc}»"); sys.exit(3)
    cookies=extract(db,key,a.host)
    json.dump(cookies,open(a.out,"w"),ensure_ascii=False)
    names=sorted({f"{c['name']}@{c['domain']}" for c in cookies})
    auth=sorted({c['name'] for c in cookies if c['name'] in AUTH})
    print(f"cookies={len(cookies)} auth={auth}")
    print("names="+" ".join(names))

if __name__=="__main__": main()
