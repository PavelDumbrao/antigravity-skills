# Несколько независимых `remotion render` на куски кадров одновременно на одной машине.
# Запуск: ./run.sh bchunk job_chunks.py --tpu V5E1   (common.py грузится на машину скриптом run.sh)
# Печатает RESULT по каждой схеме, число кадров после склейки и PSNR против одиночного рендера.
import subprocess, time
exec(open("/content/common.py").read())

A, B = 0, 599
N = B - A + 1
BASE = ("cd /content/w/pkg && npx remotion render /content/w/bundle_l1 Lesson1 {out} --frames={fr} "
        "--scale=1.3333333333333333 --muted --log=error --concurrency={c}")


def run_parallel(name, procs, conc):
    step = -(-N // procs)
    ranges = [(s, min(s + step - 1, B)) for s in range(A, B + 1, step)]
    outs = [f"/content/{name}_{i:02d}.mp4" for i in range(len(ranges))]
    t = time.time()
    with Meter() as m:
        ps = [subprocess.Popen(["bash", "-lc", BASE.format(out=o, fr=f"{a}-{b}", c=conc)],
                               stdout=open(o + ".log", "w"), stderr=subprocess.STDOUT)
              for o, (a, b) in zip(outs, ranges)]
        while any(p.poll() is None for p in ps):
            time.sleep(10)
            print(f"   {name}: {sum(p.poll() is not None for p in ps)}/{len(ps)} готово, {time.time()-t:.0f}s", flush=True)
    dt = time.time() - t
    rcs = [p.returncode for p in ps]
    for o, rc in zip(outs, rcs):
        if rc: print("   FAIL", o, open(o + ".log").read()[-300:], flush=True)
    with open(f"/content/{name}.txt", "w") as f:
        f.writelines(f"file '{o}'\n" for o in outs)
    sh(f"ffmpeg -v error -y -f concat -safe 0 -i /content/{name}.txt -c copy /content/{name}.mp4", quiet=True)
    print(f"RESULT {name}: procs={len(ps)} x c{conc} rc={max(rcs)} {dt:.0f}s {dt/N:.3f}s/frame cpu={m.avg():.0f}%", flush=True)


setup()
# эталон: один процесс
t = time.time()
with Meter() as m:
    rc, _ = sh(BASE.format(out="/content/single.mp4", fr=f"{A}-{B}", c=12), quiet=True)
dt = time.time() - t
print(f"RESULT single: procs=1 x c12 rc={rc} {dt:.0f}s {dt/N:.3f}s/frame cpu={m.avg():.0f}%", flush=True)

for name, procs, conc in [("p4c6", 4, 6), ("p6c4", 6, 4), ("p8c3", 8, 3)]:
    run_parallel(name, procs, conc)

for name in ["single", "p4c6", "p6c4", "p8c3"]:
    sh(f"echo {name} frames=$(ffprobe -v error -count_packets -select_streams v:0 "
       f"-show_entries stream=nb_read_packets -of csv=p=0 /content/{name}.mp4)")
for name in ["p4c6", "p6c4", "p8c3"]:
    sh(f"echo {name} $(ffmpeg -i /content/single.mp4 -i /content/{name}.mp4 -lavfi '[0:v][1:v]psnr' -f null - 2>&1 "
       f"| grep -o 'average:[0-9.inf]*')")
sh("free -g | head -2; uptime")
