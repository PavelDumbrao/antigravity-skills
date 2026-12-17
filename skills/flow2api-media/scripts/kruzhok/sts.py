"""Голос в голос Сони: sts.py <in.wav|mp3> <out.mp3> [seed]  (ElevenLabs speech-to-speech, IVC 8jo7XJV9N3PEwLC2Vqhu)"""
import json, re, sys, uuid, urllib.request, urllib.error
for line in open("/root/.elevenlabs.env"):
    m = re.match(r"\s*(?:export\s+)?ELEVENLABS_API_KEY=(.*)", line)
    if m: key = m.group(1).strip().strip("\"'")
inp, out = sys.argv[1], sys.argv[2]
fields = {"model_id": "eleven_multilingual_sts_v2", "remove_background_noise": "true",
          "voice_settings": json.dumps({"stability": 0.45, "similarity_boost": 0.9, "use_speaker_boost": True})}
if len(sys.argv) > 3: fields["seed"] = sys.argv[3]
b = "----sts" + uuid.uuid4().hex
body = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items())
body += f'--{b}\r\nContent-Disposition: form-data; name="audio"; filename="in.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode() + open(inp, "rb").read() + f"\r\n--{b}--\r\n".encode()
req = urllib.request.Request("https://api.elevenlabs.io/v1/speech-to-speech/8jo7XJV9N3PEwLC2Vqhu?output_format=mp3_44100_128",
                             data=body, headers={"xi-api-key": key, "Content-Type": f"multipart/form-data; boundary={b}"})
try:
    open(out, "wb").write(urllib.request.urlopen(req, timeout=300).read()); print("sts OK", out)
except urllib.error.HTTPError as e:
    print("HTTP", e.code, e.read()[:400].decode(errors="replace")); sys.exit(1)
