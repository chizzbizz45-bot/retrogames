"""Transcribe videos locally with faster-whisper and save word-level timestamps as JSON."""
import json, sys, os, subprocess
import numpy as np

def load_audio(path):
    raw = subprocess.run(["ffmpeg","-v","error","-i",path,"-ac","1","-ar","16000","-f","s16le","-"],capture_output=True,check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
from faster_whisper import WhisperModel
model = WhisperModel(os.environ.get("WHISPER_MODEL", "small.en"), device="cpu", compute_type="int8")
for path in sys.argv[1:]:
    out = os.path.splitext(path)[0] + ".words.json"
    segs, _ = model.transcribe(load_audio(path), word_timestamps=True, vad_filter=False, language="en")
    data = []
    for s in segs:
        data.append({"start": s.start, "end": s.end, "text": s.text.strip(),
                     "words": [{"w": w.word.strip(), "s": w.start, "e": w.end} for w in (s.words or [])]})
        print(f"[{os.path.basename(path)} {s.start:6.2f}-{s.end:6.2f}] {s.text.strip()}", flush=True)
    json.dump(data, open(out, "w"), indent=1)
