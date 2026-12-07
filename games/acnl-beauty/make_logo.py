# Logo matte for the New Leaf title card (logo hanging on strings over vertical beige stripes),
# plus the 3DS card label picture. Run from games/acnl-beauty after tools/fetch.py.
import os, subprocess
import cv2, numpy as np
os.makedirs("art", exist_ok=True)
run = lambda *a: subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
run("-ss", "24.5", "-i", "src/welcome.webm", "-frames:v", "1", "art/logo_frame.png")
run("-ss", "10.6", "-i", "src/overview.mkv", "-frames:v", "1", "-vf", "crop=1383:745:270:126", "art/label.png")
a = cv2.imread("art/logo_frame.png"); H, W = a.shape[:2]
hsv = cv2.cvtColor(a, cv2.COLOR_BGR2HSV); h, s = hsv[..., 0].astype(int), hsv[..., 1].astype(int)
g = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY).astype(int)
bgc = np.median(a[0:60].astype(int), axis=0)[None]   # vertical stripes: background is constant down each column
d = np.abs(a.astype(int) - bgc).max(2)
yy = np.arange(H)[:, None]
# dark outline + green leaf everywhere; the light clock gear on top only from the background difference
# (below the board top the difference would also pick up the drop shadow)
m = ((g < 125) | ((h > 30) & (h < 90) & (s > 90)) | ((d > 80) & (yy < 245))).astype(np.uint8) * 255
box = np.zeros_like(m); box[70:590, 290:990] = 1; m = m * box
m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))   # drops the strings
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)), iterations=2)
cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
mm = np.zeros_like(m); cv2.drawContours(mm, [max(cnts, key=cv2.contourArea)], -1, 255, -1)
# cut off blobs joined to the logo by a thin neck (the drop shadow under the C)
k25 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))
n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(mm, cv2.MORPH_OPEN, k25))
mm = mm & cv2.dilate((lab == 1 + np.argmax(st[1:, 4])).astype(np.uint8) * 255, k25)
x, y, w, hh = cv2.boundingRect(mm)
mm = cv2.GaussianBlur(mm, (0, 0), 1.0)
p = 6
crop, al = a[y - p:y + hh + p, x - p:x + w + p], mm[y - p:y + hh + p, x - p:x + w + p]
crop = cv2.resize(crop, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4)
al = cv2.resize(al, None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR)
cv2.imwrite("art/logo_final.png", np.dstack([crop, al]))
print("wrote art/logo_final.png, art/label.png")
