# Проверка, сколько ядер машина Colab реально даёт: лимит cgroup и масштабирование чистой нагрузки.
# Запуск: colab exec -s NAME --timeout 0 -f cpu_quota_probe.py
import os, time, multiprocessing as mp
for p in ["/sys/fs/cgroup/cpu.max", "/sys/fs/cgroup/cpu/cpu.cfs_quota_us", "/sys/fs/cgroup/cpu/cpu.cfs_period_us"]:
    if os.path.exists(p): print(p, "=", open(p).read().strip(), flush=True)
print("nproc =", os.cpu_count(), "| affinity =", len(os.sched_getaffinity(0)), flush=True)
def work(_):
    x = 0
    for i in range(30_000_000): x += i
    return x
for n in [1, 4, 8, 24]:
    t = time.time()
    with mp.Pool(n) as pool: pool.map(work, range(n))
    dt = time.time() - t
    print(f"PROBE {n} процессов: {dt:.1f}s, работы в секунду = {n/dt:.2f} (1 процесс = эталон)", flush=True)
