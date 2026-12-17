# Corrector alignment that survives a real electron gun

**Authors:** Vadim Pascua - UW Chemistry, Raftery Lab · Batool Mutawe - UW Applied Mathematics

Microscopy Hackathon 3, challenge 3.8 (Autonomous TEM/STEM alignment, TEM-view). Two-page summary: [`summary.md`](summary.md). Video (1:58) and PDF: [Google Drive](https://drive.google.com/drive/folders/1mf6FFPsgt0ehhW94Z7cMw6j5FZZoyLL4?usp=sharing).

- **Leaderboard 96.7** (baseline 46.8), organizers' `evaluate.py`, seeds 1-10: corrector 96.3 with **28 of 150 images**, TEM 97.0, every seed aligned. Unseen seeds 11-50: 96.1, every seed aligned (`align/results/eval07_heldout_11-50.txt`).
- **The finding.** Ronchigram tuning, our entry included, breaks down once the gun has a real source size. In the organizers' twin, given the source size its STEM images already use, our entry aligns 6, 6 and 9 of 10 seeds at 1 Å on three shot-noise draws (21 of 30 runs; no seed fails all three) and none at 2 Å on any (`twinfork_final.txt`, `twinfork_redraw.txt`, `twinfork_draw3.txt` in `align/results/`).
- **The fix.** A tuner that reads the whole 4D scan (parallax) scores 100 on every seed at 1 and 2 Å, in about a minute each, and 5-9 of 10 at 3 Å over three draws, the edge of its range; 0 of 10 at 5 Å. At the Ronchigram entry's total dose (4 then 12 counts per binned pixel over the two fine scans) it aligns 10 of 10 at 1 Å and 7 of 10 at 2 Å on each of three noise draws; at full dose (1,168 frames, ~40x) 10 of 10 at 1 and 2 Å on all four draws (`align/results/twinfork_dose2.txt`, `twinfork_dose3.txt`, `twinfork_scan_draws.txt`). With 5 Å of drift per scan, one extra scan at a known defocus step takes it from 3 to 9-10 of 10 at 2 Å over three draws (`align/results/twinfork_draws_3A_drift.txt`).
- **An agent that picks its method.** Claude, not told the source size, chooses rings or the scan: 59 of 60 aligned over 20 seeds, 30 of 30 on held-out seeds 11-20, and it reports "NOT converged" on the one it missed.
- **Real data.** On a Weizmann Themis 4D-STEM scan with no Thon rings, parallax gives C1 66.0 nm and coma, astigmatism and three-fold under 1 nm; the energy-filtered recording agrees.

The leaderboard score is our entry on the stock twin: organizers' `evaluate.py`, TEM-view unchanged apart from the kit's own patch. The scan tuner needs a 4D scan mode the stock twin lacks, so the twin comparisons come from our fork, built to drop into the existing build: one `git apply` on the same TEM-view commit, 7 changed lines of physics (the source blur, matching our simulator to r = 1.00000) and a scan mode of about 100 lines, driven through the same Python `Microscope` interface (`align/twinfork/coherence-scan.patch`). No real microscope was steered: the hackathon offers twins only.

## Reproduce

```
git clone https://github.com/pycroscopy/DTMicroscope.git vendor/DTMicroscope
git -C vendor/DTMicroscope checkout 17245ba
git clone https://github.com/Advanced-EM/TEM-view.git vendor/TEM-view
git -C vendor/TEM-view checkout 54f8bba          # Python client for the twin
uv sync
git clone https://github.com/Advanced-EM/TEM-view-hackathon-2026.git vendor/TEM-view-hackathon-2026
git -C vendor/TEM-view-hackathon-2026 checkout 8cc3755   # the commit we scored against
$env:PYTHONUTF8 = "1"
uv run python align/build_submission.py          # builds align/submission.py from align/submit_main.py
cd vendor/TEM-view-hackathon-2026/challenges/02-auto-alignment
uv run --project ../../../.. python evaluate.py ../../../../align/submission.py --seeds 1-10 --task corrector-ronch
```

Twin head-to-head needs our fork (TEM-view plus `align/twinfork/coherence-scan.patch`) and Node.js:

```
git clone https://github.com/Advanced-EM/TEM-view.git vendor/TEM-view-coherence
git -C vendor/TEM-view-coherence checkout 54f8bba
git -C vendor/TEM-view-coherence apply ../../align/twinfork/coherence-scan.patch
$env:FINE = "24,5,2,10"; uv run python align/twinfork/run.py 1-10 0.05,1,2 ring,scan     # ~0, 1, 2 A
$env:MID = "24,12,2"; uv run python align/twinfork/run.py 1-10 3,5 scan             # 3 and 5 A
```

Results: `align/results/twinfork_final.txt`. Agent: `uv run python align/twinfork/agent.py SEEDS SRC plain` runs a scripted policy with no API; without `plain` it calls Claude (paid, about $0.09 per alignment).

## Where things are

| Path | What |
|---|---|
| `summary.md`, `packaging/` | Two-page summary (PDF in `packaging/summary.pdf`), abstract, figure |
| `STATUS.md`, `align/NOTEBOOK.md`, `align/LOG.md` | Current numbers; every experiment with idea, test, outcome, decision; full tables |
| `align/` | Simulator (`ronchsim_torch.py`), fine stages (`sawada.py`, Lupini), parallax, instrument layer with hard limits (`scope.py`) |
| `align/twinfork/` | TEM-view fork, head-to-head runner, Claude agent |
| `align/VALENCY.md`, `align/PRIOR_ART.md` | Literature found and what it changed, measured |
| `audit/`, `entries/1.9/`, `entries/3.7/` | Side entries: 3.9 twin audit, 1.9 Thon fit, 3.7 calibration |
| `video/` | Video renderer (`v6render.py`) and script (`v6.py`) |

## Relevance beyond the challenge

- **Agent-driven instruments:** Claude chooses ring tuning or the 4D scan without being told the source size,
  aligns 59 of 60 (30 of 30 on held-out seeds), and reports "NOT converged" on its miss; on real Themis data it rejects the rings and finds
  the foil's height step (`align/twinfork/agent.py`, `align/results/wz_agent_report.md`).
- **Detectors:** the fix needs a pixelated 4D-STEM detector, works at 5 counts/px, and is checked on a real
  4D-STEM recording.
- **Instrument makers:** automated corrector alignment that holds on a finite source, written against an
  instrument layer with hard limits (`align/scope.py`); the real data is from a Themis.
- **Literature search (Valency):** six searches led to the fine stages behind the 96.7 entry; measured effect in
  `align/VALENCY.md`.

## References

- Akima, H. & Yoshida, T. Measurement of large low-order aberrations by using a series of through-focus Ronchigrams. *Microscopy* 63, 325-332 (2014). doi:10.1093/jmicro/dfu010. Our coarse stage.
- Sawada, H. et al. Measurement method of aberration from Ronchigram by autocorrelation function. *Ultramicroscopy* 108, 1467-1475 (2008). doi:10.1016/j.ultramic.2008.04.095. Our fine stage.
- Lupini, A. R. et al. Aberration measurement using the Ronchigram contrast transfer function. *Ultramicroscopy* 110, 891-898 (2010). doi:10.1016/j.ultramic.2010.04.006. Local-CTF stage, tested in simulation.
- Yu, Y. et al. Dose-efficient cryo-electron microscopy for thick samples using tilt-corrected scanning transmission electron microscopy. *Nature Methods* 22, 2138-2148 (2025). doi:10.1038/s41592-025-02834-9. Tilt-corrected bright field (parallax), the measurement behind the scan tuner.
- dos Reis, R. Seeing with Electrons (TEM-view): a physics-based transmission electron microscope simulator and digital twin. Zenodo (2026). doi:10.5281/zenodo.24124292. The twin; our fork patches it (PolyForm Noncommercial 1.0.0).
- Seifer, S., Houben, L. & Elbaum, M. 4D-STEM dataset of double carbon foil, defocused. Zenodo (2025). doi:10.5281/zenodo.17041454. CC BY 4.0. The real Themis data.

Further prior art and what each search changed: `align/PRIOR_ART.md`, `align/VALENCY.md`.

## License

BSD 3-Clause (`LICENSE`). TEM-view excerpts in `align/twinfork/` stay under TEM-view's PolyForm Noncommercial 1.0.0 (`align/twinfork/NOTICE.md`).

## Cite

Pascua, V. & Mutawe, B. Corrector alignment that survives a real electron gun. Microscopy Hackathon 3, challenge 3.8 (2026). https://github.com/pascuavg/mic-hackathon-3

## Before the challenge

The general toolkit (`mickit/`) and notes on the other twins are in [`docs/pre-challenge.md`](docs/pre-challenge.md).
