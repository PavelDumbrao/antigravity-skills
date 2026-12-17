#!/usr/bin/env python3
# Замена надписи на плоском экране (телефон/монитор) в клипе с движущейся камерой.
# Трекинг: ORB-гомография по фону (экран исключён), стирание: нормированная свёртка + шум,
# новый текст: SF (macOS) с калибровкой размера по ширине оригинальной надписи.
# Нужны: opencv-python-headless numpy pillow (ставить в venv).
# Кадры: ffmpeg -i in.mp4 -vf "select='between(n,A,B)'" -vsync 0 -start_number 0 DIR/f_%03d.png
# usage: replace_screen_text.py FRAMES_DIR "Новый текст" "Original text" Semibold OUT_DIR FIRST_FRAME [--only-ref]
#   --only-ref: перерисовать ОРИГИНАЛЬНЫЙ текст на опорном кадре и сохранить compare.png (сверка шрифта/веса).
# Опорный кадр = последний; надпись ищется как тёмные пиксели в центре крупнейшей светлой области.
import cv2, numpy as np, glob, sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FR_DIR, TEXT, ORIG, WEIGHT, OUT, FIRST = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], int(sys.argv[6])
ONLY_REF = "--only-ref" in sys.argv
if ONLY_REF: TEXT = ORIG
frames = sorted(glob.glob(FR_DIR + "/f_*.png"))
REF = len(frames) - 1
os.makedirs(OUT, exist_ok=True)

ref = cv2.imread(frames[REF]); H_, W_ = ref.shape[:2]
g = cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY)

# экран и текст в опорном кадре
_, br = cv2.threshold(g, 200, 255, cv2.THRESH_BINARY)
n, lab, st, _ = cv2.connectedComponentsWithStats(br)
i = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]); sx, sy, sw, sh, _ = st[i]
scr = (lab == i).astype(np.uint8) * 255
hull = cv2.morphologyEx(scr, cv2.MORPH_CLOSE, np.ones((41, 41), np.uint8))
dark = ((g < 140) & (hull > 0) & (scr == 0))
ys, xs = np.where(dark)
m = (ys > sy + sh * 0.3) & (ys < sy + sh * 0.7) & (xs > sx + sw * 0.1) & (xs < sx + sw * 0.9)
ys, xs = ys[m], xs[m]
text_mask = np.zeros_like(g); text_mask[ys, xs] = 255
pts = np.column_stack([xs, ys]).astype(np.float32)
# главная ось текста (PCA): угол > 0 = строка опускается вправо (ось y вниз)
mean = pts.mean(axis=0); _, _, vt = np.linalg.svd(pts - mean, full_matrices=False)
vx, vy = vt[0]
if vx < 0: vx, vy = -vx, -vy
ang = np.degrees(np.arctan2(vy, vx))
u = (pts - mean) @ np.array([vx, vy]); v = (pts - mean) @ np.array([-vy, vx])
rw, rh = u.max() - u.min(), v.max() - v.min()
cx = mean[0] + vx * (u.max() + u.min()) / 2 - vy * (v.max() + v.min()) / 2
cy = mean[1] + vy * (u.max() + u.min()) / 2 + vx * (v.max() + v.min()) / 2
core = ref[ys, xs][np.argsort(g[ys, xs])[: max(20, len(xs) // 10)]]
color_bgr = np.median(core, axis=0)
print(f"text center=({cx:.1f},{cy:.1f}) size=({rw:.1f}x{rh:.1f}) angle={ang:.2f} color_bgr={color_bgr}")

# калибровка размера по английскому оригиналу
FONT = "/System/Library/Fonts/SFNS.ttf"
def font(sz):
    f = ImageFont.truetype(FONT, sz); f.set_variation_by_name(WEIGHT); return f
def ink_width(txt, sz):
    f = font(sz); b = f.getbbox(txt); return b[2] - b[0]
size = 10
while ink_width(ORIG, size) < rw: size += 1
print("font size", size, "weight", WEIGHT)

def text_layer(txt):
    f = font(size)
    big = Image.new("L", (W_ * 2, H_ * 2), 0); d = ImageDraw.Draw(big)
    b = d.textbbox((0, 0), txt, font=f)
    tw, th = b[2] - b[0], b[3] - b[1]
    # центр по ink-bbox, как у оригинала
    d.text((W_ - tw / 2 - b[0], H_ - th / 2 - b[1]), txt, font=f, fill=255)
    big = big.rotate(-ang, resample=Image.BICUBIC, center=(W_, H_))
    a = big.crop((int(W_ - cx), int(H_ - cy), int(W_ - cx) + W_, int(H_ - cy) + H_))
    a = a.filter(ImageFilter.GaussianBlur(0.8))
    return np.array(a).astype(np.float32) / 255.0

alpha_ref = text_layer(TEXT)
inpaint_ref = cv2.dilate(text_mask, np.ones((17, 17), np.uint8))

# признаки для трекинга: всё, кроме экрана
excl = cv2.dilate(hull, np.ones((81, 81), np.uint8))
orb = cv2.ORB_create(4000)
kr, dr = orb.detectAndCompute(cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY), 255 - excl)
bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)

def process(k):
    fr = cv2.imread(frames[k]); gk = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
    if k == REF:
        Hm = np.eye(3)
    else:
        kk, dk = orb.detectAndCompute(gk, 255 - excl)
        ms = sorted(bf.match(dr, dk), key=lambda x: x.distance)[:800]
        A = np.float32([kr[x.queryIdx].pt for x in ms]); B = np.float32([kk[x.trainIdx].pt for x in ms])
        Hm, inl = cv2.findHomography(A, B, cv2.RANSAC, 2.0)
    mk = cv2.warpPerspective(inpaint_ref, Hm, (W_, H_), flags=cv2.INTER_NEAREST)
    # фон экрана без текста и ореола резкости: нормированная свёртка вне маски
    keep = (mk == 0).astype(np.float32)
    f32 = fr.astype(np.float32)
    num = cv2.GaussianBlur(f32 * keep[..., None], (0, 0), 14)
    den = cv2.GaussianBlur(keep, (0, 0), 14)[..., None]
    bg = num / np.maximum(den, 1e-3)
    # шум как у видео: оценка по кольцу вокруг маски
    ring = (cv2.dilate(mk, np.ones((31, 31), np.uint8)) > 0) & (mk == 0)
    hp = f32 - cv2.GaussianBlur(f32, (0, 0), 2)
    sigma = float(hp[ring].std()) if ring.any() else 1.0
    rng = np.random.default_rng(k)
    noise = rng.normal(0, sigma, f32.shape[:2]).astype(np.float32)[..., None]
    mf = cv2.GaussianBlur((mk > 0).astype(np.float32), (0, 0), 2.5)[..., None]
    clean = f32 * (1 - mf) + (bg + noise) * mf
    a = cv2.warpPerspective(alpha_ref, Hm, (W_, H_), flags=cv2.INTER_LINEAR)[..., None]
    col = np.array(color_bgr, np.float32)[None, None, :]
    out = clean * (1 - a) + col * a
    return np.clip(out, 0, 255).astype(np.uint8), Hm

if ONLY_REF:
    out, _ = process(REF)
    x0, y0 = int(cx - rw / 2 - 40), int(cy - 60)
    crop = lambda im: im[y0:y0 + 120, x0:x0 + int(rw) + 80]
    cv2.imwrite(OUT + "/compare.png", np.vstack([crop(ref), crop(out)]))
    print("compare saved")
else:
    for k in range(len(frames)):
        if k < FIRST:
            img = cv2.imread(frames[k])
        else:
            img, Hm = process(k)
            if k in (FIRST, 50, REF): print(f"frame {k}: H translation=({Hm[0,2]:.1f},{Hm[1,2]:.1f}) scale~{np.sqrt(abs(np.linalg.det(Hm[:2,:2]))):.4f}")
        cv2.imwrite(f"{OUT}/f_{k:03d}.png", img)
    print("done", len(frames))
