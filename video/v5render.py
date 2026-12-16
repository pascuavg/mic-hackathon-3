# Motion renderer for the v5 cut: full-bleed dark frames drawn with Pillow, animation keyed to the narration
# markers in work/<VID>/tts/timings.json, streamed to ffmpeg with the concatenated narration.
#   cd video; $env:VID = "v5"; uv run python tts.py; uv run python v5render.py [out.mp4] [scene names...]
import base64
import importlib
import io
import json
import math
import os
import subprocess
import sys
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).parent
ROOT = HERE.parent
VID = os.environ.get("VID", "v5")
W, H, FPS = 1920, 1080, 24
BG = (9, 13, 28)
INK = (236, 239, 246)
MUTED = (132, 141, 166)
AMBER = (247, 168, 51)
BLUE = (64, 150, 255)
RED = (235, 87, 87)
FONT = "C:/Windows/Fonts/bahnschrift.ttf"
_fonts = {}


def F(size, weight="Bold"):
    k = (size, weight)
    if k not in _fonts:
        f = ImageFont.truetype(FONT, size)
        f.set_variation_by_name(weight)
        _fonts[k] = f
    return _fonts[k]


def ease(p):
    p = min(max(p, 0.0), 1.0)
    return 1 - (1 - p) ** 3


def smooth(p):
    p = min(max(p, 0.0), 1.0)
    return p * p * (3 - 2 * p)


def mix(c, a, bg=BG):
    return tuple(int(bg[i] + (c[i] - bg[i]) * a) for i in range(3))


def text(d, xy, s, size, color=INK, a=1.0, weight="Bold", anchor="la", rise=0):
    """Text that slides up by `rise` px while fading in with a (0..1)."""
    if a <= 0:
        return
    x, y = xy
    d.text((x, y + rise * (1 - a)), s, font=F(size, weight), fill=mix(color, a), anchor=anchor)


# ---- assets ---------------------------------------------------------------------------------------------------
FR = json.load(open(ROOT / "demo" / "frames.json"))


def b64img(s):
    return Image.open(io.BytesIO(base64.b64decode(s.split(",", 1)[1])))


SRC = [f["src"] for f in FR]
SPEC = [np.asarray(b64img(f["spec"]).convert("L").resize((560, 560), Image.BICUBIC), float) for f in FR]
PAIR = [b64img(f["pair"]).convert("RGB").resize((560, 560), Image.BICUBIC) for f in FR]
RONCH = b64img(FR[0]["ronch"]).convert("L").crop((70, 70, 186, 186))  # inside the disc edge
EP = json.load(open(ROOT / "align" / "results" / "eval06.json"))["episodes"]
COR = [e["score"] for e in sorted(EP, key=lambda e: e["seed"]) if e["task"] == "corrector-ronch"]


def backdrop():
    """Full-bleed Ronchigram texture, dark, for slow drift behind every scene."""
    r = np.asarray(RONCH.resize((1400, 1400), Image.BICUBIC), float) / 255
    out = np.zeros((1400, 1400, 3))
    for i in range(3):
        out[..., i] = BG[i] + r * (BLUE[i] - BG[i]) * 0.10
    return Image.fromarray(out.astype(np.uint8))


BACK = backdrop()


def base(t):
    z = 1.0 + 0.04 * t / 20
    w, h = int(1400 / z), int(1400 / z * H / W)
    x0, y0 = (1400 - w) // 2 + int(20 * math.sin(t / 7)), (1400 - h) // 2
    return BACK.crop((x0, y0, x0 + w, y0 + h)).resize((W, H), Image.BILINEAR)


def interp(arrs, s):
    """Image at source size s, blended between the demo's precomputed sizes."""
    i = int(np.clip(np.searchsorted(SRC, s) - 1, 0, len(SRC) - 2))
    f = np.clip((s - SRC[i]) / (SRC[i + 1] - SRC[i]), 0, 1)
    if isinstance(arrs[0], Image.Image):
        return Image.blend(arrs[i], arrs[i + 1], float(f))
    return arrs[i] * (1 - f) + arrs[i + 1] * f


def tag(d, s, a):
    """Source line, bottom left: where the number comes from."""
    text(d, (80, H - 70), s, 26, MUTED, a, "Regular")


# ---- scenes: fn(img, d, t, m, dur), m = marker times ----------------------------------------------------------
def s_open(im, d, t, m, dur):
    a = ease((t - m["o1"]) / 0.5)
    v = 96.7 * ease((t - m["o1"]) / 1.6)
    text(d, (120, 150), "LEADERBOARD", 40, AMBER, a, "SemiBold", rise=20)
    text(d, (110, 190), f"{v:.1f}", 300, INK, a, rise=40)
    # ours vs baseline bars
    b = (t - m["o2"])
    for k, (lab, val, col) in enumerate((("Ours", 96.7, AMBER), ("Baseline", 46.8, MUTED))):
        y = 600 + k * 90
        p = ease((b - 0.25 * k) / 0.9)
        if p <= 0:
            continue
        d.rectangle((120, y, 120 + int(820 * val / 100 * p), y + 56), fill=mix(col, p))
        text(d, (120 + int(820 * val / 100 * p) + 20, y + 28), f"{lab}  {val * p:.1f}", 40, mix(col, 1), p,
             "SemiBold", anchor="lm")
    tag(d, "Organizers' evaluate.py, seeds 1-10 · corrector 96.3, TEM 97.0", ease(b / 0.6))
    # 150 allowed images, 28 used
    c = t - m["o3"]
    if c > 0:
        x0, y0, s, g = 1150, 260, 40, 10
        text(d, (x0, 160), "IMAGES PER ALIGNMENT", 34, MUTED, ease(c / 0.5), "SemiBold")
        used = int(28 * ease((c - 0.4) / 2.0))
        for i in range(150):
            r, q = divmod(i, 15)
            pa = ease((c - i * 0.006) / 0.4)
            col = AMBER if i < used else (44, 52, 80)
            x, y = x0 + q * (s + g), y0 + r * (s + g)
            d.rounded_rectangle((x, y, x + s, y + s), 6, fill=mix(col, pa))
        text(d, (x0, y0 + 10 * (s + g) + 30), f"{used}", 120, AMBER, ease((c - 0.4) / 0.4))
        text(d, (x0 + 170, y0 + 10 * (s + g) + 92), "of 150 allowed · 10/10 seeds aligned", 36, INK,
             ease((c - 1.2) / 0.5), "Regular")


def panel(im, img, xy, a):
    if a <= 0:
        return
    x, y = xy
    if img.mode == "L":
        img = img.convert("RGB")
    bgp = Image.new("RGB", img.size, BG)
    im.paste(Image.blend(bgp, img, a), (x, y))


def spec_img(s):
    a = interp(SPEC, s)
    a = np.clip(a / 255, 0, 1) ** 0.9
    rgb = np.stack([BG[i] / 255 + a * (AMBER[i] - BG[i]) / 255 for i in range(3)], -1)
    return Image.fromarray((rgb * 255).astype(np.uint8))


def gauge(d, x, y, s, a):
    text(d, (x, y), "SOURCE SIZE", 30, MUTED, a, "SemiBold")
    text(d, (x, y + 50), f"{s:.1f} Å", 90, INK, a)
    d.rectangle((x, y + 150, x + 420, y + 156), fill=mix((44, 52, 80), a))
    d.rectangle((x, y + 150, x + int(420 * s / 3), y + 156), fill=mix(AMBER, a))


def sweep(t, t0, t1):
    return 3.0 * smooth((t - t0) / max(t1 - t0, 0.1))


def s_limit(im, d, t, m, dur):
    a = ease((t - m["l1"]) / 0.6)
    s = sweep(t, m["l2"], m["l3"] - 0.3)
    text(d, (120, 110), "THON RINGS IN A RONCHIGRAM", 40, AMBER, a, "SemiBold", rise=20)
    text(d, (120, 160), "Simulators assume a point source. A real gun has a size.", 44, INK, a, "Regular", rise=20)
    panel(im, spec_img(s), (120, 300), a)
    gauge(d, 740, 320, s, a)
    # aligned of 12, per source size
    c = t - m["l3"]
    rows = ((0, 12), (0.5, 10), (1, 1), (2, 0))
    if c > 0:
        text(d, (740, 560), "FILMS ALIGNED, OF 12", 30, MUTED, ease(c / 0.4), "SemiBold")
        for k, (sz, n) in enumerate(rows):
            p = ease((c - 0.35 * k) / 0.5)
            y = 610 + k * 70
            text(d, (740, y + 18), f"{sz:g} Å", 38, INK, p, "SemiBold", anchor="lm")
            for j in range(12):
                x = 880 + j * 52
                col = AMBER if j < n else (60, 68, 98)
                if j < n:
                    d.ellipse((x, y, x + 36, y + 36), fill=mix(col, p))
                else:
                    d.ellipse((x, y, x + 36, y + 36), outline=mix(col, p), width=3)
            text(d, (880 + 12 * 52 + 20, y + 18), f"{n}", 44, AMBER if n else RED, p, anchor="lm")
    tag(d, "Our simulator, full loop, 5 counts/px, 12 random films per size (exp26)", ease(c / 0.5))
    e = t - m["l4"]
    if e > 0:
        p = ease(e / 0.5)
        d.rounded_rectangle((120, 900, 680, 970), 12, fill=mix((40, 20, 30), p), outline=mix(RED, p), width=3)
        text(d, (400, 935), "Real Themis frames: no rings", 40, INK, p, "SemiBold", anchor="mm")


def s_fix(im, d, t, m, dur):
    a = ease((t - m["f1"]) / 0.6)
    s = sweep(t, m["f2"], m["f4"] - 0.3)
    text(d, (120, 110), "READ THE WHOLE 4D SCAN", 40, BLUE, a, "SemiBold", rise=20)
    text(d, (120, 160), "Parallax: each detector pixel's image shifts with the aberration gradient", 44, INK, a, "Regular", rise=20)
    sm = spec_img(s).resize((300, 300))
    panel(im, sm, (120, 330), a)
    text(d, (120, 645), "rings", 34, AMBER, a, "SemiBold")
    panel(im, interp(PAIR, s), (470, 300), a)
    text(d, (470, 875), "two pixels' images: blurred, not moved", 34, BLUE, a, "SemiBold")
    gauge(d, 1100, 320, s, a)
    c = t - m["f4"]
    if c > 0:
        # cliff chart: Ronchigram loop vs 4D scan pipeline (exp26, exp39-40)
        x0, y0, w, h = 1150, 640, 650, 260
        xs = {0: 0, 0.5: 1, 1: 2, 2: 3, 5: 4, 10: 5}
        X = lambda v: x0 + xs[v] * w / 5
        Y = lambda n: y0 + h - n / 12 * h
        p = ease(c / 0.4)
        d.line((x0, y0 + h, x0 + w, y0 + h), fill=mix(MUTED, p), width=2)
        for v in xs:
            text(d, (X(v), y0 + h + 14), f"{v:g}", 28, MUTED, p, "Regular", anchor="ma")
        text(d, (x0 + w / 2, y0 + h + 52), "source size, sd (Å) · films aligned of 12", 26, MUTED, p, "Regular",
             anchor="ma")
        for pts, col, t0 in (([(0, 12), (0.5, 10), (1, 1), (2, 0), (5, 0)], AMBER, 0.2),
                             ([(1, 12), (2, 12), (5, 11), (10, 0)], BLUE, 0.9)):
            q = ease((c - t0) / 1.0) * (len(pts) - 1)
            P = [(X(v), Y(n)) for v, n in pts]
            k = int(q)
            seg = P[:k + 1] + ([tuple(np.add(P[k], (np.subtract(P[k + 1], P[k])) * (q - k)))] if k < len(P) - 1 else [])
            if len(seg) > 1:
                d.line(seg, fill=col, width=7, joint="curve")
            for pt in P[:k + 1]:
                d.ellipse((pt[0] - 9, pt[1] - 9, pt[0] + 9, pt[1] + 9), fill=col)
        text(d, (x0, y0 - 90), "limit ~1 Å  to  5-10 Å", 52, INK, ease((c - 1.6) / 0.5))
    tag(d, "Simulation from raw random draws, 5 counts/px (exp26, exp39-40); demo frames from demo/", a)


DRAW = {"open": s_open, "limit": s_limit, "fix": s_fix}


def main():
    mod = importlib.import_module(VID)
    tim = json.loads((HERE / "work" / VID / "tts" / "timings.json").read_text())
    out = sys.argv[1] if len(sys.argv) > 1 else f"{VID}.mp4"
    only = set(sys.argv[2:])
    idx = [i for i, s in enumerate(mod.SCENES) if not only or s["name"] in only]
    pcm = []
    for i in idx:
        with wave.open(tim[i]["wav"]) as w:
            pcm.append(np.frombuffer(w.readframes(w.getnframes()), np.int16))
    wav = HERE / "work" / VID / "narration.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(np.concatenate(pcm).tobytes())
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    p = subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "medium",
                          "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
                          str(HERE / out)], stdin=subprocess.PIPE)
    T = 0.0
    for i in idx:
        sc, tm = mod.SCENES[i], tim[i]
        for f in range(tm["frames"]):
            t = f / FPS
            im = base(T + t)
            d = ImageDraw.Draw(im)
            DRAW[sc["name"]](im, d, t, tm["markers"], tm["dur"])
            fade = min(1, t / 0.25, (tm["dur"] - t) / 0.25)
            if fade < 1:
                im = Image.blend(Image.new("RGB", (W, H), BG), im, max(fade, 0))
            p.stdin.write(im.tobytes())
        T += tm["dur"]
    p.stdin.close(); p.wait()
    print(f"wrote {out}: {T:.1f} s")


if __name__ == "__main__":
    main()
