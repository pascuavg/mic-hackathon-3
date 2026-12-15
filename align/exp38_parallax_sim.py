# exp38: does a 4D-STEM scan (parallax, as exp37 on the real Themis) measure the fine terms under a finite
# source, where the Ronchigram fits plateau (exp35/36: 1 of 12 draws aligned at 1 A, 0 of 12 at 2 A)?
# Forward model: coherent Ronchigrams on a 64x64 scan (film rolled 5 grid px = 0.97 A per step), then the
# Gaussian source applied as a blur of the 4D data along the scan axes. That is exact, not an approximation:
# an incoherent source is an incoherent sum over probe positions, and moving the probe is moving the film.
# Each detector bin (8x8 px) gives a 64x64 virtual BF image; its shift is grad W(theta), fit as in exp37
# except the scan frame is the specimen frame here, so no rotation search.
# usage: python align/exp38_parallax_sim.py SRCS NDRAWS
import sys; sys.path.insert(0, "align")
import numpy as np, torch, ronchsim as R, draws, measure as M
import ronchsim_torch as RT, xcorr
from scipy.ndimage import gaussian_filter, fourier_shift

R.N = RT.N = 2048
ap, dx = R.geometry(45)
NS, ST, BIN = 64, 5, 8      # scan positions per side, grid px per step, detector binning
STEP = ST * dx
D = 30                      # nm deliberate defocus while scanning


def film(rng, corr=3.0, rms=0.45):
    """Random phase film with ~corr A features: the twin's 0.75 A film is finer than the 0.97 A scan step
    and its virtual images alias (first try: a 30 nm defocus read back as 11.3 nm)."""
    a = gaussian_filter(rng.random((R.N, R.N)) - 0.5, corr / dx, mode="wrap")
    a -= a.mean()
    return a * rms / np.sqrt((a**2).mean())


def scan4d(ab, phase):
    """(NS, NS, 32, 32) coherent binned 4D data: probe fixed, film rolled by (i, j) * ST grid px."""
    g = RT._grid(45)
    c = RT._chi(g["tx"], g["ty"], ab)
    probe = torch.fft.ifft2(g["A"] * torch.polar(torch.ones_like(c), -torch.remainder(c, 2 * np.pi)).to(torch.complex64))
    obj = RT._obj(phase)
    out = np.zeros((NS, NS, 256 // BIN, 256 // BIN), np.float32)
    for i in range(NS):
        for j in range(NS):
            o = torch.roll(obj, (i * ST, j * ST), (0, 1))
            I = torch.fft.fft2(probe * o).abs().square().reshape(-1)
            det = (sum(w * I[k] for k, w in zip(g["idx"], g["wts"])) * g["mask"]).reshape(256 // BIN, BIN, 256 // BIN, BIN)
            out[i, j] = det.sum((1, 3)).cpu().numpy()
    return out


def measure(d4, sign):
    nb = d4.shape[2]
    t = (np.arange(nb) + 0.5) / nb * 2 - 1
    tx, ty = np.meshgrid(t * ap * 1.08, t * ap * 1.08)
    sel = np.hypot(tx, ty) < 0.85 * ap
    order = np.argsort(np.hypot(tx, ty)[sel])
    V = d4[:, :, sel].transpose(2, 0, 1)[order].astype(float)
    V = np.array([v - gaussian_filter(v, 10) for v in V])
    th = np.column_stack([tx[sel][order], ty[sel][order]])
    sh, q, _ = xcorr.shifts(V, 16)
    G = M.grad(th[:, 0], th[:, 1]); n = len(th)
    A = np.zeros((2 * n, 12)); A[:n, :10] = G[0]; A[n:, :10] = G[1]; A[:n, 10] = 1; A[n:, 11] = 1
    # scan axes: rows are y, cols are x; sign fixed once from a known C1 (see __main__)
    b = sign * np.concatenate([sh[:, 1], sh[:, 0]]) * STEP
    w = np.sqrt(np.clip(np.concatenate([q, q]), 0, None))
    c, *_ = np.linalg.lstsq(A * w[:, None], b * w, rcond=None)
    return c[:10], float(np.median(q))


def episode(k, src, sign, dose=None, rounds=2):
    rng = np.random.default_rng(2000 + k)
    hid = M.to_vec(draws.draw(rng)); ph = film(rng)
    nrng = np.random.default_rng(7000 + k)
    # fine-stage test: start from a tenth of the drawn aberrations (E ~ 10-25, what the probe-shift coarse
    # stage hands over under a 1-2 A source in exp36); a 62 A scan cannot hold the shifts of a raw draw
    knob = -0.9 * hid; Es = [R.phase_error(M.to_ab(hid + knob))]
    for _ in range(rounds):
        ab = dict(M.to_ab(hid + knob)); ab["C1"] += D
        d4 = scan4d(ab, ph)
        if src > 0:
            d4 = gaussian_filter(d4, (src / STEP, src / STEP, 0, 0), mode="nearest")
        if dose:
            d4 = nrng.poisson(d4 / d4.mean() * dose).astype(np.float32)
        c, q = measure(d4, sign)
        c[0] -= D * 10
        knob = knob - c
        Es.append(R.phase_error(M.to_ab(hid + knob)))
    return Es, q


if __name__ == "__main__":
    srcs = [float(s) for s in sys.argv[1].split(",")]
    nd = int(sys.argv[2])
    dose = float(sys.argv[3]) if len(sys.argv) > 3 else None
    # sign of the scan-to-shift map: a pure 30 nm defocus must read back as +300 A
    ph0 = film(np.random.default_rng(1))
    c, _ = measure(scan4d(dict(M.to_ab(np.zeros(10)), C1=D), ph0), 1)
    sign = 1 if c[0] > 0 else -1
    print(f"calibration: C1 reads {c[0] / 10:.2f} nm for {D} nm, sign {sign}", flush=True)
    for src in srcs:
        res = [episode(k, src, sign, dose) for k in range(nd)]
        E = np.array([r[0] for r in res])
        print(f"src {src} dose {dose}: median E per round {np.round(np.median(E, 0), 2).tolist()}  final {np.round(E[:, -1], 2).tolist()}  "
              f"aligned(E<=2.6) {int((E[:, -1] <= 2.6).sum())}/{nd}  median q {np.median([r[1] for r in res]):.2f}", flush=True)
