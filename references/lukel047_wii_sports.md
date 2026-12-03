# @lukel047: Wii Sports edit

https://www.tiktok.com/@lukel047/video/7679645742910180639 ("#wiisports #edit")
15.6s, 1080×1920, 60fps. Analyzed December 2026.

## What it does
- **Intro, 0–2.0s:** the game's own attract scene (a stadium crowd of Miis) with the
  "Wii Sports" logo growing toward the camera in the middle. Hard cut to gameplay on
  the first strong beat at 2.0s. Short: the hook is under 2 seconds.
- **Body, 2.0–14.1s:** 24 clips, **one cut on every beat** (117.5 BPM, 0.51s per clip,
  96 cuts/min). Every cut is a hard cut: no flash, no zoom punch, no dissolve.
- **Variety:** every clip is a different sport/mode (tennis, baseball, bowling, boxing,
  golf, then Resort: skydiving, wakeboarding, basketball, frisbee dog, airplane,
  swordplay, table tennis), so each cut changes the colours and the action.
- **Impact moments:** each clip is trimmed so its peak (the swing connecting, the ball
  hitting the pins, the punch landing) happens right at or just after the cut. Some
  clips already contain the game's own camera cut or replay angle, which adds a
  half-beat of motion inside the clip.
- **Cuts land early:** measured cuts are 0.05–0.07s (2–4 frames at 60fps) *before* the
  detected beat, consistently. A cut that arrives a hair early feels exactly on the beat.
- **Motion:** light motion trail/echo on fast moves (frame blending), so 0.5s clips still
  read as smooth motion rather than strobing.
- **Framing:** full-screen 9:16 crops, medium shots, subject centred.
- **Ending:** the game's own payoff text, "YOU WIN" (Wii Sports Resort), as the last
  clip, cut to black at 14.1s, the music fades out by 15.5s.
- **Music:** a vocal track (trending sound), 117.5 BPM, steady energy, no big drop:
  the energy comes from the cut rate instead.

## What we adopt
- `cut_lead: 0.05` in edit.json (render.py cuts that much before each beat).
- Pick every clip's `t` so its impact lands in the first ~0.2s of the clip.
- For games made of many modes/minigames/tracks/stages (Wii Sports, Wii Party,
  Mario Party, Mario Kart, Smash stages): one mode per clip, never two neighbours
  from the same mode.
- Optional burst: 4–8 one-beat clips at the music's peak, before the finale. The owner
  asked earlier for a slower pace overall, so keep the rest at 2–4 beats.
- A gameplay payoff moment (a K.O., a strike, "YOU WIN", a race finish) is a strong
  final clip before the fade to black. It is gameplay, not a name card.

## What we don't adopt
- The trending vocal track: the owner chose the games' own music.
- Tight full-screen crops: the owner prefers our zoomed-out framing (`fit`).
- Motion-trail echo: not built into render.py yet; ask the owner before adding it.
