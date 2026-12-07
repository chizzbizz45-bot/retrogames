"""Render a nostalgia edit (9:16 Short) from a game's edit.json.

usage: python3 tools/render.py games/<game> [--preview] [--no-ai]
  --preview  half resolution (540x960), for quick checks
  --no-ai    skip AI upscaling (much faster draft)

Timeline
  0 .. pre_drop      : Wii-style disc spins up, title logo zooms toward the
                       camera, voice line plays, disc rushes into the screen
  pre_drop (= drop)  : white flash, title gone, beat-synced gameplay cuts
  end                : last clip fades to black on the final beat, music fades out over black
"""
import json, math, os, subprocess, sys
import cv2
import numpy as np
import librosa
from PIL import Image, ImageDraw, ImageFont, ImageFilter

GDIR = sys.argv[1].rstrip("/")
PREVIEW = "--preview" in sys.argv
CFG = json.load(open(f"{GDIR}/edit.json"))
if "--no-ai" in sys.argv:  # fast drafts: skip Real-ESRGAN
    CFG["upscale"] = None
W, H = (540, 960) if PREVIEW else (1080, 1920)
FPS = CFG.get("fps", 30)
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def p(rel):
    return os.path.join(GDIR, rel)


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = min(max(x, 0.0), 1.0)
    return x ** 3


# ---------------------------------------------------------------- music + beats
def beat_grid():
    """Cut points on the output timeline: the drop, then the music's real beats.

    Live/orchestral music drifts in tempo, so instead of a fixed BPM grid we use
    the beats detected in the track, each nudged onto the nearest strong hit.
    """
    m = CFG["music"]
    pre = CFG["pre_drop"]
    m_start = m["drop"] - pre
    hop = 256
    y, sr = librosa.load(p(m["file"]), sr=22050, mono=True, offset=m_start, duration=60)
    env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    tempo, beats = librosa.beat.beat_track(onset_envelope=env, sr=sr, hop_length=hop, units="time",
                                           start_bpm=m.get("bpm", 120), tightness=m.get("tightness", 60))
    on = librosa.onset.onset_detect(onset_envelope=env, sr=sr, hop_length=hop, units="time")
    st = env[librosa.time_to_frames(on, sr=sr, hop_length=hop)]
    strong = on[st > np.percentile(st, 55)]
    grid = [pre]
    pre_beats = [float(bt) for bt in beats if bt < pre - 0.1]
    for bt in beats:
        if bt < pre + 0.2:
            continue
        near = strong[np.abs(strong - bt) < 0.09]
        grid.append(float(near[np.argmin(np.abs(near - bt))]) if len(near) else float(bt))
    # cut a hair before each beat (not the drop): editors do this so cuts feel exactly on it
    lead = CFG.get("cut_lead", 0.0)
    grid = [grid[0]] + [g - lead for g in grid[1:]]
    period = float(np.median(np.diff(grid)))
    while len(grid) < 200:
        grid.append(grid[-1] + period)
    return grid, period, pre_beats


# ---------------------------------------------------------------- disc artwork
def make_disc(size):
    """Printed Wii-style disc with the game's logo, RGBA."""
    S = size * 2  # supersample
    R = S // 2
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = (R, R)
    dc = CFG.get("disc", {})
    label = tuple(int(dc.get("label", "#f4f4f4").lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))

    def circ(r, fill):
        d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=fill)

    circ(R - 1, (205, 210, 218, 255))            # outer edge (plastic rim)
    circ(int(R * 0.985), label + (255,))          # printed label
    # subtle radial shading on the label
    shade = Image.new("L", (S, S), 0)
    sd = ImageDraw.Draw(shade)
    for i in range(40):
        rr = int(R * 0.985 * (1 - i / 40))
        sd.ellipse([R - rr, R - rr, R + rr, R + rr], fill=int(28 * (1 - i / 40) ** 2))
    img = Image.composite(Image.new("RGBA", (S, S), (150, 155, 165, 255)), img,
                          Image.eval(shade, lambda v: v))
    d = ImageDraw.Draw(img)
    circ(int(R * 0.985), None)
    # clear hub + stacking ring + hole
    circ(int(R * 0.30), (200, 206, 214, 255))
    circ(int(R * 0.29), (226, 230, 236, 255))
    circ(int(R * 0.215), (175, 182, 192, 255))
    circ(int(R * 0.205), (236, 239, 243, 255))
    circ(int(R * 0.155), (190, 196, 205, 255))
    circ(int(R * 0.075), (0, 0, 0, 0))
    # logo on the upper half of the label
    logo = Image.open(p(CFG["logo"])).convert("RGBA")
    lw = int(R * 1.22)
    logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
    img.alpha_composite(logo, (R - lw // 2, int(R * 0.62) - logo.height // 2))
    # platform text + small print on the lower half
    plat = dc.get("platform", "Wii")
    f = ImageFont.truetype(FONT_BOLD, int(R * 0.16))
    tw = d.textlength(plat, font=f)
    d.text((R - tw / 2, int(R * 1.38)), plat, font=f, fill=(160, 164, 172, 255))
    f2 = ImageFont.truetype(FONT_BOLD, int(R * 0.045))
    small = dc.get("small_print", "")
    if small:
        tw = d.textlength(small, font=f2)
        d.text((R - tw / 2, int(R * 1.62)), small, font=f2, fill=(150, 150, 158, 255))
    # punch the hole for real
    mask = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([1, 1, S - 2, S - 2], fill=255)
    md.ellipse([R - R * 0.075, R - R * 0.075, R + R * 0.075, R + R * 0.075], fill=0)
    img.putalpha(Image.fromarray(np.minimum(np.array(img.getchannel("A")), np.array(mask))))
    return img.resize((size, size), Image.LANCZOS)


def make_card(cw, ch):
    """Nintendo 3DS game card (front with label art + logo, back with contacts), RGBA images.
    disc: {"type": "3ds_card", "label_image": "art/....png", "small_print": "CTR-P-EGDE"}"""
    S = 2  # supersample
    w, h = cw * S, ch * S
    dc = CFG.get("disc", {})

    def body(fill):
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        r = int(w * 0.06)
        d.rounded_rectangle([0, 0, w - 1, h - 1], r, fill=fill)
        c = int(w * 0.11)                                   # the cut corner, top right
        d.polygon([(w - c, 0), (w, 0), (w, c)], fill=(0, 0, 0, 0))
        return im, d

    front, d = body((200, 203, 209, 255))
    d.rectangle([int(w * 0.10), int(h * 0.035), int(w * 0.80), int(h * 0.075)], fill=(184, 188, 195, 255))  # grip ridge
    lx0, ly0, lx1, ly1 = int(w * 0.06), int(h * 0.12), int(w * 0.94), int(h * 0.95)
    lw_, lh_ = lx1 - lx0, ly1 - ly0
    band = int(lh_ * 0.14)
    art = Image.new("RGBA", (lw_, lh_), (250, 250, 248, 255))
    if dc.get("label_image"):
        li = Image.open(p(dc["label_image"])).convert("RGBA")
        sc = max(lw_ / li.width, (lh_ - band) / li.height)
        li = li.resize((int(li.width * sc) + 1, int(li.height * sc) + 1), Image.LANCZOS)
        ox, oy = (li.width - lw_) // 2, (li.height - (lh_ - band)) // 2
        art.paste(li.crop((ox, oy, ox + lw_, oy + lh_ - band)), (0, band))
        # soft white glow behind the logo so it reads over the picture
        g = Image.new("L", (lw_, lh_), 0)
        ImageDraw.Draw(g).ellipse([int(lw_ * 0.08), int(lh_ * 0.16), int(lw_ * 0.92), int(lh_ * 0.70)], fill=150)
        g = g.filter(ImageFilter.GaussianBlur(lw_ * 0.08))
        art = Image.composite(Image.new("RGBA", (lw_, lh_), (255, 255, 255, 255)), art, g)
    ad = ImageDraw.Draw(art)
    ad.rectangle([0, 0, lw_, band], fill=(255, 255, 255, 255))
    f = ImageFont.truetype(FONT_BOLD, int(band * 0.52))
    ad.text((int(lw_ * 0.05), band // 2), "Nintendo", font=f, fill=(200, 20, 30, 255), anchor="lm")
    x3 = int(lw_ * 0.05) + ad.textlength("Nintendo ", font=f)
    ad.text((x3, band // 2), "3DS", font=f, fill=(40, 40, 44, 255), anchor="lm")
    if dc.get("small_print"):
        f2 = ImageFont.truetype(FONT_BOLD, int(band * 0.32))
        ad.text((int(lw_ * 0.95), band // 2), dc["small_print"], font=f2, fill=(120, 120, 128, 255), anchor="rm")
    logo = Image.open(p(CFG["logo"])).convert("RGBA")
    lgw = int(lw_ * 0.86)
    logo = logo.resize((lgw, int(logo.height * lgw / logo.width)), Image.LANCZOS)
    art.alpha_composite(logo, ((lw_ - lgw) // 2, int(band + (lh_ - band) * 0.44) - logo.height // 2))
    m = Image.new("L", (lw_, lh_), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, lw_ - 1, lh_ - 1], int(w * 0.025), fill=255)
    front.paste(art, (lx0, ly0), m)

    back, d = body((92, 96, 104, 255))
    for i in range(14):                                      # contacts
        x = int(w * (0.10 + i * 0.058))
        d.rectangle([x, int(h * 0.86), x + int(w * 0.035), int(h * 0.96)], fill=(212, 175, 70, 255))
    fb = ImageFont.truetype(FONT_BOLD, int(h * 0.09))
    d.text((w // 2, int(h * 0.42)), "Nintendo", font=fb, fill=(112, 116, 125, 255), anchor="mm")
    return [np.array(im.resize((cw, ch), Image.LANCZOS)).astype(np.float32) / 255 for im in (front, back)]


def card_view(front, back, ang):
    """The card turned ang degrees about its vertical axis, with perspective; RGBA float, padded."""
    ch, cw = front.shape[:2]
    pad = int(cw * 0.25)
    Wc, Hc = cw + 2 * pad, ch + 2 * pad
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    img = front if ca >= 0 else back[:, ::-1]
    f = cw * 2.6
    pts = []
    for x, y in [(-cw / 2, -ch / 2), (cw / 2, -ch / 2), (cw / 2, ch / 2), (-cw / 2, ch / 2)]:
        X, Z = x * ca, x * sa
        k = f / (f + Z)
        pts.append([Wc / 2 + X * k, Hc / 2 + y * k])
    if abs(ca) < 0.02:
        return np.zeros((Hc, Wc, 4), np.float32)
    src = np.float32([[0, 0], [cw, 0], [cw, ch], [0, ch]])
    M = cv2.getPerspectiveTransform(src, np.float32(pts))
    out = cv2.warpPerspective(np.ascontiguousarray(img), M, (Wc, Hc), flags=cv2.INTER_LINEAR)
    # light falls off as it turns away
    out[..., :3] *= 0.75 + 0.25 * abs(ca)
    return out


def disc_sheen(size):
    """Static specular highlight (does not rotate) so the spin reads as shiny."""
    S = size
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    cx = cy = S / 2
    ang = np.arctan2(yy - cy, xx - cx)
    r = np.hypot(xx - cx, yy - cy) / (S / 2)
    streak = np.exp(-((np.sin(ang - 0.9)) ** 2) / 0.02) + 0.6 * np.exp(-((np.sin(ang + 2.3)) ** 2) / 0.015)
    a = np.clip(streak * 0.55 * (r < 0.99) * (r > 0.08), 0, 1)
    # rainbow tint on the rim, like a real disc
    hue = ((ang / (2 * np.pi)) + 0.5) % 1.0
    rgb = np.stack([0.5 + 0.5 * np.cos(2 * np.pi * (hue + k / 3)) for k in range(3)], -1)
    col = 255 * (0.65 + 0.35 * rgb)
    rim = ((r > 0.93) & (r < 0.99)).astype(np.float32) * 0.35
    alpha = np.clip(a + rim, 0, 1)
    return np.dstack([col, alpha * 255]).astype(np.uint8)


# ---------------------------------------------------------------- intro frames
class Intro:
    def __init__(self, pre_beats=()):
        self.pre_beats = list(pre_beats)
        self.ds = int(W * 0.86)
        self.card = CFG.get("disc", {}).get("type") == "3ds_card"
        if self.card:
            self.cw, self.chh = int(W * 0.74), int(W * 0.70)
            self.front, self.back = make_card(self.cw, self.chh)
        else:
            self.disc = np.array(make_disc(self.ds)).astype(np.float32) / 255
            self.sheen = disc_sheen(self.ds).astype(np.float32) / 255
        logo = Image.open(p(CFG["logo"])).convert("RGBA")
        self.logo = logo
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.hypot((xx - W / 2) / W, (yy - H / 2) / H)
        bg = np.clip(1 - r * 1.6, 0, 1)[..., None]
        top = np.array(CFG.get("intro_bg", [18, 28, 60]), np.float32)
        self.bg = (bg * top + (1 - bg) * np.array([4, 5, 10], np.float32)) / 255
        self.vig = np.clip(1 - r * 1.9, 0, 1)[..., None] * 0.25
        self.bgclip = read_clip(CFG["intro_clip"], int(CFG["pre_drop"] * FPS) + 2) if CFG.get("intro_clip") else None
        sh = np.zeros((self.ds + 80, self.ds + 80, 4), np.float32)
        if self.card:
            cv2.rectangle(sh, ((self.ds + 80 - self.cw) // 2, (self.ds + 80 - self.chh) // 2 + 18),
                          ((self.ds + 80 + self.cw) // 2, (self.ds + 80 + self.chh) // 2 + 18), (0, 0, 0, 0.6), -1)
        else:
            cv2.circle(sh, ((self.ds + 80) // 2, (self.ds + 80) // 2 + 18), self.ds // 2, (0, 0, 0, 0.75), -1)
        self.shadow = cv2.GaussianBlur(sh, (0, 0), 22)
        I = CFG["intro"]
        self.t_logo, self.t_rush = I["logo_in"], I["rush"]
        # where the caption arcs: over the disc's rim, or a gentler arch over the card's top edge
        top = H * 0.5 - H * 0.03 - (self.chh / 2 if self.card else self.ds / 2)
        # ...and above the zooming logo at its largest, so a tall logo never runs into the caption
        top = min(top, H * 0.42 - W * 0.9 * 1.1 * logo.height / logo.width / 2)
        self.header = header_layer(CFG["header"], top, None if self.card else self.ds / 2) if CFG.get("header") else None

    def angle(self, t):
        # spin-up: angular velocity ramps like a drive starting (deg)
        w0, w1 = 40, 1500
        T = CFG["pre_drop"]
        k = min(t / T, 1)
        return w0 * t + (w1 - w0) * T * (k ** 3) / 3

    def frame(self, t, still=False):
        pre = CFG["pre_drop"]
        if self.bgclip is not None:
            i = min(int(round(t * FPS)), len(self.bgclip) - 1)
            g = self.bgclip[i].astype(np.float32) / 255
            dim = CFG["intro_clip"].get("dim", 0.55)
            out = g * (dim + (1 - dim) * self.vig)
        else:
            out = self.bg.copy()
        # disc scale: pop in, then rush toward camera before the drop
        s = 0.82 + 0.18 * ease_out(t / 0.45)
        rush = ease_in((t - self.t_rush) / (pre - self.t_rush)) if t > self.t_rush else 0
        s *= 1 + 3.2 * rush
        # motion blur: average several rotations when spinning fast
        a = 0 if still else self.angle(t)
        da = 0 if still else self.angle(t + 1 / FPS) - a
        if self.card:
            # the card turns like a coin (slower than the disc spins), blurred while fast
            k = CFG["disc"].get("spin", 0.3)
            a, da = a * k, da * k
            n = int(min(24, max(1, abs(da) / 3)))
            rgba = sum(card_view(self.front, self.back, a + da * i / n) for i in range(n)) / n
            hh, ww = rgba.shape[:2]
            rgba = cv2.resize(rgba, (int(ww * s), int(hh * s)), interpolation=cv2.INTER_LINEAR)
        else:
            n = int(min(48, max(1, abs(da) / 1.5)))
            acc = np.zeros_like(self.disc)
            for i in range(n):
                M = cv2.getRotationMatrix2D((self.ds / 2, self.ds / 2), a + da * i / n, 1)
                acc += cv2.warpAffine(self.disc, M, (self.ds, self.ds), flags=cv2.INTER_LINEAR)
            disc = acc / n
            sh = self.sheen
            rgb = disc[..., :3] * (1 - sh[..., 3:]) + sh[..., :3] * sh[..., 3:] * 0.9 + disc[..., :3] * sh[..., 3:] * 0.1
            rgba = np.dstack([rgb, disc[..., 3]])
            sz = int(self.ds * s)
            rgba = cv2.resize(rgba, (sz, sz), interpolation=cv2.INTER_LINEAR)
        cy = int(H * 0.5 - H * 0.03 * (1 - rush))
        shd = cv2.resize(self.shadow, (int(self.shadow.shape[1] * s), int(self.shadow.shape[0] * s)))
        out = paste(out, shd, W // 2, cy)
        out = paste(out, rgba, W // 2, cy)
        # title logo zooming toward the screen
        if t >= self.t_logo:
            k = (t - self.t_logo) / (pre - self.t_logo)
            steps = [b for b in self.pre_beats if b > self.t_logo + 0.1]
            if CFG["intro"].get("logo_steps") and steps:
                # jump closer on each beat (eased over ~0.12s), like a zoom keyed to the music
                done = sum(ease_out((t - b) / 0.12) for b in steps if t >= b)
                ls = 0.62 + 0.48 * done / len(steps)
            else:
                ls = 0.62 + 0.42 * ease_out(min(k * 1.2, 1)) + 0.10 * k
            pop = 1 + 0.25 * max(0, 1 - (t - self.t_logo) / 0.12)
            lw = int(W * 0.9 * ls * pop)
            lg = self.logo.resize((lw, int(self.logo.height * lw / self.logo.width)), Image.LANCZOS)
            lg = np.array(lg).astype(np.float32) / 255
            lg[..., 3] *= min(1, (t - self.t_logo) / 0.08)
            # dark glow behind for legibility
            pd = int(lw / 10)  # room for the blur, so the glow doesn't stop in a box at the logo's edges
            glow = cv2.GaussianBlur(np.pad(lg[..., 3], pd), (0, 0), lw / 40)
            out = out * (1 - 0.45 * paste_alpha(glow, W, H, W // 2, int(H * 0.42)))[..., None]
            out = paste(out, lg, W // 2, int(H * 0.42))
        # "The beauty of" caption above the title, on screen from the first frame
        if self.header is not None:
            ha, hsh = self.header
            k = 1 - rush
            out = out * (1 - 0.55 * k * hsh)[..., None]
            al = ha[..., 3:] * k
            out = out * (1 - al) + ha[..., :3] * al
        # brighten toward the flash
        if rush > 0:
            out = out + (1 - out) * (rush ** 2) * 0.9
        return np.clip(out, 0, 1)


def header_layer(hd, top, R=None):
    """Caption above the title in the intro, curved around the top of the disc, white with a
    dark outline. hd: "text" or {"text", "size", "font", "outline", "gap", "curve": false, "y"}."""
    if isinstance(hd, str):
        hd = {"text": hd}
    size = int(W * hd.get("size", 0.12))
    font = ImageFont.truetype(hd.get("font", "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf"), size)
    stroke = max(2, int(size * hd.get("outline", 0.07)))
    ink = dict(fill=(255, 255, 255, 255), stroke_width=stroke, stroke_fill=(8, 10, 24, 255))
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    text = hd["text"]
    if hd.get("curve", True):
        # letters' centre line: an arc whose top sits just above the shape's top edge (y = top);
        # around a disc it follows the rim (R), over a card it is a gentler arch
        ytop = top - W * hd.get("gap", 0.03) - size * 0.45
        r = (R + W * hd.get("gap", 0.03) + size * 0.45) if R else W * hd.get("radius", 0.85)
        cx, cy = W / 2, ytop + r
        adv = [font.getlength(ch) for ch in text]
        tot = sum(adv)
        pos = -tot / 2
        cs = int(size * 2)
        for ch, a in zip(text, adv):
            th = (pos + a / 2) / r                               # radians clockwise from the top
            pos += a
            if ch == " ":
                continue
            g = Image.new("RGBA", (cs, cs), (0, 0, 0, 0))
            ImageDraw.Draw(g).text((cs / 2, cs / 2), ch, font=font, anchor="mm", **ink)
            g = g.rotate(-math.degrees(th), resample=Image.BICUBIC)
            x, y = cx + r * math.sin(th), cy - r * math.cos(th)
            im.alpha_composite(g, (int(round(x - cs / 2)), int(round(y - cs / 2))))
    else:
        d = ImageDraw.Draw(im)
        d.text((W / 2, int(H * hd.get("y", 0.155))), text, font=font, anchor="mm", **ink)
    a = np.array(im).astype(np.float32) / 255
    return a, cv2.GaussianBlur(a[..., 3], (0, 0), size * 0.12)


def paste(base, rgba, cx, cy):
    h, w = rgba.shape[:2]
    x0, y0 = cx - w // 2, cy - h // 2
    bx0, by0 = max(0, x0), max(0, y0)
    bx1, by1 = min(base.shape[1], x0 + w), min(base.shape[0], y0 + h)
    if bx1 <= bx0 or by1 <= by0:
        return base
    src = rgba[by0 - y0:by1 - y0, bx0 - x0:bx1 - x0]
    a = src[..., 3:4]
    base[by0:by1, bx0:bx1] = base[by0:by1, bx0:bx1] * (1 - a) + src[..., :3] * a
    return base


def paste_alpha(alpha, Wd, Hd, cx, cy):
    out = np.zeros((Hd, Wd), np.float32)
    h, w = alpha.shape
    x0, y0 = cx - w // 2, cy - h // 2
    bx0, by0, bx1, by1 = max(0, x0), max(0, y0), min(Wd, x0 + w), min(Hd, y0 + h)
    out[by0:by1, bx0:bx1] = alpha[by0 - y0:by1 - y0, bx0 - x0:bx1 - x0]
    return out


# ---------------------------------------------------------------- gameplay clips
def read_clip(c, n_frames):
    """Return n_frames uint8 RGB frames (H, W) for a clip, cropped to 9:16.

    x: 0..1 fixed horizontal focus, or "auto" to follow on-screen action.
    """
    src = p(c["src"])
    crop = CFG.get("crops", {}).get(c["src"])  # [w, h, x, y] to strip bars
    speed = c.get("speed", 1.0)
    vf = []
    if crop:
        vf.append("crop=%d:%d:%d:%d" % tuple(crop))
    mh = c.get("max_h", CFG.get("max_src_h", 1080))  # keep more of 4K sources: they are cropped to 9:16 after this
    vf += [f"setpts=PTS/{speed}", f"fps={FPS}", f"scale=-2:min(ih\\,{mh})"]
    # find frame size from a png probe
    info = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(c["t"]), "-i", src, "-frames:v", "1", "-vf", ",".join(vf),
                           "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True, check=True).stdout
    sh, sw = cv2.imdecode(np.frombuffer(info, np.uint8), 1).shape[:2]
    cmd = ["ffmpeg", "-v", "error", "-ss", str(c["t"]), "-i", src, "-t", str(n_frames / FPS * speed + 0.5),
           "-vf", ",".join(vf), "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, sh, sw, 3)
    if len(fr) < n_frames:
        fr = np.concatenate([fr, np.repeat(fr[-1:], n_frames - len(fr), 0)])
    fr = fr[:n_frames]
    zoom = c.get("zoom", 1.0)
    ch = int(sh / zoom)
    cw = min(sw, int(round(ch * 9 / 16)))
    y0 = int((sh - ch) * c.get("y", 0.5))
    xv = c.get("x", 0.5)
    if xv == "auto":
        xs = focus_track(fr, cw)
    elif isinstance(xv, list):  # [start, end] slow pan
        xs = list(np.linspace(xv[0], xv[1], len(fr)))
    else:
        xs = [xv] * len(fr)
    crops = np.stack([f[y0:y0 + ch, int(round((sw - cw) * fx)):int(round((sw - cw) * fx)) + cw] for f, fx in zip(fr, xs)])
    fit = c.get("fit", CFG.get("fit"))  # <1: zoom out, showing a wider slice over a blurred fill
    if fit and fit < 1:
        cw2 = min(sw, int(round(cw / fit)))
        crops = np.stack([f[y0:y0 + ch, int(round((sw - cw2) * fx)):int(round((sw - cw2) * fx)) + cw2]
                          for f, fx in zip(fr, xs)])
    else:
        fit = None
    oh = H if not fit else int(round(W * crops.shape[1] / crops.shape[2])) // 2 * 2  # output height of the picture
    model = CFG.get("upscale", "anime")
    ai = bool(model) and ch < CFG.get("upscale_below", 900)
    if ai:
        crops = ai_upscale_cached(c, n_frames, crops, model, oh)
    out = []
    sat = CFG.get("saturation", 1.18)
    for k, im in enumerate(crops):
        im = cv2.resize(np.ascontiguousarray(im), (W, oh), interpolation=cv2.INTER_AREA if ai else cv2.INTER_LANCZOS4)
        if fit:
            # fill above/below with a blurred, darkened, enlarged copy of the same picture
            bw = int(round(W * H / oh))
            bg = cv2.resize(cv2.resize(im, (bw // 4, H // 4), interpolation=cv2.INTER_AREA), (bw, H))
            x0 = (bw - W) // 2
            bg = cv2.GaussianBlur(bg[:, x0:x0 + W], (0, 0), W * 0.02).astype(np.float32) * 0.5
            y = (H - oh) // 2
            bg[y:y + oh] = im
            im = bg.astype(np.uint8)
        bl = cv2.GaussianBlur(im, (0, 0), 2.0)
        amt = 0.25 if ai else 0.7
        im = cv2.addWeighted(im, 1 + amt, bl, -amt, 0)
        hsv = cv2.cvtColor(im, cv2.COLOR_RGB2HSV).astype(np.float32)
        hsv[..., 1] = np.clip(hsv[..., 1] * sat, 0, 255)
        im = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)
        im = np.clip((im.astype(np.float32) - 128) * 1.06 + 128, 0, 255).astype(np.uint8)
        out.append(im)
    return np.stack(out)


def ai_upscale_cached(c, n_frames, crops, model, oh=None):
    """Real-ESRGAN 4x on the cropped frames, cached on disk per clip."""
    import hashlib
    oh = oh or H
    key = hashlib.md5(json.dumps([c, n_frames, crops.shape, model, CFG.get("crops", {}).get(c["src"]), oh],
                                 sort_keys=True).encode()).hexdigest()[:16]
    path = p(f"cache/up_{key}.mp4")
    if os.path.exists(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.uint8).reshape(-1, oh, W, 3)[:len(crops)]
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import upscale
    up = upscale.upscale4(crops, model)
    # store at output size to keep the cache small
    up = np.stack([cv2.resize(u, (W, oh), interpolation=cv2.INTER_AREA) for u in up])
    os.makedirs(p("cache"), exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{oh}", "-r", str(FPS),
                    "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "10", "-pix_fmt", "yuv444p", path],
                   input=up.tobytes(), check=True)
    print(f"  AI-upscaled {len(up)} frames ({c.get('note', c['src'])})", flush=True)
    return up


def focus_track(fr, cw):
    """Horizontal crop position (0..1) per frame that follows the motion."""
    n, sh, sw = fr.shape[:3]
    small = [cv2.cvtColor(cv2.resize(f, (192, int(192 * sh / sw))), cv2.COLOR_RGB2GRAY).astype(np.float32) for f in fr]
    h = small[0].shape[0]
    band = slice(int(h * 0.12), int(h * 0.75))  # skip timer/HUD rows
    cols = np.arange(192, dtype=np.float32)
    cent = []
    for i in range(n):
        a, b = small[max(0, i - 2)], small[min(n - 1, i + 2)]
        e = np.abs(b - a)[band].sum(0)
        e = np.maximum(e - np.median(e) * 1.5, 0)
        cent.append(float((e * cols).sum() / e.sum()) / 192 if e.sum() > 50 else np.nan)
    cent = np.array(cent)
    if np.all(np.isnan(cent)):
        cent[:] = 0.5
    idx = np.arange(n)
    ok = ~np.isnan(cent)
    cent = np.interp(idx, idx[ok], cent[ok])
    # heavy smoothing so the virtual camera glides instead of jittering
    k = max(3, int(FPS * 0.6)) | 1
    pad = np.pad(cent, k, mode="edge")
    cent = np.convolve(pad, np.ones(k) / k, "same")[k:-k]
    # median of whole clip blended in keeps it steady on short clips
    cent = 0.6 * cent + 0.4 * np.median(cent)
    frac = cw / sw
    return list(np.clip((cent - frac / 2) / max(1e-6, 1 - frac), 0, 1))


def clip_fx(frame, i, n, c):
    """Per-frame effects: slow push-in, entry punch-zoom and flash."""
    f = frame.astype(np.float32) / 255
    k = i / max(1, n - 1)
    z = 1 + CFG.get("push", 0.06) * k
    fx = c.get("fx", "punch")
    if fx in ("punch", "flash") and i < 4:
        z += 0.12 * (1 - i / 4)
    if fx == "shake" and i < 6:
        dx, dy = (np.random.rand(2) - 0.5) * W * 0.03 * (1 - i / 6)
    else:
        dx = dy = 0
    if z != 1 or dx or dy:
        M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z)
        M[:, 2] += (dx, dy)
        f = cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    if fx == "flash" and i < 3:
        f = f + (1 - f) * (0.7 * (1 - i / 3))
    return f


def grade(f):
    """Optional look from edit.json "grade": soft bloom, lifted blacks, warm tint."""
    g = CFG.get("grade")
    if not g:
        return f
    glow = g.get("glow", 0)
    if glow:
        hi = np.clip((f - 0.55) / 0.45, 0, 1)
        bl = cv2.GaussianBlur(hi, (0, 0), W * 0.018)
        f = 1 - (1 - f) * (1 - bl * glow)
    warm = g.get("warm", 0)
    if warm:
        f = f * np.array([1 + warm * 0.6, 1.0, 1 - warm], np.float32)
    lift = g.get("lift", 0)
    if lift:
        f = lift * np.array([1.0, 0.92, 0.85], np.float32) + f * (1 - lift)
    return np.clip(f, 0, 1)


_label_cache = {}


def label_layer(text):
    """Big letter-spaced serif title (e.g. a character name), as an RGBA float layer."""
    if text not in _label_cache:
        st = CFG.get("label_style", {})
        size = int(W * st.get("size", 0.2))
        font = ImageFont.truetype(st.get("font", "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"), size)
        space = int(size * st.get("spacing", 0.06))
        widths = [font.getbbox(ch)[2] - font.getbbox(ch)[0] for ch in text]
        tw = sum(widths) + space * (len(text) - 1)
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        x, y = (W - tw) // 2, int(H * st.get("y", 0.72)) - size // 2
        for ch, w in zip(text, widths):
            d.text((x - font.getbbox(ch)[0], y), ch, font=font, fill=(255, 255, 255, 255))
            x += w + space
        a = np.array(im).astype(np.float32) / 255
        sh = cv2.GaussianBlur(a[..., 3], (0, 0), size * 0.08)
        _label_cache[text] = (a, sh)
    return _label_cache[text]


def draw_label(f, text, t_in, dur):
    """Fade the label in with a slight settle, hold, fade out before the clip ends."""
    a, sh = label_layer(text)
    k = min(1, t_in / 0.18) * min(1, max(0, (dur - t_in) / 0.15))
    if k <= 0:
        return f
    op = CFG.get("label_style", {}).get("opacity", 0.9)
    s = 1 + 0.06 * (1 - ease_out(t_in / 0.35))
    if s != 1:
        M = cv2.getRotationMatrix2D((W / 2, H * 0.72), 0, s)
        a = cv2.warpAffine(a, M, (W, H))
        sh = cv2.warpAffine(sh, M, (W, H))
    f = f * (1 - 0.35 * k * sh)[..., None]
    al = a[..., 3:] * k * op
    return f * (1 - al) + a[..., :3] * al


def blend_cut(fa, fb, w):
    """Soft dissolve from fa to fb (w 0..1): crossfade with a blur and push that peak mid-way."""
    w = w * w * (3 - 2 * w)
    peak = 1 - abs(2 * w - 1)
    if peak > 0.05:
        sig = W * 0.006 * peak
        fa = cv2.GaussianBlur(fa, (0, 0), sig)
        fb = cv2.GaussianBlur(fb, (0, 0), sig)
        M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1 + 0.05 * w)
        fa = cv2.warpAffine(fa, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    return fa * (1 - w) + fb * w


# ---------------------------------------------------------------- main
def main():
    pre = CFG["pre_drop"]
    grid, period, pre_beats = beat_grid()
    # lay clips on beats
    segs, bi = [], 0
    for c in CFG["clips"]:
        a, b = grid[bi], grid[bi + c["beats"]]
        segs.append((a, b, c))
        bi += c["beats"]
    last_end = segs[-1][1]
    total = last_end + CFG.get("black_hold", 1.0)
    print(f"tempo {60 / period:.1f} bpm, {len(segs)} clips, total {total:.2f}s")

    os.makedirs(p("out"), exist_ok=True)
    name = "preview" if PREVIEW else CFG.get("name", "edit")
    vtmp = p(f"out/{name}_video.mp4")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                            "-pix_fmt", "yuv420p", vtmp], stdin=subprocess.PIPE)
    intro = Intro(pre_beats)
    tr = CFG.get("transition") or {}
    ov = tr.get("dur", 0.2) if tr.get("type") == "dissolve" else 0  # centred on the beat
    ovf = int(round(ov * FPS)) + 2
    nlen = []
    for si, (a, b, c) in enumerate(segs):
        nlen.append(int(round((b - a) * FPS)) + (int(round((total - last_end) * FPS)) + 2 if si == len(segs) - 1 else 0))

    def clip(si):
        if si not in cache:
            for k in [k for k in cache if abs(k - si) > 1]:
                del cache[k]
            cache[si] = read_clip(segs[si][2], nlen[si] + ovf)
        return cache[si]

    def seg_frame(si, t):
        a, b, c = segs[si]
        fr = clip(si)
        i = min(max(int(round((t - a) * FPS)), 0), len(fr) - 1)
        return clip_fx(fr[i], i, nlen[si], c)

    nframes = int(round(total * FPS))
    fade = CFG.get("end_fade", 0.6)
    afade = CFG.get("music_fade", 1.8)
    cache = {}
    for fi in range(nframes):
        t = fi / FPS
        if t < pre:
            f = grade(intro.frame(t))
        else:
            for si, (a, b, c) in enumerate(segs):
                if a <= t < b or si == len(segs) - 1:
                    break
            f = seg_frame(si, t)
            if ov and si + 1 < len(segs) and t >= b - ov / 2:      # dissolve into the next clip
                f = blend_cut(f, seg_frame(si + 1, b), (t - (b - ov / 2)) / ov)
            elif ov and si > 0 and t < a + ov / 2:                  # finish the dissolve from the previous clip
                f = blend_cut(seg_frame(si - 1, t), f, (t - (a - ov / 2)) / ov)
            f = grade(f)
            if c.get("label"):
                f = draw_label(f, c["label"], t - a, b - a)
            # the drop: big white flash out of the intro
            if t - pre < 0.2:
                f = f + (1 - f) * (1 - (t - pre) / 0.2)
            # end: fade to black by the last beat, then hold black
            if t > last_end - fade:
                f = f * max(0, (last_end - t) / fade)
        enc.stdin.write((np.clip(f, 0, 1) * 255).astype(np.uint8).tobytes())
    enc.stdin.close()
    enc.wait()
    # thumbnail: the intro at its fullest (big logo, caption, disc) just before the rush to the drop
    tt = CFG.get("thumb_t", CFG["intro"]["rush"] - 0.05)
    th = (np.clip(grade(intro.frame(tt, still=intro.card)), 0, 1) * 255).astype(np.uint8)
    Image.fromarray(th).save(p(f"out/{name}_thumb.png"))
    print("wrote", p(f"out/{name}_thumb.png"))

    # ---------------- audio: music window + ducked voice line
    m = CFG["music"]
    m_start = m["drop"] - pre
    v = CFG.get("voice")
    out = p(f"out/{name}.mp4")
    inputs = ["-i", vtmp, "-ss", str(m_start), "-t", str(total), "-i", p(m["file"])]
    mvol = m.get("gain", 1.0)
    if v:
        vdur = v["end"] - v["start"]
        inputs += ["-ss", str(v["start"]), "-t", str(vdur), "-i", p(v["file"])]
        duck = f"volume='if(between(t,{v['at'] - 0.1},{v['at'] + vdur}),{mvol * v.get('duck', 0.35)},{mvol})':eval=frame"
        fc = (f"[1:a]{duck},afade=t=out:st={total - afade}:d={afade}:curve=qsin[m];"
              f"[2:a]afade=t=in:d=0.04,afade=t=out:st={vdur - 0.12}:d=0.12,volume={v.get('gain', 1.4)},"
              f"adelay={int(v['at'] * 1000)}|{int(v['at'] * 1000)}[v];"
              f"[m][v]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]")
    else:
        fc = f"[1:a]volume={mvol},afade=t=out:st={total - afade}:d={afade}:curve=qsin[a]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", fc, "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out],
                   check=True)
    os.remove(vtmp)
    print("wrote", out)


if __name__ == "__main__":
    main()
