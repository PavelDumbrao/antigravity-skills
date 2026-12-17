import subprocess, os
def sh(c):
    p = subprocess.run(["bash","-lc",c], capture_output=True, text=True)
    return (p.stdout + p.stderr).strip()
print("CPU:", sh("nproc"), "|", sh("lscpu | grep -m1 \"Model name\" | sed \"s/.*: *//\""))
print("RAM:", sh("free -g | awk \"/Mem/{print \\$2\\\" GB total, \\\"\\$7\\\" GB free\\\"}\""))
print("DISK:", sh("df -h /content | tail -1 | awk \"{print \\$2\\\" total, \\\"\\$4\\\" free\\\"}\""))
print("GPU:", sh("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader 2>/dev/null || echo none"))
print("TPU:", sh("ls /dev/accel* /dev/vfio 2>/dev/null | head -3 || true") or "none", "| TPU_ENV:", os.environ.get("TPU_ACCELERATOR_TYPE") or os.environ.get("COLAB_TPU_ADDR") or "-")
print("NODE:", sh("node -v"), "| PY:", sh("python3 -V"), "| FFMPEG:", sh("ffmpeg -version 2>/dev/null | head -1 | cut -c1-30"))
print("NET:", sh("curl -s --max-time 5 https://ipinfo.io/country"))
