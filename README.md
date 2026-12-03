# retrogames

A tool that makes 20-second nostalgia edits of old video games for YouTube Shorts
(1080×1920, vertical).

**What an edit looks like**
1. **Intro (about 2.8s):** a Wii-style game disc spins up over the game's opening
   movie, and the title logo zooms toward the camera.
2. **Beat drop:** a white flash cuts straight into gameplay.
3. **The edit:** about 13 clips, each 2–4 beats long. The cuts follow the beats
   detected in the song, so they stay on the beat even when the tempo drifts.
4. **Ending:** the last clip fades to black on the final beat, then the music
   fades out over black.

Music is the game's own soundtrack. Low-res footage is AI-upscaled with
Real-ESRGAN (the anime/game video model).

## Use

```bash
./setup.sh                                   # once: Python packages + AI model weights
python3 tools/fetch.py games/brawl           # download sources, rebuild the logo
python3 tools/render.py games/brawl          # -> games/brawl/out/brawl_edit.mp4
```

For quick drafts, add `--preview` (half resolution) and/or `--no-ai` (no upscaling).

## Layout

| Path | What |
|---|---|
| `games/<game>/edit.json` | The edit: music and drop time, intro clip, clip list (`src`, start `t`, `beats`, crop `x`/`zoom`/`y`, `fx`, `speed`) |
| `games/<game>/sources.json` | Where every source file comes from (archive.org links; long videos are fetched as short chunks) |
| `tools/render.py` | Renders the edit: disc intro, beat-synced cuts, effects, action tracking, AI upscaling, audio mix |
| `tools/fetch.py` | Downloads the sources and cuts the logo out of a trailer frame |
| `tools/shots.py` | Shot detection and contact sheets for picking clips |
| `tools/crop_check.py` | Previews each clip's 9:16 crop before rendering |
| `tools/analyze_ref.py` | Breaks down a reference edit you like: cut timing vs beats, pace, frame grid (notes go in `references/`) |
| `tools/transcribe.py` | Local Whisper transcription (to find voice lines) |
| `tools/logo_matte.py` | Cuts a glowing logo out of a dark video frame |
| `tools/upscale.py` | Real-ESRGAN 4× upscaling on the CPU |

Footage, music and logos are **not** stored in this repository (they're
copyrighted). `fetch.py` re-downloads them when needed.
