"""Detect shots in source videos; write shots JSON + numbered contact sheets for review.

usage: shots.py <game_dir>
"""
import cv2, json, sys, os, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def analyze(path, step=2):
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    prev_hist, prev_small = None, None
    cuts, motion, bright, frames_t = [0.0], [], [], []
    i = 0
    while True:
        ok = cap.grab()
        if not ok: break
        if i % step == 0:
            ok, f = cap.retrieve()
            if not ok: break
            t = i / fps
            small = cv2.resize(f, (160, 90))
            hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
            h = cv2.calcHist([hsv], [0, 1], None, [32, 32], [0, 180, 0, 256]); cv2.normalize(h, h)
            if prev_hist is not None:
                d = cv2.compareHist(prev_hist, h, cv2.HISTCMP_BHATTACHARYYA)
                mo = float(np.mean(cv2.absdiff(small, prev_small)))
                if d > 0.45 and t - cuts[-1] > 0.25: cuts.append(t)
                motion.append((t, mo))
            bright.append((t, float(hsv[..., 2].mean()), float(hsv[..., 1].mean())))
            prev_hist, prev_small = h, small
        i += 1
    dur = i / fps
    cuts.append(dur)
    shots = []
    for a, b in zip(cuts, cuts[1:]):
        if b - a < 0.3: continue
        mo = [m for t, m in motion if a < t < b] or [0]
        br = [(v, s) for t, v, s in bright if a <= t < b] or [(0, 0)]
        shots.append({"start": round(a, 3), "end": round(b, 3), "motion": round(float(np.mean(mo)), 2),
                      "bright": round(float(np.mean([v for v, s in br])), 1), "sat": round(float(np.mean([s for v, s in br])), 1)})
    return shots, fps, dur

def sheet(path, shots, out, cols=6, offset=0):
    cap = cv2.VideoCapture(path)
    tw, th = 320, 180
    rows = (len(shots) + cols - 1) // cols
    img = Image.new("RGB", (cols * tw, rows * (th + 18)), "black")
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
    for k, s in enumerate(shots):
        cap.set(cv2.CAP_PROP_POS_MSEC, (s["start"] + s["end"]) / 2 * 1000)
        ok, f = cap.read()
        if not ok: continue
        im = Image.fromarray(cv2.cvtColor(cv2.resize(f, (tw, th)), cv2.COLOR_BGR2RGB))
        x, y = (k % cols) * tw, (k // cols) * (th + 18)
        img.paste(im, (x, y + 18))
        d.text((x + 3, y + 1), f"#{k+offset} {s['start']:.1f}-{s['end']:.1f} m{s['motion']:.0f}", fill="yellow", font=font)
    img.save(out, quality=80)

if __name__ == "__main__":
    gdir = sys.argv[1]
    os.makedirs(f"{gdir}/review", exist_ok=True)
    allshots = {}
    for path in sorted(glob.glob(f"{gdir}/src/*.mp4") + glob.glob(f"{gdir}/src/*.webm")):
        name = os.path.splitext(os.path.basename(path))[0]
        shots, fps, dur = analyze(path)
        allshots[name] = {"path": os.path.relpath(path, gdir), "fps": fps, "duration": dur, "shots": shots}
        # split into sheets of 36
        for p in range(0, len(shots), 36):
            sheet(path, shots[p:p + 36], f"{gdir}/review/{name}_{p // 36}.jpg", offset=p)
            # renumber: sheet labels are local; store global offset in name
        print(name, len(shots), "shots", round(dur, 1), "s")
    json.dump(allshots, open(f"{gdir}/shots.json", "w"), indent=1)
