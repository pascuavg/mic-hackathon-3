# Fifth cut: c4's content on a new motion renderer (v5render.py). Narration only here; each scene's look is a
# draw function in v5render.py keyed to these markers. Numbers as in c4.py and summary.md.
#   cd video; $env:VID = "v5"; uv run python tts.py; uv run python v5render.py
VOICE = "en-US-AndrewNeural"
RATE = "+10%"
PAD = (0.15, 0.3, 0.3)


def sc(name, say):
    return {"kind": "scene", "name": name, "say": say}


SCENES = [
    sc("open",
       "{o1}Ninety-six point seven on the official leaderboard. {o2}The baseline: forty-seven. "
       "{o3}The corrector aligned every seed with twenty-eight of the hundred and fifty images allowed."),
    sc("limit",
       "{l1}But Ronchigram simulators, the twin included, assume a point source. "
       "{l2}Give the gun a real size and the Thon rings fade. "
       "{l3}In our simulator one film in twelve aligns at one angstrom, none at two. "
       "{l4}Real Themis frames show no rings at all."),
    sc("fix",
       "{f1}So read the whole 4D scan. {f2}Each detector pixel's image shifts by the aberration gradient, "
       "{f3}and a blurred source cannot move it. {f4}The limit moves from one angstrom to five."),
]
