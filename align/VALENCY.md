# Valency: what it found and what it changed

Before Valency: git tag `pre-valency` (corrector 81.8 on twin seeds 1-10, about 40 on random films). Everything here came after.

## Searches, Dec 14

Script `align/valency_search.py`, `semantic_search_papers`, 6 billed calls (raw results in `cache/valency.json`, kept out of git). 73 distinct papers; the ones below bear on the method.

| Query | Top hits |
|---|---|
| measuring probe aberrations from a Ronchigram in an aberration-corrected STEM | Kimoto & Ishizuka 2017; Lupini et al. 2010 |
| segmented Ronchigram autocorrelation function aberration measurement | Sawada et al. 2008; Akima & Yoshida 2015 |
| local magnification Ronchigram probe shift aberration coefficients | Lupini et al. 2010; Akima & Yoshida 2015 |
| automated aberration correction STEM Ronchigram machine learning experimental | Schnitzer et al. 2020; Bertoni et al. 2023 |
| Ronchigram dataset experimental open data aberrations | Akima & Yoshida 2015; Sawada et al. 2008 (no datasets: Valency indexes papers) |
| aberration measurement noise drift robustness Ronchigram amorphous carbon | Lupini et al. 2010; Akima & Yoshida 2015 |

## Papers that bear on our method

| Paper | What it does | What it means for us |
|---|---|---|
| Akima & Yoshida, J. Electron Microsc. 2015, 10.1093/jmicro/dfu010 | Through-focus series of Ronchigrams; finds line-focus conditions locally; iterates large C1, A1, B2 down from several thousand nm to under a few hundred | Prior art for our coarse stage, same regime and the same iterate-and-correct idea. Cite it. Suggests a defocus series instead of one pair. |
| Sawada et al., Ultramicroscopy 2008, 10.1016/j.ultramic.2008.04.095 | Autocorrelation of segments of one Ronchigram gives the local magnification; aberrations up to fifth order; used on a 300 kV corrected instrument | Candidate fine stage: speckle shape per patch, no matching between images and no specimen knowledge. JEOL's corrector lineage. |
| Lupini et al., Ultramicroscopy 2010, 10.1016/j.ultramic.2010.04.006 | Local contrast transfer function of small Ronchigram patches; aberrations from single Ronchigrams of amorphous film; simulated and experimental; partial coherence | Wave-optical model for the near-flat regime, exactly where our geometric fit fails. |
| Kimoto & Ishizuka, Ultramicroscopy 2017, 10.1016/j.ultramic.2017.03.021 | C1 and A1 from two Ronchigrams at different foci; B2 and A2 from Fourier transforms of small subareas | Close to our two-image idea; another way to get B2 and A2. |
| Determination of aberration center of Ronchigram for automated aberration correctors, Ultramicroscopy 2014, 10.1016/j.ultramic.2013.05.024 | Finding the Ronchigram's aberration center automatically | Centering on a real instrument (beam tilt, detector offset), part of self-calibration. |
| Pattison et al. (BEACON), npj Comput. Mater., arXiv 2410.14873 | Bayesian optimization of normalized image variance; first- and second-order aberrations on a real microscope | Better search for the polish stage, already proven on hardware. Metric from a STEM image rather than the Ronchigram. |
| Emittance minimization I and II, Ultramicroscopy 2025, 10.1016/j.ultramic.2025.114137, 10.1016/j.ultramic.2025.114138 | Correction without knowing the coefficients; physics-informed Bayesian optimization | Same, with physics priors. |
| Schnitzer et al., Microsc. Microanal. 2020, 10.1017/S1431927620001841 | Strehl ratio as the probe-quality criterion; CNN on Ronchigrams; experimental Ronchigrams with introduced aberrations | Strehl ratio could replace our flatness metric. |
| Bertoni et al., Ultramicroscopy 2023, 10.1016/j.ultramic.2022.113663 | Neural network diagnosis of aberrations from single Ronchigrams, applied to experimental data | Its dataset is a real-data candidate (DATA.md). The CNN route itself is dropped. |
| Towards Self-Optimizing Electron Microscope, arXiv 2601.18972 | Physics-aware multi-objective tuning of aberration coefficients | Related, already in strategy.md. |

## Changes these suggest (to test, each against the pre-Valency numbers)

1. Fine stage from patch statistics (Sawada) or the local CTF (Lupini), replacing the biased flatness polish.
2. A through-focus series for the coarse stage (Akima & Yoshida), instead of one pair.
3. Polish by Bayesian optimization (BEACON, emittance minimization), and a Strehl-ratio or STEM-variance metric in place of Ronchigram flatness.
4. Automatic aberration center (2014 paper) as part of self-calibration.

Each change is logged in `align/LOG.md` under "After Valency", with the paper that prompted it.
