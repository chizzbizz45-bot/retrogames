"""Show each clip's source frame (start/mid/end) with the 9:16 crop window drawn. usage: crop_check.py games/<g> out.jpg"""
import json, sys, subprocess, numpy as np, cv2
g, out = sys.argv[1], sys.argv[2]
cfg = json.load(open(f"{g}/edit.json")); per = 60 / 152
tiles = []
for k, c in enumerate(cfg["clips"]):
    row = []
    for frac in (0.1, 0.5, 0.9):
        t = c["t"] + frac * c["beats"] * per * c.get("speed", 1)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", f"{g}/{c['src']}", "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
        im = cv2.imdecode(np.frombuffer(raw, np.uint8), 1)
        cr = cfg.get("crops", {}).get(c["src"])
        if cr: im = im[cr[3]:cr[3] + cr[1], cr[2]:cr[2] + cr[0]]
        im = cv2.resize(im, (384, 216)); h, w = im.shape[:2]
        z = c.get("zoom", 1); cw, ch = h * 9 / 16 / z, h / z
        x0 = (w - cw) * c.get("x", .5); y0 = (h - ch) * c.get("y", .5)
        dim = (im * 0.45).astype(np.uint8); dim[int(y0):int(y0 + ch), int(x0):int(x0 + cw)] = im[int(y0):int(y0 + ch), int(x0):int(x0 + cw)]
        cv2.putText(dim, f"#{k} {c.get('note','')}"[:30], (4, 16), 0, 0.45, (0, 255, 255), 1)
        row.append(dim)
    tiles.append(np.hstack(row))
cols = 2; rows = [np.hstack(tiles[i:i + cols] + [np.zeros_like(tiles[0])] * (cols - len(tiles[i:i + cols]))) for i in range(0, len(tiles), cols)]
cv2.imwrite(out, np.vstack(rows)); print(out)
