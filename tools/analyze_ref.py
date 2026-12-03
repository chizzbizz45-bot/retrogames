"""Analyze a reference edit (a TikTok/Short the owner likes): cut timing vs beats, pace, frames.

usage: python3 tools/analyze_ref.py <video file> <out dir>

Writes <out dir>/grid.jpg (6 fps, timestamped) and prints tempo, cut times, how far
each cut is from the nearest beat, and the average clip length. Look at grid.jpg
yourself: what each shot shows, framing, effects, intro and ending. Optional deeper
pass: rea-video decompose <file> --no-vlm (its live-action/AI labels are wrong for
game footage, but its cut/BPM/text-overlay timelines are useful).
"""
import os, subprocess, sys
import cv2
import librosa
import numpy as np

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
wav = os.path.join(out, "audio.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ac", "1", "-ar", "22050", wav], check=True)
y, sr = librosa.load(wav, sr=22050)
tempo, beats = librosa.beat.beat_track(y=y, sr=sr, units="time")
tempo = float(np.atleast_1d(tempo)[0])

cap = cv2.VideoCapture(src)
fps = cap.get(cv2.CAP_PROP_FPS) or 30
prev, diffs, i = None, [], 0
while True:
    ok, f = cap.read()
    if not ok:
        break
    g = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (90, 160)).astype(float)
    if prev is not None:
        diffs.append((i / fps, np.abs(g - prev).mean()))
    prev, i = g, i + 1
dur = i / fps
d = np.array(diffs)
thr = max(25, np.percentile(d[:, 1], 97))
cuts, last = [], -1
for t, v in d:
    if v > thr and t - last > 0.15:
        cuts.append(t)
        last = t

print(f"duration {dur:.2f}s  tempo {tempo:.1f} bpm (beat {60 / tempo:.3f}s)")
print(f"{len(cuts)} cuts, {len(cuts) / dur * 60:.0f} per minute, "
      f"average clip {np.mean(np.diff([0] + cuts + [dur])):.2f}s")
off = [min(beats, key=lambda b: abs(b - c)) - c for c in cuts] if len(beats) else []
for c, o in zip(cuts, off):
    print(f"  cut {c:6.2f}s  nearest beat {o:+.2f}s")
if off:
    print(f"median |cut - beat| = {np.median(np.abs(off)):.3f}s")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf",
                "fps=6,scale=150:-1,drawtext=text='%{pts\\:flt}':x=2:y=2:fontsize=12:fontcolor=yellow:box=1:boxcolor=black,"
                "tile=12x" + str(int(dur * 6 / 12) + 1), "-frames:v", "1", "-update", "1",
                os.path.join(out, "grid.jpg")], check=True)
print("wrote", os.path.join(out, "grid.jpg"))
