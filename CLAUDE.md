# retrogames: how to make a new edit

The owner runs a YouTube Shorts channel about video game nostalgia. A request
like "make an edit for <game>" means: build `games/<slug>/` and render a new edit
in the house style below, then send the owner the MP4.

## House style (the owner's preferences, decided over several rounds; keep them)
- About 20s total, 1080×1920, 30fps.
- Intro of about 2.8s: the spinning Wii-style disc (`disc.platform` = "Wii", or
  change it for other consoles) with the title logo zooming toward the camera,
  over **the game's opening/attract movie** (the scene the game plays when left
  idle), or else a very iconic trailer scene. The logo disappears at the drop.
- **No voice lines.** Music only.
- Music: the game's own upbeat soundtrack. Pick the window so the strongest
  drop (a big rise in loudness, at a strong onset) lands at `pre_drop`.
- Footage: **mostly real gameplay**. One or two iconic trailer shots are welcome,
  usually at the start, plus a trailer "group shot" as the finale.
- Pacing: 2–4 beats per clip, about 13 clips. Cuts must land on the real beats,
  which render.py's `beat_grid()` handles. Don't go back to a fixed BPM grid:
  live music drifts.
- Ending: fade to black on the last beat, hold black about 1.1s while the music
  fades out (`end_fade`, `black_hold`, `music_fade`).
- AI upscaling on (`upscale: "anime"`) for anything below about 900px tall.

## Workflow
1. `./setup.sh` (first time in a fresh machine).
2. Sources. YouTube refuses downloads from cloud machines (a bot check), and
   it must not be bypassed. Use archive.org: its `advancedsearch.php` API for
   `<game> trailer`, `gameplay`, `longplay`, `dolphin`, and the soundtrack.
   Never use ROMs or ISOs. Prefer HD captures (Dolphin emulator recordings) over
   480p trailers. For very long videos (longplays), grab 12s chunks with a
   `start`/`duration` entry instead of downloading the whole file. Record
   everything in `sources.json`, then run `tools/fetch.py`.
   Note: ffmpeg needs `-http_proxy "$HTTPS_PROXY"` for remote URLs (fetch.py does this).
3. Contact sheets: `tools/shots.py games/<slug>` for trailers. For gameplay,
   sample frames every few seconds. Look at them and pick moments with big,
   readable action. Avoid menus, text overlays, other games' footage and dark scenes.
4. Logo: find a frame of the title logo on a dark background, then set the
   `sources.json` `logo` entry (`tools/logo_matte.py`). Check it on a colored
   background before using it.
5. Write `edit.json` (copy `games/brawl/edit.json` as the template). Use
   `tools/crop_check.py` to set the crop `x` of each clip. `x: "auto"` follows
   the action, but it is fooled by water and waves, so set those by hand.
6. Draft: `tools/render.py games/<slug> --preview --no-ai`. Look at frames
   across the video (intro, every cut, ending), fix the crops, then do the full
   render (about 10 min with AI upscaling on 4 CPU cores).
7. Check: the music drop lands at `pre_drop`, no clip runs past the end of its
   shot (a `speed` < 1 stretches short shots), the last frame is black, and
   nothing is empty or cut off. Then send the MP4.

Never commit media (src/music/art/out/cache are gitignored).
