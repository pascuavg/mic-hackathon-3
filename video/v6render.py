# Renderer for the v6 cut: v5's scenes plus motion.py cards, so figures move and plots grow into place,
# and scene changes crossfade instead of dipping to black.
#   cd video; $env:VID = "v6"; uv run python tts.py; uv run python v6render.py [out.mp4] [scene names...]
import importlib
import json
import os
import subprocess
import sys
import wave

os.environ.setdefault("VID", "v6")
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw

import v5render as v5
from motion import CARD, card, crossfade, drift, place, rect_at, wipe
from v5render import (AMBER, BLUE, FPS, FR, H, HERE, INK, MUTED, RED, W, b64img, base, bars, cliff, cross, ease,
                      ghost, interp, mix, pix, smooth, tag, text)

VID = os.environ["VID"]

# Ronchigram before/after from the dry run (video/assets/fig_ronch.png): the two discs cropped off the axes.
_RF = Image.open(HERE / "assets" / "fig_ronch.png").convert("RGB")
R_START = _RF.crop((140, 103, 600, 563))
R_FLAT = _RF.crop((703, 103, 1163, 563))
# Twin-scale Ronchigrams at the demo's source sizes, for the twin scene's left card.
RONCHS = [b64img(f["ronch"]).convert("RGB").resize((420, 420), Image.BICUBIC) for f in FR]


def s_loop(im, d, t, m, dur):
    a = ease((t - m["k1"]) / 0.6)
    text(d, (120, 110), "HOW THE LOOP ALIGNS", 40, AMBER, a, "SemiBold", rise=20)
    text(d, (120, 160), "Flatten the Ronchigram's center, one image at a time", 44, INK, a, "Regular", rise=20)
    # The disc goes from scrambled to flat across k2..k4 while the camera pushes in.
    p = smooth((t - m["k2"]) / max(m["k4"] - m["k2"], 0.5))
    span = (t - m["k1"]) / max(dur - m["k1"], 1)
    img = Image.blend(drift(R_START, span, 1.0, 1.08), drift(R_FLAT, span, 1.0, 1.08), p)
    place(im, img, (120, 260, 620, 620), a)
    # flat-center radius growing with p, drawn over the disc
    r = 40 + 220 * p
    cx, cy = 430, 570
    if t > m["k2"]:
        q = ease((t - m["k2"]) / 0.5)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=mix(BLUE, q), width=5)
        text(d, (cx, cy + r + 14), "flat center", 28, BLUE, q * (1 - p * 0.6), "SemiBold", anchor="ma")
    # the three steps, each lit in turn, cycling while the loop runs
    steps = ("Read a Ronchigram", "Measure the flat center", "Nudge the corrector")
    run = t - m["k2"]
    for k, s in enumerate(steps):
        y = 330 + k * 120
        pa = ease((t - m["k1"] - 0.25 * k) / 0.5)
        on = run > 0 and int(run / 0.55) % 3 == k and t < m["k4"]
        col = AMBER if on else MUTED
        d.rounded_rectangle((860, y, 1420, y + 90), 14, outline=mix(col, pa), width=3,
                            fill=mix((40, 34, 24), pa) if on else None)
        text(d, (890, y + 45), f"{k + 1}  {s}", 40, INK if on else MUTED, pa, "SemiBold", anchor="lm")
    if run > 0:
        d.arc((1440, 330, 1640, 690), -80, 80, fill=mix(MUTED, ease(run / 0.5)), width=4)
        text(d, (1660, 510), "repeat", 34, MUTED, ease(run / 0.5), "SemiBold", anchor="lm")
    e = t - m["k4"]
    if e > 0:
        q = ease(e / 0.5)
        d.rounded_rectangle((860, 760, 1640, 850), 12, fill=mix((40, 20, 30), q), outline=mix(RED, q), width=3)
        text(d, (1250, 805), "needs visible Thon rings", 40, INK, q, "SemiBold", anchor="mm")
    tag(d, "Illustration: one dry-run alignment in the TEM-view twin, start and after the search", a)


def twin_plot(img, d, c_ghost, c_bars, scan_at):
    """The head-to-head bars on a 1680x620 card: empty slots first, then each arm's bars."""
    ghost(d, c_ghost, 80, 110, 1520, 420)
    bars(d, c_bars, 80, 110, 1520, 420, {"ring": AMBER, "scan": BLUE}, {"ring": 0.0, "scan": scan_at})
    text(d, (80, 30), "Ronchigram entry (28 images)", 36, AMBER, ease(c_ghost / 0.5), "SemiBold")
    text(d, (700, 30), "4D scan tuner, 60 s, ~40x the dose", 36, BLUE, ease(c_ghost / 0.5), "SemiBold")


SMALL, BIG = (1080, 300, 760, 280), (120, 250, 1680, 620)


def s_twin(im, d, t, m, dur):
    a = ease((t - m["t1"]) / 0.6)
    text(d, (120, 110), "THE ORGANIZERS' OWN TWIN", 40, AMBER, a, "SemiBold", rise=20)
    text(d, (120, 160), "Its own STEM source size applied to the Ronchigram, plus a 4D scan mode", 44, INK, a,
         "Regular", rise=20)
    # Phase A (t1..t3): what was changed, shown as figures; the plot waits small at the right.
    grow = (t - m["t3"]) / 0.9
    out = smooth(grow)
    s = 3.0 * smooth((t - m["t1"]) / max(m["t3"] - m["t1"], 0.5))
    if out < 1:
        fa = a * (1 - out)
        dx = -200 * out
        place(im, interp(RONCHS, s), (120 + dx, 300, 420, 420), fa)
        text(d, (120 + dx, 740), f"twin Ronchigram, source {s:.1f} Å", 30, MUTED, fa, "SemiBold")
        b = ease((t - m["t2"]) / 0.6) * (1 - out)
        place(im, pix(s).convert("RGB"), (590 + dx, 300, 420, 420), b)
        for cx, cy in ((590 + dx + 140, 450), (590 + dx + 300, 600)):
            cross(d, cx, cy, b)
        text(d, (590 + dx, 740), "added: 4D scan, one pixel's image", 30, BLUE, b, "SemiBold")
    # The plot card: small and empty while the figures are introduced, then grown to full width and filled.
    pc = ease((t - m["t1"] - 0.8) / 0.6)
    plot = card(twin_plot, (1680, 620), t - m["t1"] - 0.8, t - m["t4"], m["t5"] - m["t4"])
    place(im, plot, rect_at(SMALL, BIG, grow), pc)
    if out < 1:
        text(d, (SMALL[0], SMALL[1] + SMALL[3] + 14), "next: score per source size, 10 seeds each", 28, MUTED,
             pc * max(1 - 4 * out, 0), "SemiBold")
    text(d, (120, 900), "So which method should run?", 44, INK, ease((t - m["t7"]) / 0.5), "SemiBold")
    tag(d, "TEM-view corrector-ronch seeds 1-10, twin's own score, 5 counts/px; fork matches our sim to r = 1.00000; "
           "seeds aligned shown", a)


def s_fix(im, d, t, m, dur):
    v5.s_fix(im, d, t, m, dur)
    text(d, (1150, 900), "Next: the organizers' twin", 36, MUTED, ease((t - m["f5"]) / 0.5), "SemiBold")


def s_real(im, d, t, m, dur):
    v5.s_real(im, d, t, m, dur)
    text(d, (900, 900), "Real scans drift, though", 36, AMBER, ease((t - m["r4"]) / 0.5), "SemiBold")


def s_agent(im, d, t, m, dur):
    v5.s_agent(im, d, t, m, dur)
    text(d, (1560, 680), "Next: real data", 36, BLUE, ease((t - m["g5"]) / 0.5), "SemiBold")


DRAW = dict(v5.DRAW, loop=s_loop, twin=s_twin, fix=s_fix, real=s_real, agent=s_agent)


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
    T, prev = 0.0, None
    for i in idx:
        sc, tm = mod.SCENES[i], tim[i]
        last = None
        for f in range(tm["frames"]):
            t = f / FPS
            im = base(T + t)
            DRAW[sc["name"]](im, ImageDraw.Draw(im), t, tm["markers"], tm["dur"])
            last = im
            im = crossfade(prev, im, t)
            if i == idx[-1] and tm["dur"] - t < 0.6:
                im = Image.blend(Image.new("RGB", (W, H), v5.BG), im, max((tm["dur"] - t) / 0.6, 0))
            p.stdin.write(im.tobytes())
        prev = last
        T += tm["dur"]
    p.stdin.close(); p.wait()
    print(f"wrote {out}: {T:.1f} s")


if __name__ == "__main__":
    main()
