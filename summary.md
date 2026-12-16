# Autonomous corrector alignment that knows when to stop

Team: Vadim Pascua
Challenge: 3.8 Autonomous TEM/STEM Alignment (TEM-view, Northwestern). Related entries: 3.9 physics audit (`audit/REPORT.md`), 1.9 CTF cross-check, 3.7 instrument calibration.
Code: https://github.com/pascuavg/mic-hackathon-3  Video: [link]

> Ronchigram-based corrector tuning, the method behind our 96.7 leaderboard entry, collapses on a real electron gun: give the organizers' own twin the source size its STEM images already use, and our entry aligns 4 of 10 official seeds at 1 A and none at 2 A. We built the fix. A tuner that reads the aberrations from a 4D scan scores 100 on all ten seeds at both sizes, in about a minute each, and a Claude agent that chooses between the two methods from the evidence aligns 29 of 30 and flags the one it could not finish. On a real Themis recording, where the rings are gone, the same measurement and the same agent recover the probe's aberrations.

What we built:

- **Head to head in the official twin.** TEM-view's Ronchigram treats the gun as a point source, though its STEM images already blur by the profile's `sourceSize` (1.2 A FWHM for its Schottky gun). We applied the same source size to the Ronchigram (16-sample incoherent average, matching our simulator to r = 1.00000) and added a 4D-scan mode, then ran both tuners on `corrector-ronch` seeds 1-10, scored by the twin. Ronchigram entry: 9, 4 and 0 of 10 aligned at ~0, 1 and 2 A (mean 83.7, 67.3, 0.2). 4D scan tuner: 10 of 10 at 1 and 2 A, mean 100 and 99.8, in 60 s per alignment with 24 x 24 scans (13 min with 64 x 64; 16 x 16 starts to lose seeds). Code in `align/twinfork/`.
- **An agent that picks the method and knows when to stop.** Claude (Opus 5.5, `align/twinfork/agent.py`) gets a ring check, a probe-shift coarse round and a scan round, and is not told the source size. It runs coarse rounds, reads the ring contrast, uses ring tuning where the rings hold (9 and 10 of 10 episodes at ~0 and 1 A) and switches to the scan where they don't (all 10 at 2 A), and always confirms with a scan. 29 of 30 aligned, mean score 100, 100 and 90; on the one miss it stopped and reported "NOT converged ... needs investigation". About 2 minutes and $0.09 per alignment. Two earlier prompt versions failed in instructive ways (`align/LOG.md`).
- **A real microscope, where the rings are gone.** On the open Weizmann 4D-STEM scans (Themis, 200 kV, 5 counts/px), parallax gives C1 66.0 nm, coma 0.7 nm, three-fold 0.6 nm, C3 0.16 um, with the energy-filtered recording agreeing to 1.3% and every scan quadrant below 4 nm in coma and three-fold. Given the same recordings and the three measurements, the agent rejected the ring method ("no Thon rings"), limited the probe-shift fit to C1, trusted parallax, resolved the detector-mirror ambiguity from the scan rotation agreeing across all four fits, and found the ~8 nm height step in one quadrant ($0.15, `align/results/wz_agent_report.md`).
- **Leaderboard 96.7** with the organizers' `evaluate.py`, seeds 1-10: corrector 96.3 with 28 of the 150 allowed images (baseline 0), TEM 97.0 (baseline 93.6), 10 of 10 aligned in each. The corrector setting (5 defoci, 2 fine rounds) was chosen on random films, not the twin's: it halves the images and lowers the error there too (median E 2.10 vs 2.45, exp46). The twin's one fixed film leaves every Ronchigram method the same coma and three-fold offset on every seed; learning that offset would add about 7 points and transfer to no real column, so we did not (audit finding 1).
- **Our own TEM method**: a joint Thon-ring fit over a defocus series. 96.5 vs 91.3 for the baseline on 40 fresh draws; the baseline scores 0 on 4 of them, ours never below 93.
- **The coherence map**: aligned films vs source size and dose for the full loop. The cliff sits between 0.5 and 1 A source sd at 5 counts/px, right where the twin's own Schottky profile (1.2 A FWHM) puts a real gun. Real 4D-STEM Ronchigrams at this dose show what the map predicts: no Thon rings.
- **A scan removes the coherence cliff.** Parallax (tilt-corrected bright field, an established 4D-STEM measurement we turned into a closed alignment loop; prior art in `align/PRIOR_ART.md`): each detector pixel's image over a scan is shifted by the aberration gradient, and a finite source blurs that image without moving it. In simulation, from raw random draws, a scan-based pipeline aligns 12, 12 and 11 of 12 at 1, 2 and 5 A source size, where the Ronchigram loop aligns 1, 0 and 0 (on the twin's own finer film statistics, 11 and 10 of 12 at 1 and 2 A): the coherence limit moves from 0.5-1 A to 5-10 A. Detector blur, scan distortion and specimen drift are handled: a second scan at a known defocus step calibrates the scan against the corrector, and with it all 12 align under all three together. On the real Weizmann scan it resolves the fine terms the shadow methods could not: C1 66.0 nm, coma 0.7 nm, three-fold 0.6 nm, C3 0.16 um, with the energy-filtered scan agreeing to 1.3% and every scan quadrant below 4 nm in coma and three-fold. The corrected bright-field image (Figure `align/results/fig_wz_parallax.png`) is sharp where the plain one is a blur.
- **Aberrations of a real instrument from frames where ring methods see nothing.** Probe-shift local magnification on the open Weizmann 4D-STEM scan (Themis, 5 counts/px, no Thon rings): C1 70.4 nm agreeing to 2% across five scan blocks, A1 under 3 nm, C3 within 1 um of zero, as a probe-corrected column should be. An independent energy-filtered scan of the same area gives the same scan rotation to 0.05 deg and C1 69.1 nm.
- **A coarse stage that survives a real gun.** In simulation the probe-shift fit hands the fine stage a residual of 7 instead of 53 at 1 A source size and 19 instead of 220 at 2 A, and never runs away. A probe shift commutes with the source blur; a defocus step changes the magnification under it, which is why the published coarse stage diverges.
- **An instrument layer with hard limits** (`align/scope.py`: step clamp, travel limit, exact undo, dry run), so a real microscope is one backend away.

## Problem

An aberration corrector has to be tuned before every session, and the fastest published methods read the aberrations off the Ronchigram: the shadow image of an amorphous film seen through a defocused probe. Simulations, the challenge's digital twin included, model a perfectly coherent point source. A real field-emission gun has a finite source size and an energy spread, and nobody reports how much of either these methods can take.

## Approach

Leaderboard corrector, 28 images: a coarse stage fits the shadow shift between two Ronchigrams 5 nm apart at 60 nm defocus (after Akima & Yoshida 2015), 4 rounds, 8 images; then 2 fine rounds that average Sawada-style segment fits over 5 defocus pairs (40-120 nm). Scan tuner: probe-shift coarse rounds, then 4D-scan parallax rounds (24 x 24 positions), with a coarser scan round in between above 2 A source size.

Order of correction, and why:
- **All first-to-third-order terms at once, from one shift field.** Every method here measures a displacement field (shadow shift, segment magnification, parallax shift), and that field is the gradient of the aberration function, so C1, A1, B2, A2, C3 and A3 come from one linear fit. Correcting one term at a time, as in a hand tableau, wastes images: each term's error leaks into the others' measurements.
- **Coarse before fine, by capture range, not by order.** Far out, the Ronchigram's flat region is small and Thon rings are absent, so the first stage must read a large signal (shadow shift at 60 nm, or a coarse scan step). The fine stages have small capture ranges (segment rings need the column within ~20 phase units; a 24 x 24 scan holds shifts of ~30) and high precision. Each stage hands over inside the next one's range.
- **Defocus as the ruler.** Defocus is the one term we can set exactly, so every stage measures at a known deliberate defocus and subtracts it, and the scan stage uses a known defocus step to calibrate the scan itself (drift, distortion).
- **Choose the measurement by coherence.** Thon rings need a coherent gun; parallax does not. Reading ring contrast after the coarse rounds tells which fine stage can work, which is the decision our agent makes.
- **Stop at the measurement floor.** Past two fine rounds the error only wanders at the film-texture bias (exp46), so the loop stops rather than spending images.

Then the question the published work skips: we add shot noise, source size and energy spread to the simulation one at a time and measure what each costs.

## Results

On a coherent source the method is robust to dose (exp20 rerun, 10 random films each):

| Dose (counts/px) | 100 | 20 | 5 |
|---|---|---|---|
| Mean score | 99.1 | 97.1 | 91.8 (88-96 across noise runs) |
| Aligned (E <= 2.6) | 10 of 10 | 10 of 10 | 10 of 10 |

5 counts/px is the dose of the real Weizmann frames: 4.4e6 electrons for the whole alignment. At 5 counts/px one noise realization moves the mean by about 4 points (88.4 with 8 of 10 aligned on the torch rerun), so we quote 88-96. On the twin the corrector scores 90.9 with 10 of 10 aligned (organizer baseline 0), and with our own TEM-half method (97.0 vs 93.6) the leaderboard score is 94.0.

Partial coherence is what breaks it. Full loop with every image partially coherent, 12 random films per cell (exp26):

| Source sd at the specimen | 0 | 0.5 A | 1 A | 2 A | 5 A |
|---|---|---|---|---|---|
| 5 counts/px | 12 of 12 aligned | 10 | 1 | 0 | 0 |
| 5 counts/px, 25 A energy spread (a Themis-class gun) | 6 | 9 | 0 | 0 | 0 |
| 100 counts/px | | | 12 | 3 | 0 |

![Figure 1](align/results/fig_coherence.png)

Figure 1: aligned films out of 12 against source size. The method falls off a cliff between 0.5 and 1 A at the real-data dose; 20x the dose moves the cliff out by about 2x.

The coarse stage breaks first. Error left after the coarse stage alone, before any ring fit (exp26):

| Source sd | 0 | 0.5 A | 1 A | 2 A | 5 A |
|---|---|---|---|---|---|
| Median E after coarse stage | 14.5 | 52 | 127 | 362 | 546 |
| Median final E | 1.3 | 2.0 | 4.8 | 370 | 543 |

The coarse stage matches the speckle shadow between two images 5 nm apart in defocus. A finite source blurs that speckle, the match latches onto the wrong shift, and the fit drives the column further out (starting E is 127-311). The Lupini rounds then rescue what they can: 52 down to 2.0 at 0.5 A, and 95 down to 1.1 at 1 A with 100 counts/px. From 2 A there is too much to recover, and the rings themselves are fading as well: at 400 nm the first Thon ring repeats every sqrt(lambda D) = 10 A on the specimen, so a 2 A blur halves its contrast and removes the outer rings (exp24: ring contrast 0.135 for a point source, 0.062 at 2 A, noise floor about 0.05). Energy spread costs less than source size.

Better matching doesn't help (exp30): low-pass filtering, larger patches and a 4x larger defocus step leave the coarse stage near or above its starting error at 1-2 A. The speckle is near-atomic, so the source blur removes the information itself. What does help is knowing when to stop. A guard that reads the Thon rings before and after the coarse stage, and reverts it if they didn't sharpen (exp29 v3, `align/align_loop.py`), keeps 12 of 12 point-source alignments and 8 of 10 at 0.5 A, and leaves 22 of 24 runs at 2 and 5 A at or near where they started (unguarded: median E 370 and 543). Two guards that judged the coarse stage by its own correction sizes failed both ways first.

Real data: the Weizmann 4D-STEM frames (Themis, 200 kV, 5 counts/px, amorphous carbon) show the shadow moving 16.7 px per 0.706 nm probe step, so they are true Ronchigrams, and a summed 128 px spectrum shows no Thon rings (exp19). Summing each 48 px segment separately over 900 frames (exp25) still shows no rings anywhere on the disc, so the null is not an artifact of averaging over a large block. That fits the coherence map: at this dose the rings, and the alignment, are gone above about 1 A of source size. It doesn't prove the cause, since these frames don't record defocus or convergence angle.

In the organizers' twin, forked only to apply its own source size to the Ronchigram, scored by the twin on `corrector-ronch` seeds 1-10 (`align/results/twinfork.txt`):

| Source sd | ~0 (0.05 A) | 1 A | 2 A |
|---|---|---|---|
| Ronchigram entry (our leaderboard method), mean score / aligned | 83.7 / 9 of 10 | 67.3 / 4 | 0.2 / 0 |
| 4D scan tuner, mean score / aligned | not run | 100 / 10 of 10 | 100 / 10 of 10 |

Both arms see 5 counts/px shot noise, which is why the Ronchigram entry scores 83.7 here against 90.9 on the stock twin. This head-to-head ran the entry's earlier 10-defocus setting (60 images).

## Limits

- 12 films and one noise realization per cell; at 5 counts/px one realization moves a mean score by about 4 points.
- Larger defocus makes the rings coarser on the specimen but finer on the detector (period sqrt(lambda / D)): at 800 nm about 1.5 pixels on a 256 px detector. So the way out is a more coherent probe or more dose, not more defocus. Not simulated above 400 nm.
- The Ronchigram coherence map has no detector blur or drift; the scan pipeline was tested with both (exp41) and needs one calibration scan to handle drift.
- The scan tuner costs time: about 13 minutes per episode in the twin fork, against seconds for the Ronchigram loop, and it needs a pixelated detector.
- No real instrument: the hackathon offers digital twins only. The loop is written against a three-call instrument layer (`align/scope.py`: ronchigram, apply, state) with a safety wrapper (step clamp, travel limit, exact undo, dry run), so a hardware backend is the only missing piece.
- What we tried and dropped, with numbers: a joint fit of all segments (91.8 vs 94.4 for per-segment at 5 counts/px, exp21); calibrated stopping from the fit covariance (honest at 2x widening, but it tracks defocus, not the episode, exp22); every round at 400 nm (91.5 vs 94.1, exp23).

## Next step on a real microscope

Measure the effective source size first (from the probe size at focus, or from Thon-ring contrast in a Ronchigram). Below about 0.5 A, the two-stage loop aligns at 5 counts/px; around 1 A it needs about 100 counts/px; above 2 A the coarse stage diverges and the loop must stop instead of running away. The test we would run on hardware: step the spot size or gun lens (which changes the effective source size) and watch the coarse-stage residual and the Thon rings appear and disappear, through `SafeScope` in dry-run mode first. Above about 1 A, switch to the 4D-scan tuner, with one calibration scan at a known defocus step.
