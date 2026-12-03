"""Cut a glowing logo out of a dark video frame -> RGBA PNG (upscaled).
usage: logo_matte.py in.png out.png [lum_thresh=150] [upscale=2.5]"""
import sys, cv2, numpy as np
src, out = sys.argv[1], sys.argv[2]
th = int(sys.argv[3]) if len(sys.argv) > 3 else 150
up = float(sys.argv[4]) if len(sys.argv) > 4 else 2.5
img = cv2.imread(src)
lum = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
bright = (lum > th).astype(np.uint8) * 255
# join outline pieces, then fill outer contours
k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
closed = cv2.morphologyEx(bright, cv2.MORPH_CLOSE, k, iterations=2)
cnts, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
cnts = [c for c in cnts if cv2.contourArea(c) > 400]
mask = np.zeros_like(lum)
cv2.drawContours(mask, cnts, -1, 255, -1)
# also keep any strongly saturated red (the BRAWL swoosh) connected to the logo
hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
red = (((hsv[..., 0] < 10) | (hsv[..., 0] > 170)) & (hsv[..., 1] > 120) & (hsv[..., 2] > 60)).astype(np.uint8) * 255
mask = cv2.bitwise_or(mask, cv2.dilate(red, k))
mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)
x, y, w, h = cv2.boundingRect(mask)
pad = 12
x0, y0, x1, y1 = max(0, x - pad), max(0, y - pad), min(img.shape[1], x + w + pad), min(img.shape[0], y + h + pad)
crop, m = img[y0:y1, x0:x1], mask[y0:y1, x0:x1]
crop = cv2.resize(crop, None, fx=up, fy=up, interpolation=cv2.INTER_LANCZOS4)
m = cv2.resize(m, None, fx=up, fy=up, interpolation=cv2.INTER_LINEAR)
m = cv2.GaussianBlur(m, (0, 0), 1.5 * up)
blur = cv2.GaussianBlur(crop, (0, 0), 1.2)
crop = cv2.addWeighted(crop, 1.6, blur, -0.6, 0)  # unsharp
rgba = np.dstack([crop, m])
cv2.imwrite(out, rgba)
print(out, rgba.shape)
