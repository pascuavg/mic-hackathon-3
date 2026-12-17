# Corrector alignment to a perfect score that survives a real electron gun

Vadim Pascua - UW Chemistry, Raftery Lab · Batool Mutawe - UW Applied Mathematics  
Microscopy Hackathon 3, challenge 3.8, TEM-view [3] · Code: [GitHub](https://github.com/pascuavg/mic-hackathon-3) · Video, PDF: [Drive](https://drive.google.com/drive/folders/1mf6FFPsgt0ehhW94Z7cMw6j5FZZoyLL4?usp=sharing)

**Corrector 100 on every seed, with 38 of the 150 allowed images.** Organizers' `evaluate.py` on the stock twin, CPU only, about 20 s per alignment: corrector 100 on public seeds 1-10 and on all 100 held-out seeds 1001-1100; 300 of 300 held-out seeds score 100 in our own runs of the same code. TEM task 97.0 (baseline 93.6), **leaderboard 98.5** on seeds 1-10 (baseline 46.8). **The wall, and what breaks it.** Standard Ronchigram fits, our own Sawada-style tuner included, hit a wall near 96: tuned on random films, it scores 96.7 on the same evaluator (corrector 96.3) and more images or rounds do not move it (exp46), because every fit treats the specimen as noise and the film's texture biases it. The last step is a **joint specimen and aberration fit**: one film and the ten aberration coefficients fit together to ten more images, which removes that bias.

**The finding.** Ronchigram tuning, the standard method, breaks down once the gun has a realistic source size, and the twin cannot show it: it draws its Ronchigram from a point source. In our fork of the twin with the source blur its own STEM images already use (Figure 1), the standard Ronchigram tuner aligns 23 of 50 runs at 1 Å and 0 of 50 at 2 Å. The joint fit carries it to 40 of 40 at 1 Å. Beyond that, a tuner that reads the whole 4D scan scores 100 on every seed at 0.7, 1, 2 and 3 Å. A Claude agent, not told the source size, chooses between rings and the scan from the evidence.

![Figure 1](packaging/fig_summary.png)

*Figure 1. Mean twin score by source size; labels: seeds aligned. Point source: stock twin, held-out seeds 1001-1100. 0.7-3 Å: our twin fork (one physics change, the source blur, plus a scan mode; `align/twinfork/`), 5 counts/px shot noise for every method, standard fits over five noise draws of seeds 1-10, the other arms over seeds 1-40. Numbers parsed from the result files by `align/fig_headline.py`.*

## 1. Why Ronchigram tuning stalls, and the joint fit

A Ronchigram is the shadow of a thin film through a defocused probe; Sawada-style segment fits [2] read the aberrations from how that shadow distorts. The film's own texture leaks into every fit, so on random films the error stops near E 2 (phase error in units of π/4 at 30 mrad) however many images are added (exp46). We fit the film too: one phase map and ten coefficients, by gradient descent through the Ronchigram forward model, to a ±40-120 nm defocus series (`align/joint_polish.py`). The film starts flat every episode and is learned from that episode's images only. On 36 random films in simulation, from where our pipeline stops, median E goes 1.65 → 0.23 (36 of 36 improved; with a 0.5 Å source in the data, 2.13 → 0.66, 36 of 36). With 4 images instead of 10 it still scores 100 on all 100 stock-twin seeds, but with a finite source it leaves less margin (1 Å: 9 of 10 against 10 of 10), so the submission keeps 10.

**What it is not.** The twin uses one fixed film for every seed, so every Ronchigram method stops at the same offset; learning that offset across seeds would add points and transfer to no microscope, and we did not (audit finding 1, `audit/REPORT.md`). The polish finds nearly the same correction on every seed for that reason, but it re-learns the film from scratch in each episode, and it gives the same gain on random films. Its forward model is the twin's own; on the fork, where the beam no longer matches it, the gain holds to 1.5 Å (9 of 10) and fades at 2 Å (3 of 20).

## 2. Why Ronchigram tuning breaks on a real gun

In our simulator (12 random films per cell, 5 counts/px), Ronchigram tuning aligns 12 / 10 / 1 / 0 of 12 at source sd 0 / 0.5 / 1 / 2 Å (exp26). A finite source blurs the speckle whose shift the coarse stage tracks, then the Thon rings: at 400 nm defocus the first ring has a 10 Å period on the specimen, and a 2 Å blur takes it to the noise floor (exp24). Real Weizmann Themis 4D-STEM frames [5] (200 kV, 5 counts/px, carbon) show no Thon rings in any segment over 900 frames (exp25), as the map predicts.

## 3. The scan tuner: read the whole 4D scan

In a scan, each detector pixel's bright-field image is shifted by the aberration gradient (parallax, or tilt-corrected bright field [4]). A finite source blurs that image but cannot move it. As the measurement of a closed loop: in the fork, 100 on every seed at 0.7, 1, 2 and 3 Å (10/10, 31/31, 30/30, 10/10) with 24 x 24 scans; at the Ronchigram tuner's own total dose 10 of 10 at 2 Å; at 1 count/px 16 of 16; with 5 Å drift per scan, one extra scan at a known defocus step calibrates the scan map (10 of 10). Coarser scans have a floor: 16 x 16 aligns 20 of 20, 12 x 12 none.

## 4. An agent that picks its method and knows when to stop

Claude (`align/twinfork/agent.py`) gets a ring-contrast check, a probe-shift coarse round and a scan round, and is not told the source size. Its ring threshold was set on seeds 1-2; on seeds 3-20 it aligns **31 of 31** at 1 and 2 Å, 15 of 15 on held-out seeds 11-20, tuning on rings where they hold and switching to the scan where they don't. Without the ring reading it still aligns 16 of 16, always by the slower scan: the reading saves time, the scan check decides success. An API failure hands over to the same scripted rule (tested offline), which alone aligns 20 of 20 on seeds 11-20.

## 5. A real microscope, where the rings are gone

On the open Weizmann Themis 4D-STEM scan, parallax gives **C1 66.0 nm, A1 0.6, B2 0.7, A2 0.6 nm, C3 0.16 µm**, and the independent energy-filtered recording agrees (C1 65.2 nm). The joint fit, run on blocks of 6 x 6 neighboring probe positions (the ptychographic form of the same idea; the scan has one defocus), gives C1 66.1-66.7 nm on five blocks of one recording and 65.5-66.0 nm on the other, A1 0.5-0.9 nm, and picks the same scan orientation in all ten (exp50). Real data has no ground truth, so agreement between methods and recordings is the check. No hardware was steered: the hackathon offers twins only. The loop runs through an instrument layer with hard limits (`align/scope.py`: step clamp, travel limit, undo, dry run).

## 6. Order of correction, and limits

- **All terms at once.** Shadow shift, segment magnification and parallax shift are each the gradient of W, so C1 through A3 come from one fit; term-by-term tuning leaks each error into the others.
- **Coarse before fine, by capture range**, with defocus as the ruler: shadow shift at 60 nm (after Akima & Yoshida [1]) or a coarse scan step, then Sawada segment fits [2] or 24 x 24 parallax, then the joint fit, which works from within about E 4 and does not rescue a far start.
- **Choose the measurement by coherence.** Rings need a coherent gun; parallax does not.
- **Measured limits.** The Ronchigram path needs about 2 counts/px (polish 8 of 10 at 2, 0 of 10 at 1). Energy spread: parallax in simulation holds to 50 Å focal spread (12 of 12) and floors at E 2.8 at 75 Å; rings drop to 6 of 12 at 25 Å. Every setting was chosen on random films, not on the twin.

**Also submitted:** 3.9 twin audit (`audit/REPORT.md`) · 1.9 Thon fit, 91.5 vs reference 75.2 (`entries/1.9/`) · 3.7 calibration by simulation, 79.2 (`entries/3.7/`). **Next, on hardware:** step the spot size through `SafeScope`; the agent should switch to the scan.

**References.** [1] Akima & Yoshida, *Microscopy* 63, 325 (2014). [2] Sawada et al., *Ultramicroscopy* 108, 1467 (2008). [3] dos Reis, TEM-view, doi:10.5281/zenodo.24124292 (2026). [4] Yu et al., *Nat. Methods* 22, 2138 (2025). [5] Seifer, Houben & Elbaum, doi:10.5281/zenodo.17041454 (2025).
