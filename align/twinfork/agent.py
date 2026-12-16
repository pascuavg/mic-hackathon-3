# Claude runs the whole corrector alignment on our TEM-view fork, choosing its measurement as well as its
# steps. It is not told the source size. It has a ring check (one Lupini pair at +-300 nm, ring match q and
# proposed size), a probe-shift coarse round, a 4D-scan parallax round, apply / discard / undo, and stop.
# The point is the switch: with a real gun the rings are gone, and the agent has to notice that from q and
# take the scan instead. Episode code reads knobs and acquisitions only; score() runs after the agent stops.
# usage: python align/twinfork/agent.py SEEDS SRC [effort] [cap $]     (paid: Claude API)
#        python align/twinfork/agent.py SEEDS SRC plain                (scripted policy, no API, checks the tools)
import sys, json, time, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
os.chdir(ROOT)  # run.py, mickit and the result paths all assume the repo root
sys.path[:0] = [str(ROOT / "align" / "twinfork"), str(ROOT / "align"), str(ROOT)]
import numpy as np, twinfork as F, measure as M, submission as SUB, lupini as L
import exp27_guard as G
import exp38_parallax_sim as P
from exp33_probe_shift import fit_shift
import run as RUN

RUN.NS, RUN.ST, P.RAD = 24, 5, 10  # the fast fine stage (twinfork_fast.txt: 3/3 at 2 A, 60 s per episode)

# v1 (Dec 16, $2.96 incl. pilot): 28 of 30 aligned (10, 10, 8 at ~0, 1, 2 A). Two faults, both the prompt's:
# it ran ring_check first, from far out, where q is low on any gun, so it blamed coherence even at 0.05 A; and
# "stop when a scan proposes < 1.5" left that last correction unapplied, which at 2 A (where the scan reads
# low) lost seeds 4 and 10 (38, 71). v2 makes q meaningful only after coarse rounds and applies before stopping.
VERSION = "v2"
SYSTEM = """You align the probe corrector of a STEM, starting from an unknown misalignment, and you choose how
to measure it. Units: a correction's size is its largest coefficient in units of pi/4 phase at 30 mrad.
Aligned means a residual of about 2.6 or less. Tools, with what each costs on this instrument:
- coarse_round: probe-shift fit of the shadow between Ronchigrams 1.5 A apart (seconds). Good from far out,
  stalls near a residual of about 5-20. Works on any gun.
- ring_check: one Ronchigram pair at +-300 nm, Thon rings fitted in local segments (seconds). Returns q, the mean
  ring match, and the proposed correction. Thon rings only appear once the column is roughly aligned, so q means
  nothing before coarse rounds have brought sizes below about 20. After that: q of 0.06 or more is a real
  measurement and repeated ring rounds converge (the classic method, fast and cheap); q below about 0.05 then
  means the gun is too incoherent for rings, and ring tuning cannot work.
- scan_round: a 4D scan (24x24 probe positions, about 30 s); every detector pixel's bright-field image shifts by
  the aberration gradient. Immune to source size, slower. Needs sizes below about 30 first. On an incoherent gun
  it tends to read the residual low, so always apply its correction.
Every round holds its correction until you apply_correction or discard_correction. A real correction shrinks the
next round's size; if the next size grows by more than 2x, undo_last. Pick the method the evidence supports and
say which and why. Converged means a round proposes a size below about 1.5: apply that last correction, then stop.
You have at most 14 rounds. One sentence of reasoning per step."""


def episode(m, sc, sf, policy, effort, name):
    st = dict(knob=np.zeros(10), pending=None, last=None, n=0, log=[], done=None)
    noisy = RUN.Noisy(m)

    def held(kind, c, **extra):
        st["n"] += 1; st["pending"] = c
        size = float(np.max(np.abs(c / L.TU)))
        e = dict(round=st["n"], kind=kind, size=round(size, 2), **extra)
        st["log"].append(e)
        return json.dumps(dict(e, history=st["log"][:-1])), []

    def ring_check():
        ims = {}
        for d in (300, -300):
            SUB.set_knob(m, st["knob"], d); ims[d * 10] = noisy.acquire().image
        c, q = G.fit_q(ims, half=48, step=16)
        return held("ring", c, q=round(q, 3))

    def coarse_round():
        SUB.set_knob(m, st["knob"], 60)
        d4, stepA = RUN.scan(m, 2, 8, 1)
        f = [RUN.rng.poisson(5 * np.clip(d4[i, j], 0, None)) / 5 for i, j in ((0, 0), (0, 1), (1, 0))]
        pairs = [M.match(f[0], b, half=24, up=50) + (s,) for b, s in
                 ((f[1], (sc * stepA, 0.0)), (f[2], (0.0, sc * stepA)))]
        c = fit_shift(pairs); c[0] -= 600
        return held("coarse", c)

    def scan_round():
        SUB.set_knob(m, st["knob"], 10)
        d4, P.STEP = RUN.scan(m, RUN.NS, RUN.ST, 8, dose=320)
        s, th, q = P.raw(d4, sf)
        c = P.fit_c(s, th, q); c[0] -= 100
        return held("scan", c, match=round(float(np.median(q)), 3))

    def decide(action):
        if st["pending"] is None:
            return "No pending correction.", []
        if action == "apply":
            st["knob"] = st["knob"] - st["pending"]; st["last"] = st["pending"]
        st["log"][-1]["action"] = action; st["pending"] = None
        return f"{action}ed.", []

    def undo_last():
        if st["last"] is None:
            return "Nothing to undo.", []
        st["knob"] = st["knob"] + st["last"]; st["last"] = None
        st["log"].append(dict(action="undo_last"))
        return "Reverted.", []

    def stop(reason):
        st["done"] = reason
        return "Stopped.", []

    def capped(fn):
        return lambda: ("Round limit reached. Call stop.", []) if st["n"] >= 14 else fn()

    if policy == "plain":
        # the decision the agent should reach: check rings once, then coarse x4 and scan x2 regardless
        print(ring_check()[0][:120]); decide("discard")
        for _ in range(4): coarse_round(); decide("apply")
        for _ in range(2): scan_round(); decide("apply")
        st["done"] = "scripted"
    else:
        from mickit.agent import run_agent
        empty = {"type": "object", "properties": {}, "additionalProperties": False}
        tools = [
            dict(name="ring_check", description="Thon-ring measurement from a +-300 nm Ronchigram pair.", input_schema=empty, fn=capped(ring_check)),
            dict(name="coarse_round", description="Probe-shift shadow fit, good from far out.", input_schema=empty, fn=capped(coarse_round)),
            dict(name="scan_round", description="4D-scan parallax fit, immune to source size, about 30 s.", input_schema=empty, fn=capped(scan_round)),
            dict(name="apply_correction", description="Apply the pending correction.", input_schema=empty, fn=lambda: decide("apply")),
            dict(name="discard_correction", description="Drop the pending correction.", input_schema=empty, fn=lambda: decide("discard")),
            dict(name="undo_last", description="Revert the last applied correction.", input_schema=empty, fn=undo_last),
            dict(name="stop", description="End the alignment.", fn=stop,
                 input_schema={"type": "object", "properties": {"reason": {"type": "string"}}, "required": ["reason"], "additionalProperties": False}),
        ]
        run_agent("Align the corrector.", tools, system=SYSTEM, max_steps=40, effort=effort, name=name)
    SUB.set_knob(m, st["knob"])
    return st


if __name__ == "__main__":
    a, b = map(int, sys.argv[1].split("-")); src = float(sys.argv[2])
    policy = sys.argv[3] if len(sys.argv) > 3 else "medium"
    cap = float(sys.argv[4]) if len(sys.argv) > 4 else 3.0
    m = F.connect(); prof = m.profile()
    sc, sf = RUN.calibrate(m)
    out = []
    for s in range(a, b + 1):
        if policy != "plain":
            import mickit.agent as A
            if A.dollars() > cap:
                print(f"budget ${cap} reached before seed {s}"); break
        m.set(kV=200); m.challenge("corrector-ronch", seed=s)
        m.set_profile(dict(prof, sourceSize=src)); m.aberrations(Cs_um=0)
        t0 = time.time()
        st = episode(m, sc, sf, policy, policy if policy != "plain" else None, f"twinagent-src{src}-s{s}")
        r = m.score(); m.end_challenge()
        kinds = "".join(e.get("kind", "u")[0] + ("+" if e.get("action") == "apply" else "") for e in st["log"])
        extra = f"  spent ${A.dollars():.2f}" if policy != "plain" else ""
        print(f"src {src} seed {s}: score {r['score']:3d} success {r['success']}  {time.time() - t0:.0f} s  rounds {kinds}  stop: {st['done']}{extra}", flush=True)
        out.append(dict(seed=s, score=r["score"], success=r["success"], log=st["log"], why=st["done"]))
    json.dump(out, open(f"align/results/twinagent_{VERSION}_src{src}_{policy}_{a}-{b}.json", "w"), indent=1)
