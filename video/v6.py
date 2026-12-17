# Sixth cut: v5 plus a scene on how the loop works, a twin scene that introduces its plot beside the figures
# before enlarging it, and narration that names the next scene before each cut. Draw functions in v6render.py.
#   cd video; $env:VID = "v6"; uv run python tts.py; uv run python v6render.py
VOICE = "en-US-AndrewNeural"
RATE = "+10%"
PAD = (0.15, 0.35, 0.35)


def sc(name, say):
    return {"kind": "scene", "name": name, "say": say}


SCENES = [
    sc("open",
       "{o1}Ninety-six point seven on the official leaderboard. {o2}The baseline: forty-seven. "
       "{o3}The corrector aligned every seed with twenty-eight of the hundred and fifty images allowed. "
       "{o4}Here is how it gets there."),
    sc("loop",
       "{k1}It reads one Ronchigram, {k2}measures how far the flat center reaches, nudges the corrector, "
       "and reads again, {k3}until the center is flat. "
       "{k4}That works, as long as the rings survive."),
    sc("limit",
       "{l1}And on a real gun they don't. Ronchigram simulators, the twin included, assume a point source. "
       "{l2}Give the gun a real size and the Thon rings fade. "
       "{l3}In our simulator one film in twelve aligns at one angstrom, none at two. "
       "{l4}Real Themis frames show no rings at all."),
    sc("fix",
       "{f1}So we stopped relying on rings, and read the whole 4D scan. "
       "{f2}Each detector pixel's image shifts by the aberration gradient, "
       "{f3}and a blurred source cannot move it. {f4}The limit moves from one angstrom to five. "
       "{f5}Next, the organizers' own twin."),
    sc("twin",
       "{t1}We gave it the source size its STEM images already use, {t2}and added a 4D scanning mode. "
       "{t3}Ten official seeds. "
       "{t4}Our Ronchigram entry: all ten near zero, six at one angstrom, none at two. "
       "{t5}The scanning tuner: all ten from zero to two, a minute each. {t6}At equal dose: ten at one, "
       "seven at two. {t7}So which method should run? We let an agent decide."),
    sc("agent",
       "{g1}Claude runs the alignment and is not told the source size. {g2}Where the rings hold, it tunes on them; "
       "where they don't, it scans. {g3}Twenty-nine of thirty aligned, then thirty of thirty on unseen seeds, "
       "{g4}and on the one it missed, it stopped and said so. {g5}All of that is simulation. Now, a real microscope."),
    sc("real",
       "{r1}On a real Themis scan with no Thon rings, {r2}parallax gives defocus sixty-six nanometers, and astigmatism, "
       "coma and three-fold all under one; {r3}the energy-filtered recording agrees to about one percent. "
       "{r4}Real scans also drift though."),
    sc("honest",
       "{h1}Drift breaks a scan. One extra scan at a known defocus step calibrates it: {h3}three of ten becomes nine or ten. "
       "{h2}The twin's one fixed film leaves the same small error on every seed. Learning it would add seven points "
       "and transfer to no microscope, so we didn't."),
    sc("end",
       "{e1}Ninety-six point seven on the leaderboard, and a scan tuner that keeps aligning where the rings are gone. {hold:2.5}"),
]
