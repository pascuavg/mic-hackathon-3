# the corrector alignment, written against the instrument layer (scope.py) so it runs unchanged on the sim
# and on hardware. coarse stage: two-image shadow-shift fit at 60 nm, step 5 nm (Akima & Yoshida). fine stage:
# per-segment Lupini ring fits at 300/350/400 nm. guarded=False is the exp26 loop, for the A/B.
#
# guards, both "a correction must shrink round to round":
#   coarse: a round whose measured correction is bigger than the last one means the previous step went the
#     wrong way (exp26/27: with a 1-5 A source the coarse fit diverges to E 127-546). undo it and leave.
#   fine: same test, plus a ring floor. exp27's floor of 0.08 stopped runs that would have recovered (25 A
#     energy spread, draw 2 stopped at E 31.7 with q 0.069), so the floor is set at the no-ring level, 0.05.
import numpy as np
import measure as M, lupini as L
from exp27_guard import fit_q

D, DNM, QMIN = 60, 5, 0.05


def size(c):
    return float(np.max(np.abs(c / L.TU)))


def align(scope, guarded=True):
    # exp29 v1 undid on any growth: on good runs the fine-stage sizes jitter near convergence (0 A: 12 of 12
    # aligned unguarded, 9 with the guard), and at 5 A the coarse fit often drifts the wrong way with shrinking
    # steps (7 of 12 ended worse than the start). v2: fine undo only when a correction more than doubles and
    # exceeds 1 unit; coarse undo of every step when its last correction isn't below half its first
    out = dict(coarse=[], fine=[], stop="done")
    prev = first = None
    for r in range(4):
        t1, t2, w = M.match(scope.ronchigram(D), scope.ronchigram(D + DNM), half=24, up=50)
        c, u = M.fit_robust(t1, t2, DNM * 10, w); c[0] -= D * 10
        out["coarse"].append(size(c))
        if guarded and prev is not None and size(c) > prev:
            scope.undo(len(scope.steps)); out["stop"] = f"coarse reverted at round {r + 1}"
            break
        first = size(c) if first is None else first
        scope.apply(-c, f"coarse {r + 1}"); prev = size(c)
    if guarded and out["stop"] == "done":
        # one extra pair: did the coarse stage actually converge?
        t1, t2, w = M.match(scope.ronchigram(D), scope.ronchigram(D + DNM), half=24, up=50)
        c, u = M.fit_robust(t1, t2, DNM * 10, w); c[0] -= D * 10
        out["coarse"].append(size(c))
        if size(c) > first / 2:
            scope.undo(len(scope.steps)); out["stop"] = "coarse reverted: no convergence"
    prev = None
    for r in range(6):
        d = (300, 350, 400)[r % 3]
        c, q = fit_q({d * 10: scope.ronchigram(d), -d * 10: scope.ronchigram(-d)}, half=48, step=16)
        out["fine"].append((d, round(q, 3), size(c)))
        if guarded and q < QMIN:
            out["stop"] += f"; ring floor at fine {r + 1}"; break
        if guarded and prev is not None and size(c) > max(2 * prev, 1):
            scope.undo(); out["stop"] += f"; fine undo at round {r + 1}"; break
        scope.apply(-c, f"fine {r + 1}"); prev = size(c)
    return out
