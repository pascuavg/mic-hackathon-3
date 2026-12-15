# 3.8 corrector: what the episode gives us

- Baseline reproduced Dec 14 at TEM-view `54f8bba` (kit patches applied on connect): TEM 93.6, corrector 0, leaderboard 46.8.
- Sealed episode: mode `ronch`, Au nanoparticles on carbon specimen, 200 kV, aperture 45 mrad, knobs at 0. `acquire()` takes 0.41 s and returns a 256 x 256 float image, empty calibration. A repeat acquisition is identical (no noise).
- `analyze()` has nothing for Ronchigram mode and a failed call still costs one unit of budget.
- Hidden ranges (js/scenarios.js): C1 ±2–40 nm, C3 ±6–60 µm, A1 8–118 nm, B2 120–2520 nm, A2 120–2520 nm, A3 0–15 µm. True optics = knob + hidden, n-fold terms added as vectors at n·angle.
- `align/ronchsim.py` reproduces the twin's Ronchigram exactly (correlation 1.0, seeds 1 and 2), 0.4 s per image in numpy.

## Not to use in the scored method

The film phase screen is generated from a fixed seed (99), the same in every episode and ignoring the stage position. With the film known, one image pins down all six aberrations, which would not transfer to a real specimen. The method trains on random films instead. The fixed film and the stage-independence are physics-audit (3.9) findings.
