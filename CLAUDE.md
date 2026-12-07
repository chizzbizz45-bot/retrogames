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
- **Handheld games get a game card, not a disc:** for 3DS games set
  `"disc": {"type": "3ds_card", "label_image": "art/label.png", "small_print": "<product code>"}`:
  a 3DS game card that flips like a coin, with a pretty frame from the footage as its label art
  (see `games/acnl-beauty`). The caption arches over the card.
- **Caption above the title:** every edit sets `"header": "The beauty of"` in edit.json: a
  white serif caption above the logo from the very first frame, so viewers know what the
  video is right away (the owner's call, Dec 2026, for retention). It curves around the top
  of the disc with a dark outline (the owner's request) and fades out at the drop.
- **Thumbnail:** every render also writes `out/<name>_thumb.png` (the intro just before the
  rush: big logo, caption, disc). Send it to the owner along with the MP4.
- **No voice lines.** Music only.
- Music: the game's own upbeat soundtrack. Pick the window so the strongest
  drop (a big rise in loudness, at a strong onset) lands at `pre_drop`.
  The drop is where the **main melody comes in**, not the first swell before it: check the
  bands (bass/mid/high) and pick the onset where the high band jumps (Galaxy: the owner heard
  the drop 1.2s after the loudness rise).
- Footage: **mostly real gameplay**. One or two iconic trailer shots are welcome,
  usually at the start, plus a trailer "group shot" as the finale.
- **Framing: never cut off a subject.** When a shot has more than one focus (two
  characters, a fighter and a boss), zoom out until all of them are fully in frame: lower
  that clip's `fit` (0.34 shows nearly the whole 16:9 frame as a band over the blurred
  fill) and centre `x` between them. Check every multi-character shot in the draft frames.
  Applies to every style, not just "beauty of".
- Pacing: 2–4 beats per clip, about 13 clips. Cuts must land on the real beats,
  which render.py's `beat_grid()` handles. Don't go back to a fixed BPM grid:
  live music drifts.
- Ending: fade to black on the last beat, hold black about 1.1s while the music
  fades out (`end_fade`, `black_hold`, `music_fade`).
- AI upscaling on (`upscale: "anime"`) for anything below about 900px tall.

## Lessons from reference edits (apply to every new edit)
Details per video are in `references/`. When the owner sends a new reference, analyze it
(`tools/analyze_ref.py`), add a file there and fold the takeaways in here; don't redo
existing edits unless asked.
- **Cut a hair early:** set `cut_lead: 0.05` in new edit.json files. Pro edits cut
  2–3 frames before the beat so the cut *feels* on it.
- **Impact on the cut:** choose each clip's `t` so its peak action (the hit, the punch,
  the landing, the explosion) happens in the first ~0.2s of the clip.
- **Variety:** for games made of modes/minigames/tracks/stages, one per clip, and never
  two neighbouring clips from the same one.
- **Optional one-beat burst:** 4–8 one-beat clips at the music's peak before the finale
  builds energy. Keep the rest at 2–4 beats (the owner asked for a calmer pace overall).
- **Payoff ending:** a gameplay payoff (K.O., strike, "YOU WIN", race finish) or the
  full-cast group shot makes the best last clip before the fade to black.
- **Short hook:** the intro is under 3s and shows the logo over the game's own attract
  scene; never pad it.

## Alternate style: "beauty of" (games/brawl-beauty, games/galaxy-beauty)
The owner called `games/galaxy-beauty` the best edit so far: copy its edit.json as the
template for new "beauty of" edits (strict cutscene/gameplay alternation, 4K longplay chunks,
lower `fit` on every two-subject shot, a calm establishing shot as the finale).
Made from a reference TikTok the owner liked (@axroneditsss, "the beauty of super
smash bros brawl"). Use it when asked for that feel; the house style above stays the default.
- About half cinematic scenes (cutscenes/opening movie/trailer), half real gameplay,
  alternating, with a full-cast group shot as the finale. The owner wants **only cinematic
  scenes or gameplay: no name-card shots or anything with text on it** (crop HUD labels
  like boss names off with `zoom`/`y`). Prefer medium/wide shots over face-filling close-ups.
- Zoomed out: top-level `fit: 0.72` shows more of each shot over a blurred fill above and
  below (the owner said the plain 9:16 crop felt too zoomed in); `push: 0.03`. Set
  `fit: 1` on `intro_clip` so the intro stays full-screen.
- Clip settings: `fx: "push"` (no punch/flash/shake).
- Top-level settings: `transition: {"type": "dissolve", "dur": 0.2}` (soft blurred
  crossfades centred on the beat), `grade: {"glow": 0.45, "warm": 0.06, "lift": 0.05}`,
  `intro.logo_steps: true` (logo jumps closer on each beat).
- `max_src_h: 1920` for 4K sources. (`label: "TEXT"` can draw a serif title on a clip, but the owner
  doesn't want text on the clips, so leave it off; the intro `header` is the exception.)
- Breaking down a reference video: rea-video (`rea-video decompose <file> --no-vlm`) gives
  cut times and tempo; its live-action/AI labels are wrong for game footage, so look at the frames.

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
   Official handheld trailers usually show the game inside a 3DS outline or a frame: crop to
   the screen with `crops` (find it by where pixels change over time; leave out caption text
   like "Follow us on Twitter" at the bottom). Dialogue boxes count as text: skip those moments.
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
