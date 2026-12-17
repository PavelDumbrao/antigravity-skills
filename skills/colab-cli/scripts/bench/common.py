import subprocess, time, threading
DEPS = ("libnss3 libdbus-1-3 libatk1.0-0t64 libgbm-dev libasound2t64 libxrandr2 libxkbcommon-dev libxfixes3 "
        "libxcomposite1 libxdamage1 libatk-bridge2.0-0t64 libpango-1.0-0 libcairo2 libcups2t64")
FONTS = ("fontconfig fonts-dejavu-core fonts-liberation fonts-freefont-ttf fonts-noto-color-emoji fonts-noto-mono "
         "fonts-urw-base35 fonts-droid-fallback fonts-wqy-zenhei fonts-ipafont-gothic fonts-opensymbol fonts-unifont")
def sh(c, quiet=False):
    t = time.time(); print(">>", c[:160], flush=True)
    p = subprocess.Popen(["bash", "-lc", c], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    last = ""
    for line in p.stdout:
        last = line.rstrip()
        if not quiet or "rror" in line: print("  ", last[:220], flush=True)
        else: print(".", end="", flush=True)
    rc = p.wait(); dt = time.time() - t
    print(f"\n   rc={rc} step {dt:.0f}s", flush=True)
    if rc: print("   LAST:", last[:300], flush=True)
    return rc, dt
def cpu_sample():
    a = open("/proc/stat").readline().split()[1:]; return sum(map(int, a)), int(a[3]) + int(a[4])
class Meter:
    def __enter__(self):
        self.s = []; self.stop = False
        def run():
            t0, i0 = cpu_sample()
            while not self.stop:
                time.sleep(2); t1, i1 = cpu_sample()
                if t1 > t0: self.s.append(100 * (1 - (i1 - i0) / (t1 - t0)))
                t0, i0 = t1, i1
        self.th = threading.Thread(target=run, daemon=True); self.th.start(); return self
    def __exit__(self, *a): self.stop = True; self.th.join()
    def avg(self): return sum(self.s) / len(self.s) if self.s else 0
def setup():
    sh("nproc; free -g | head -2; nvidia-smi -L 2>/dev/null || true")
    sh("mkdir -p /content/w && cat /content/l1.part* | tar -xz -C /content/w")
    sh(f"apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq {DEPS} {FONTS} >/dev/null")
    sh("cd /content/w/pkg && npm ci --omit=dev --no-audit --no-fund --loglevel=error && npx remotion browser ensure", quiet=True)
def bench(name, flags, frames="0-299"):
    n = int(frames.split("-")[1]) - int(frames.split("-")[0]) + 1
    cmd = (f"cd /content/w/pkg && npx remotion render /content/w/bundle_l1 Lesson1 /content/{name}.mp4 --frames={frames} "
           f"--scale=1.3333333333333333 --muted --log=info {flags}")
    with Meter() as m: rc, dt = sh(cmd, quiet=True)
    print(f"RESULT {name}: rc={rc} {dt:.0f}s {dt/n:.3f}s/frame cpu={m.avg():.0f}% flags=[{flags}]", flush=True)
