"""Download a game's sources listed in games/<game>/sources.json and rebuild its logo.

usage: python3 tools/fetch.py games/<game>

Each file entry: {"path", "url"} for a whole file, or add "start"/"duration"
(seconds) to grab just a chunk of a long remote video without downloading it all.
"""
import json, os, subprocess, sys

g = sys.argv[1].rstrip("/")
cfg = json.load(open(f"{g}/sources.json"))
proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
for f in cfg["files"]:
    dst = os.path.join(g, f["path"])
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        print("have", f["path"]); continue
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    print("get ", f["path"], "-", f.get("what", ""), flush=True)
    if "start" in f:
        cmd = ["ffmpeg", "-v", "error", "-y"] + (["-http_proxy", proxy] if proxy else []) + \
              ["-ss", str(f["start"]), "-i", f["url"], "-t", str(f["duration"]), "-c", "copy", dst]
    else:
        cmd = ["curl", "-sL", "--retry", "3", "-o", dst, f["url"]]
    subprocess.run(cmd, check=True)
lg = cfg.get("logo")
if lg and not os.path.exists(os.path.join(g, lg["out"])):
    os.makedirs(os.path.join(g, "art"), exist_ok=True)
    frame = os.path.join(g, "art", "logo_frame.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(lg["t"]), "-i", os.path.join(g, lg["from"]),
                    "-frames:v", "1", frame], check=True)
    subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "logo_matte.py"), frame,
                    os.path.join(g, lg["out"]), str(lg.get("thresh", 150)), str(lg.get("upscale", 2.5))], check=True)
print("done")
