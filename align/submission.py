# built by align/build_submission.py
from scipy.linalg import sqrtm
from scipy.optimize import minimize
from skimage.registration import phase_cross_correlation
import math
import numpy as np

# aberrations from two Ronchigrams that differ by a known defocus step.
# geometric optics: detector angle th sees specimen point x = grad W(th). after the defocus step
# (W -> W + d*t2/2) the same specimen point shows up at th2:  grad W(th) = grad W(th2) + d*th2.
# W is linear in the coefficients, so the matched points give a linear least-squares problem.

NAMES = ["C1", "A1x", "A1y", "B2x", "B2y", "A2x", "A2y", "C3", "A3x", "A3y"]
W = 256


def grad(tx, ty):
    # d/dthx and d/dthy of each basis function, shape (2, n, 10). coefficients in Angstrom
    t2 = tx**2 + ty**2
    gx = [tx, tx, ty, 3 * tx**2 + ty**2, 2 * tx * ty, tx**2 - ty**2, 2 * tx * ty, t2 * tx,
          tx**3 - 3 * tx * ty**2, 3 * tx**2 * ty - ty**3]
    gy = [ty, -ty, tx, 2 * tx * ty, tx**2 + 3 * ty**2, -2 * tx * ty, tx**2 - ty**2, t2 * ty,
          ty**3 - 3 * tx**2 * ty, tx**3 - 3 * tx * ty**2]
    return np.stack([np.stack(gx, -1), np.stack(gy, -1)])


def to_vec(ab):
    # knob-unit dict (magnitude, angle) -> cartesian coefficients in Angstrom
    d = np.pi / 180
    return np.array([ab["C1"] * 10,
                     ab["A1"] * 10 * np.cos(2 * ab["A1a"] * d), ab["A1"] * 10 * np.sin(2 * ab["A1a"] * d),
                     ab["B2"] * 10 * np.cos(ab["B2a"] * d), ab["B2"] * 10 * np.sin(ab["B2a"] * d),
                     ab["A2"] * 10 * np.cos(3 * ab["A2a"] * d), ab["A2"] * 10 * np.sin(3 * ab["A2a"] * d),
                     ab["C3"] * 1e4,
                     ab["A3"] * 1e4 * np.cos(4 * ab["A3a"] * d), ab["A3"] * 1e4 * np.sin(4 * ab["A3a"] * d)])


def to_ab(c):
    p = lambda x, y, n: (float(np.hypot(x, y)), float(np.degrees(np.arctan2(y, x)) / n % (360 / n)))
    A1, A1a = p(c[1], c[2], 2)
    B2, B2a = p(c[3], c[4], 1)
    A2, A2a = p(c[5], c[6], 3)
    A3, A3a = p(c[8], c[9], 4)
    return {"C1": c[0] / 10, "A1": A1 / 10, "A1a": A1a, "B2": B2 / 10, "B2a": B2a, "A2": A2 / 10, "A2a": A2a,
            "C3": c[7] / 1e4, "A3": A3 / 1e4, "A3a": A3a}


def pix2th(i, ap_mrad=45):
    return ((i + 0.5) / W * 2 - 1) * ap_mrad * 1.08e-3


def match(im1, im2, ap_mrad=45, step=12, half=16, rmax=0.85, up=10):
    # local shifts on a grid. returns th1 (n,2) and th2 (n,2) in rad, plus a quality weight
    px = 2 * ap_mrad * 1.08e-3 / W
    out = []
    for j in range(half, W - half, step):
        for i in range(half, W - half, step):
            tx, ty = pix2th(i, ap_mrad), pix2th(j, ap_mrad)
            if np.hypot(tx, ty) > rmax * ap_mrad * 1e-3:
                continue
            a = im1[j - half:j + half, i - half:i + half]
            b = im2[j - half:j + half, i - half:i + half]
            if a.std() < 1e-6 or b.std() < 1e-6:
                continue
            sh, err, _ = phase_cross_correlation(a, b, upsample_factor=up, normalization=None)
            # sh is how far to move b to line it up with a: the feature at (i,j) in im1 sits at (i,j)-sh in im2
            out.append((tx, ty, tx - sh[1] * px, ty - sh[0] * px, 1 - err))
    o = np.array(out)
    return o[:, :2], o[:, 2:4], o[:, 4]


def fit(th1, th2, d, w=None, sign=1):
    # (grad W(th1) - grad W(th2)) c = d * th2, both components stacked. d in Angstrom
    G = grad(th1[:, 0], th1[:, 1]) - grad(th2[:, 0], th2[:, 1])
    A = np.concatenate([G[0], G[1]])
    b = sign * d * np.concatenate([th2[:, 0], th2[:, 1]])
    if w is not None:
        ww = np.concatenate([w, w])
        A, b = A * ww[:, None], b * ww
    c, *_ = np.linalg.lstsq(A, b, rcond=None)
    return c


def fit_robust(th1, th2, d, w=None, k=2.0, iters=8):
    # same least squares, reweighted (Huber) so badly matched patches stop pulling the fit
    G = grad(th1[:, 0], th1[:, 1]) - grad(th2[:, 0], th2[:, 1])
    A = np.concatenate([G[0], G[1]])
    b = d * np.concatenate([th2[:, 0], th2[:, 1]])
    n = len(th1)
    w0 = np.ones(n) if w is None else np.clip(w, 0, None)
    u = np.ones(n)
    for _ in range(iters):
        ww = np.sqrt(np.concatenate([w0 * u, w0 * u]))
        c, *_ = np.linalg.lstsq(A * ww[:, None], b * ww, rcond=None)
        r = A @ c - b
        rp = np.hypot(r[:n], r[n:])
        s = 1.4826 * np.median(rp) + 1e-12
        u = np.minimum(1, k * s / (rp + 1e-12))
    return c, u


# final polish: Powell on C1, A1 (x, y) and C3 against the flatness of the Ronchigram center.
# metric from the dry run: mean squared gradient inside a disc over the squared mean intensity

W = 256
TOL = np.array([7.0, 7.0, 7.0, 15000.0])   # Angstrom: one pi/4 at 30 mrad for C1, A1, C3
IDX = [0, 1, 2, 7]                         # C1, A1x, A1y, C3 in the coefficient vector


def metric(im, r_mrad=30, ap_mrad=45):
    t = ((np.arange(W) + 0.5) / W * 2 - 1) * ap_mrad * 1.08
    tx, ty = np.meshgrid(t, t)
    m = np.hypot(tx, ty) < r_mrad
    gy, gx = np.gradient(im.astype(float))
    return float((gx[m]**2 + gy[m]**2).mean() / im[m].mean()**2)


def polish(image_at, knob, budget, r_mrad=30):
    # image_at(knob) -> Ronchigram at those knob coefficients (Angstrom vector). each call costs one image
    n = [0]
    def f(u):
        if n[0] >= budget:
            return 1e9
        n[0] += 1
        k = knob.copy()
        k[IDX] += u * TOL
        return metric(image_at(k), r_mrad)
    res = minimize(f, np.zeros(4), method="Powell", options={"maxfev": budget, "xtol": 0.05, "ftol": 1e-4})
    k = knob.copy()
    k[IDX] += res.x * TOL
    return k, n[0]


def staged(image_at, knob, budget, stages=((15, [0, 1, 2], 0.4), (30, [0, 7], 0.3), (30, [0, 1, 2, 7], 0.3))):
    # (disc radius in mrad, which coefficients, share of the budget). low orders first on a small disc
    tol = dict(zip(IDX, TOL))
    used = 0
    for r, idx, share in stages:
        b = min(int(budget * share), budget - used)
        if b <= 0:
            break
        sc = np.array([tol[i] for i in idx])
        n = [0]
        def f(u):
            if n[0] >= b:
                return 1e9
            n[0] += 1
            k = knob.copy()
            k[idx] += u * sc
            return metric(image_at(k), r)
        res = minimize(f, np.zeros(len(idx)), method="Powell", options={"maxfev": b, "xtol": 0.05, "ftol": 1e-4})
        # keep the best point seen; Powell's x is the best it accepted
        knob = knob.copy()
        knob[idx] += res.x * sc
        used += n[0]
    return knob, used


# fine stage after Sawada et al. 2008: local magnification from the autocorrelation of Ronchigram segments.
# geometric optics: detector angle th sees specimen point x = grad W(th), so near th the shadow image is the
# specimen stretched by the Hessian H(th) of W. for a specimen with isotropic correlation length s the
# segment autocorrelation peak is exp(-r^T H H r / 2s^2). fit Q = H H / s^2 per segment, take the square root,
# and H/s is linear in the coefficients. the unknown s cancels with two images at known defoci +D and -D.

PX = 2 * 45 * 1.08e-3 / W   # rad per detector pixel


def hess(tx, ty):
    # second derivatives of each basis function (same order as measure.NAMES): (3, n, 10) for xx, xy, yy
    hxx = [1 + 0 * tx, 1 + 0 * tx, 0 * tx, 6 * tx, 2 * ty, 2 * tx, 2 * ty, 3 * tx**2 + ty**2,
           3 * tx**2 - 3 * ty**2, 6 * tx * ty]
    hxy = [0 * tx, 0 * tx, 1 + 0 * tx, 2 * ty, 2 * tx, -2 * ty, 2 * tx, 2 * tx * ty,
           -6 * tx * ty, 3 * tx**2 - 3 * ty**2]
    hyy = [1 + 0 * tx, -1 + 0 * tx, 0 * tx, 2 * tx, 6 * ty, -2 * tx, -2 * ty, tx**2 + 3 * ty**2,
           3 * ty**2 - 3 * tx**2, -6 * tx * ty]
    return np.stack([np.stack(hxx, -1), np.stack(hxy, -1), np.stack(hyy, -1)])


def seg_Q(a, rfit=4):
    # autocorrelation of one segment, quadratic fit to log of the peak (r=0 left out, it carries the noise)
    a = a - a.mean()
    n = a.shape[0]
    win = np.outer(np.hanning(n), np.hanning(n))
    F = np.fft.fft2(a * win)
    ac = np.fft.fftshift(np.fft.ifft2(np.abs(F)**2).real)
    c = n // 2
    y, x = np.mgrid[-rfit:rfit + 1, -rfit:rfit + 1]
    m = (x**2 + y**2 <= rfit**2) & ((x != 0) | (y != 0))
    v = ac[c + y[m], c + x[m]] / ac[c, c]
    ok = v > 0.05
    if ok.sum() < 8:
        return None
    xx, yy = x[m][ok], y[m][ok]
    A = np.stack([np.ones(ok.sum()), -0.5 * xx**2, -xx * yy, -0.5 * yy**2], 1)
    p, *_ = np.linalg.lstsq(A, np.log(v[ok]), rcond=None)
    Q = np.array([[p[1], p[2]], [p[2], p[3]]])
    if np.linalg.eigvalsh(Q).min() <= 0:
        return None
    return Q


def local_H(im, half=24, step=12, rmax=0.85, ap_mrad=45):
    # H/s in rad^-1 (scaled by 1/s) at segment centers. returns th (n,2) and G (n,3) = xx, xy, yy
    th, G = [], []
    for j in range(half, W - half, step):
        for i in range(half, W - half, step):
            tx, ty = pix2th(i, ap_mrad), pix2th(j, ap_mrad)
            if np.hypot(tx, ty) > rmax * ap_mrad * 1e-3:
                continue
            Q = seg_Q(im[j - half:j + half, i - half:i + half].astype(float))
            if Q is None:
                continue
            h = sqrtm(Q).real / PX
            th.append((tx, ty))
            G.append((h[0, 0], h[0, 1], h[1, 1]))
    return np.array(th), np.array(G)


def fit_pair(imp, imm, D, terms=None, half=24, step=12):
    # imp at C1 + D, imm at C1 - D (D in Angstrom). returns the coefficient vector (Angstrom) of what's left
    # with D taken out, and the per-segment residuals. at -D the Hessian is negative definite: flip the sign.
    terms = list(range(10)) if terms is None else terms
    t1, G1 = local_H(imp, half, step)
    t2, G2 = local_H(imm, half, step)
    G2 = -G2
    H1 = hess(t1[:, 0], t1[:, 1])[:, :, terms]
    H2 = hess(t2[:, 0], t2[:, 1])[:, :, terms]
    # unknowns: b = c/s for the terms, and u = 1/s. model G = H b + u D on the diagonal
    def rows(H, G, sgn):
        n = len(G)
        A = np.concatenate([H[0], H[1], H[2]])
        dcol = np.concatenate([np.ones(n), np.zeros(n), np.ones(n)]) * sgn * D
        return np.concatenate([A, dcol[:, None]], 1), np.concatenate([G[:, 0], G[:, 1], G[:, 2]])
    A1, b1 = rows(H1, G1, 1)
    A2, b2 = rows(H2, G2, -1)
    A = np.concatenate([A1, A2])
    b = np.concatenate([b1, b2])
    # Huber reweighting like measure.fit_robust
    u = np.ones(len(b))
    for _ in range(6):
        p, *_ = np.linalg.lstsq(A * u[:, None], b * u, rcond=None)
        r = np.abs(A @ p - b)
        sc = 1.4826 * np.median(r) + 1e-12
        u = np.sqrt(np.minimum(1, 2 * sc / (r + 1e-12)))
    c = np.zeros(10)
    c[terms] = p[:-1] / p[-1]
    return c, 1 / p[-1]


"""Baseline for Challenge 2: TEM-view's public example (tools/temview-py/examples/auto_focus_stig.py) as a
submission. TEM focus and stigmation only; the corrector is left as found. Beat it."""

GOOD_FIT = 0.4


def _measure(tem):
    r = tem.analyze("fit_ctf")["result"]
    ok = r["score"] >= GOOD_FIT and abs(r["defocus_nm"]) > 25
    return r["defocus_nm"], r["astigmatism_nm"], r["astigmatism_deg"], ok


def _signed(tem, step=20):
    df1, a, ang, ok = _measure(tem)
    knob = tem.state()["defocus_nm"]
    tem.set(defocus_nm=knob + step)
    df2, _, _, ok2 = _measure(tem)
    tem.set(defocus_nm=knob)
    if ok2 and abs((df2 - df1) + step) < abs((df2 - df1) - step):
        df1 = -df1
    return df1, a, ang, ok


def _stig(tem, a_nm, a_deg, cap=60):
    a_nm = min(a_nm, cap)
    k = tem.state()["aberrations"]
    kx, ky = k["A1"] * math.cos(math.radians(2 * k["A1a"])), k["A1"] * math.sin(math.radians(2 * k["A1a"]))
    mx, my = a_nm * math.cos(math.radians(2 * a_deg)), a_nm * math.sin(math.radians(2 * a_deg))
    nx, ny = kx - mx, ky - my
    tem.aberrations(A1=(math.hypot(nx, ny), math.degrees(math.atan2(ny, nx)) / 2 % 180))


def _move(tem, target, measured):
    tem.set(defocus_nm=tem.state()["defocus_nm"] + (target - measured))


def tem_focus(tem, task):
    if task["id"] != "tem-focus-stig":
        return
    target = task["target"]["df_true_nm"]
    start = tem.state()["defocus_nm"]
    for off in (0, -60, 60, -120, 120):
        tem.set(defocus_nm=start + off)
        df, a, ang, ok = _signed(tem)
        if ok:
            break
    else:
        return
    _move(tem, -80, df)
    last = None
    for _ in range(4):
        df, a, ang, ok = _measure(tem)
        if ok:
            last = df
            if a > 0.3:
                _stig(tem, a, ang)
    if last is not None:
        _move(tem, target, last)
    df, a, ang, ok = _signed(tem)
    if ok:
        _move(tem, target, df)


# align(tem, task) for challenge 3.8. corrector: two-image fit at a known defocus offset, 4 rounds,
# then Sawada rounds (segment autocorrelation at
# +-D, median over 10 defoci per round). TEM task: the organizers' baseline approach is kept for now.
D, DNM = 60, 5
DS = range(40, 131, 10)   # nm, Sawada defoci


def set_knob(tem, k, dc=0):
    ab = to_ab(k)
    tem.set(defocus_nm=float(ab["C1"] + dc))
    tem.aberrations(A1=(ab["A1"], ab["A1a"]), B2=(ab["B2"], ab["B2a"]), A2=(ab["A2"], ab["A2a"]),
                    A3=(ab["A3"], ab["A3a"]), Cs_um=float(ab["C3"]))


def corrector(tem, budget):
    def image_at(k, dc=0):
        set_knob(tem, k, dc)
        return np.asarray(tem.acquire().image, dtype=float)
    knob = np.zeros(10)
    for rnd in range(4):
        t1, t2, w = match(image_at(knob, D), image_at(knob, D + DNM), half=24, up=50)
        c, u = fit_robust(t1, t2, DNM * 10, w)
        c[0] -= D * 10
        knob = knob - c
    used = 8
    while used + 2 * len(DS) <= budget - 1:
        cs = [fit_pair(image_at(knob, d), image_at(knob, -d), d * 10)[0] for d in DS]
        used += 2 * len(DS)
        knob = knob - np.median(cs, 0)
    set_knob(tem, knob)


def align(tem, task):
    if task["id"] == "corrector-ronch":
        corrector(tem, task["budget"])
    else:
        tem_focus(tem, task)
