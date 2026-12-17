import subprocess, time

DEPS = ("libnss3 libdbus-1-3 libatk1.0-0t64 libgbm-dev libasound2t64 libxrandr2 libxkbcommon-dev libxfixes3 "
        "libxcomposite1 libxdamage1 libatk-bridge2.0-0t64 libpango-1.0-0 libcairo2 libcups2t64")
FONTS = ("fontconfig fonts-dejavu-core fonts-liberation fonts-freefont-ttf fonts-noto-color-emoji fonts-noto-mono "
         "fonts-urw-base35 fonts-droid-fallback fonts-wqy-zenhei fonts-ipafont-gothic fonts-opensymbol fonts-unifont")
T0 = time.time()


def sh(c):
    t = time.time()
    print(">>", c[:110], flush=True)
    # вывод дочернего процесса не доходит до ядра сам: читаем построчно и печатаем
    p = subprocess.Popen(["bash", "-lc", c], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in p.stdout:
        print("  ", line.rstrip()[:200], flush=True)
    if p.wait():
        raise RuntimeError(f"exit {p.returncode}")
    print(f"   step {time.time() - t:.0f}s, total {time.time() - T0:.0f}s", flush=True)


sh("nproc; free -g | head -2; node -v")
sh("mkdir -p /content/w && cat /content/l1.part* | tar -xz -C /content/w && du -sh /content/w/*")
sh(f"apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq {DEPS} {FONTS} >/dev/null")
sh("cd /content/w/pkg && npm ci --omit=dev --no-audit --no-fund --loglevel=error && npx remotion browser ensure")
sh("cd /content/w/pkg && npx remotion render /content/w/bundle_l1 Lesson1 /content/out.mp4 --frames=0-149 "
   "--scale=1.3333333333333333 --concurrency=2 --muted --log=info")
sh("ls -la /content/out.mp4")
