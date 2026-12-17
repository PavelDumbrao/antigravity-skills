#!/usr/bin/env python3
"""Звук вставки: голос с 0,3 с + синтезированные шумовые эффекты по timing.json. Без музыки."""
import json, subprocess
D = json.load(open("/root/om-work/HERMES10/timing.json"))
W = "/root/om-work/HERMES10"
sfx = {
  "tick":  "aevalsrc='0.6*sin(2*PI*2600*t)*exp(-55*t)+0.3*sin(2*PI*5200*t)*exp(-90*t)':s=48000:d=0.09",
  "bass":  "aevalsrc='0.9*sin(2*PI*(62-22*t)*t)*exp(-3.2*t)':s=48000:d=1.1",
  "whoosh":"anoisesrc=d=0.75:c=pink:a=0.6:r=48000,highpass=f=250,lowpass=f=2600,afade=t=in:d=0.5:curve=exp,afade=t=out:st=0.5:d=0.25",
  "rise":  "aevalsrc='0.35*sin(2*PI*(300+900*t)*t)*exp(-1.2*t)':s=48000:d=0.6,lowpass=f=3000",
}
for k, f in sfx.items():
    subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i",f,"-ac","1",f"{W}/sfx_{k}.wav"],check=True)
ev = [("rise", 0.0, -16)] + [("tick", t, -20) for t in D["tin"]] + \
     [("whoosh", D["tA"]-0.35, -17), ("bass", D["tSam"], -9), ("bass", D["tB"], -8), ("tick", D["tSut"], -22)]
inp = ["-i", f"{W}/voice.mp3"]; flt = [f"[0:a]aresample=48000,adelay={int(D['vo_start']*1000)}:all=1,volume=1.0[v]"]; lab = ["[v]"]
for i,(k,t,db) in enumerate(ev, start=1):
    inp += ["-i", f"{W}/sfx_{k}.wav"]
    flt.append(f"[{i}:a]volume={db}dB,adelay={int(max(t,0)*1000)}:all=1[s{i}]"); lab.append(f"[s{i}]")
flt.append("".join(lab)+f"amix=inputs={len(lab)}:normalize=0:duration=longest,atrim=0:{D['T']},apad=whole_dur={D['T']},aformat=channel_layouts=stereo[a]")
subprocess.run(["ffmpeg","-v","error","-y",*inp,"-filter_complex",";".join(flt),"-map","[a]","-ar","48000",f"{W}/ins_audio.wav"],check=True)
print("ok", len(ev), "sfx")
