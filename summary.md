# Corrector alignment that survives a real electron gun

Vadim Pascua - UW Chemistry, Raftery Lab · Batool Mutawe - UW Applied Mathematics  
Microscopy Hackathon 3, challenge 3.8, TEM-view [3] · Code: [GitHub](https://github.com/pascuavg/mic-hackathon-3) · Video, PDF: [Drive](https://drive.google.com/drive/folders/1mf6FFPsgt0ehhW94Z7cMw6j5FZZoyLL4?usp=sharing)

**Leaderboard 96.7 (baseline 46.8), with 28 of the 150 allowed images for the corrector.** Organizers' `evaluate.py`, seeds 1-10: corrector 96.3 (baseline 0), TEM 97.0 with our own joint Thon-ring fit (baseline 93.6; 96.5 vs 91.3 on 40 fresh draws), every seed aligned in both tasks; unseen seeds 11-50: 96.1. This scored entry is our Ronchigram tuner on the stock twin; the scan tuner below needs a scan mode the stock twin lacks, so its results come from our fork.

**The finding.** Ronchigram-based tuning, the standard method and the basis of our own entry, stops working once the electron gun has a realistic source size. The organizers' twin draws its Ronchigram from a point source; given the source size its own STEM images already use, our entry aligns 6, 6 and 9 of 10 official seeds at 1 Å on three shot-noise draws, and none at 2 Å on any. A tuner that reads the whole 4D scan instead scores 100 on every seed from ~0 to 2 Å. A Claude agent that is not told the source size picks between the two methods from the evidence: 59 of 60 aligned over 20 seeds, 30 of 30 on held-out seeds 11-20.

![Figure 1](packaging/fig_summary.png)

*Figure 1. Organizers' TEM-view twin, `corrector-ronch` seeds 1-10, scored by the twin, 5 counts/px shot noise for both arms; Ronchigram tuner is the 28-image leaderboard setting. Labels: seeds aligned, first noise draw. Twin fork: one physics change (source blur, matching our simulator to r = 1.00000) plus a scan mode; patch in `align/twinfork/`.*

## 1. Why Ronchigram tuning breaks on a real gun

In our simulator (`align/ronchsim_torch.py`, full loop, 12 random films per cell, 5 counts/px, the dose of the real data below), Ronchigram tuning aligns 12 / 10 / 1 / 0 of 12 at source sd 0 / 0.5 / 1 / 2 Å (exp26). The coarse stage fails first: a finite source blurs the near-atomic speckle whose shift it tracks, and the median error after it grows from 14.5 to 127 at 1 Å. Thon rings then fade as well: at 400 nm defocus the first ring has a 10 Å period on the specimen, and a 2 Å blur takes it to the noise floor (exp24). Real Weizmann Themis 4D-STEM frames [5] (200 kV, 5 counts/px, amorphous carbon) show no Thon rings in any 48 px segment over 900 frames (exp25), as the map predicts. Defocus and convergence angle were not recorded, so this is consistency, not proof.

## 2. The fix: read the whole 4D scan

In a scan, each detector pixel's bright-field image is shifted by the aberration gradient grad W (parallax, or tilt-corrected bright field [4], an established 4D-STEM measurement). A finite source blurs that image but cannot move it. We made it the measurement of a closed alignment loop. In simulation from raw random draws it aligns 12, 12 and 11 of 12 at 1, 2 and 5 Å, where the Ronchigram loop aligns 1, 0 and 0 (exp39-40): the limit moves from ~1 Å to 5-10 Å. The fix is a detector result: it needs a pixelated 4D-STEM detector, works at 5 counts/px, and is checked on a real 4D-STEM recording (section 4).

**In the organizers' twin** (Figure 1): 100 on every seed at ~0, 1 and 2 Å with 24 x 24 scans, 60 s per alignment; with a coarser scan round, 9 of 10 at 3 Å (mean 85.6); at 5 Å 0 of 10 (`align/results/twinfork_final.txt`), so the twin's limit lies between 3 and 5 Å, below the 5-10 Å of our simulator. **At the Ronchigram entry's total dose** (4 then 12 counts per binned pixel over the two fine scans) it aligns 10 of 10 at 1 Å and 7 of 10 at 2 Å on each of three noise draws, where the entry aligns 6-9 and 0. The first round only has to get close and the last has to measure small shifts, so the dose goes last (12 then 4: 3 of 10). At full dose (1,168 frames at 5 counts/px, ~40x) it is 10 of 10 at 1 and 2 Å on all four draws (`twinfork_dose2.txt`, `twinfork_scan_draws.txt`).

## 3. An agent that picks its method and knows when to stop

Claude (`align/twinfork/agent.py`) gets three tools: a ring-contrast check, a probe-shift coarse round and a scan round. It is not told the source size. It tunes on rings where they hold (~0 and 1 Å) and switches to the scan where they don't (2 Å), and always confirms with a scan: **29 of 30 aligned** on seeds 1-10 (mean score 100, 100 and 90 at ~0, 1 and 2 Å); on its one miss it stopped and reported "NOT converged". Its ring-contrast thresholds were set on seeds 1-2, so we ran it unchanged on held-out seeds 11-20: **30 of 30**, all scoring 100, with the same choices at every source size. About $0.09 per alignment.

## 4. A real microscope, where the rings are gone

On the open Weizmann Themis 4D-STEM scan, parallax gives **C1 66.0 nm, A1 0.6, B2 0.7, A2 0.6 nm, C3 0.16 µm**, every scan quadrant below 4 nm in coma and three-fold, and the independent energy-filtered recording agrees (C1 65.2 nm, 1.3%; scan rotation 267.8 vs 267.1 deg). Real data has no ground truth, so agreement between independent recordings is the check. Given the same data, the agent rejected the rings, trusted parallax, and found the ~8 nm height step in one quadrant of the double-layer foil ($0.15, `align/results/wz_agent_report.md`). No hardware was steered: the hackathon offers twins only. The loop runs through an instrument layer with hard limits (`align/scope.py`: step clamp, travel limit, undo, dry run).

## 5. Order of correction, and why

- **All terms at once, from one shift field.** Shadow shift, segment magnification and parallax shift are each the gradient of W, so C1, A1, B2, A2, C3 and A3 come from one linear fit. Term-by-term tuning wastes images, since each term's error leaks into the others' measurements.
- **Coarse before fine, by capture range.** Far out, Thon rings are absent, so the first stage reads a large signal (shadow shift at 60 nm, after Akima & Yoshida [1], or a coarse scan step). Fine stages (Sawada-style segment fits [2]; 24 x 24 parallax) are precise over a small range; each stage hands over inside the next one's range.
- **Defocus as the ruler.** It is the one term set exactly, so every stage measures at a known defocus, and the scan stage uses a known defocus step to calibrate the scan itself.
- **Choose the measurement by coherence.** Rings need a coherent gun; parallax does not. Ring contrast after the coarse rounds decides, which is the agent's decision.
- **Stop at the measurement floor.** Past two fine rounds the error wanders at the film-texture bias (exp46), so the loop stops.

## 6. Built for a real column, honestly

- **Drift.** 5 Å of drift per scan breaks the scan tuner (twin: 3 of 10); one extra scan at a known -10 nm defocus step calibrates the scan map: 9 of 10 in the twin, 12 of 12 in simulation with drift, 3% distortion and detector blur together (exp41).
- **Every setting chosen on random films, not the twin.** The 28-image setting lowered the error on random films too (median E 2.10 vs 2.45, exp46).
- **A shortcut left untaken.** The twin uses one fixed film for every seed, so every Ronchigram method stops with the same coma and three-fold offset. Learning that offset would add about 7 points and transfer to no microscope; we did not use it (audit finding 1, `audit/REPORT.md`).

**Also submitted:** 3.9 twin audit (`audit/REPORT.md`, 6 findings, 5 reproduced by `audit/repro.py`) · 1.9 Thon fit, 91.5 vs reference 75.2 on 40 truth-known twin cases (`entries/1.9/`) · 3.7 calibration by simulation, 79.2 (`entries/3.7/`). **Next, on hardware:** step the spot size through `SafeScope`; the agent should switch to the scan.

**References.** [1] Akima & Yoshida, *Microscopy* 63, 325 (2014). [2] Sawada et al., *Ultramicroscopy* 108, 1467 (2008). [3] dos Reis, TEM-view, doi:10.5281/zenodo.24124292 (2026). [4] Yu et al., *Nat. Methods* 22, 2138 (2025). [5] Seifer, Houben & Elbaum, doi:10.5281/zenodo.17041454 (2025).
