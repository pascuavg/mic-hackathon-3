# Real data candidates

Found by web search on Dec 14 (Valency only indexes papers; one candidate's paper came from Valency). All CC BY 4.0. Nothing downloaded yet.

| Zenodo record | What it is | Size | Use for us | Unknowns |
|---|---|---|---|---|
| [7858424](https://zenodo.org/records/7858424), Bertoni et al. (CNR-Nano, Thermo Fisher, FZJ), paper 10.1016/j.ultramic.2022.113663 | Notebook that builds the Ronchigram database and analyzes experimental data; reduced test set of 100 images with arrays that look like labels (`ab.npy`, `par_redux.npy`, `Y_redux.npy`) | notebook 0.7 MB; `img_redux.npy` 419 MB; `X_redux.npy` 41 MB; small arrays under 11 kB; network weights 32 MB | Labeled Ronchigrams to test our measurement against known aberrations; the notebook may show their experimental cases and the 40 mrad setup | Whether the 100 images are simulated or experimental |
| [17041454](https://zenodo.org/records/17041454), Seifer, Houben, Elbaum (Weizmann) | 4D-STEM of a double carbon foil with gold particles, defocused probe, DECTRIS ELA 256 x 256, 200 x 200 scan, Themis with CEFID | one zip, 9.2 GB | Real Ronchigrams on amorphous carbon at known probe positions: tests the two-image fit with real noise, and probe-shift local magnification (which the twin can't do) | Defocus and convergence angle not in the metadata; may be in the file headers |
| [13891904](https://zenodo.org/records/13891904), Pattison (LBNL), BEACON | Aberration stacks on HfO2 and Au particles, one per aberration (C1, A1, B2, A2), with a viewer script | 14.7 MB (each C1 stack), 103 MB (each other stack) | Real images under known, deliberately applied aberrations: a test of any metric or measurement against applied values | Whether these are Ronchigrams or STEM images; values likely in the .emd metadata |
| [10629667](https://zenodo.org/records/10629667), Houben, Seifer, Elbaum | Raw 4D-STEM of carbon, water, SiO2, PBS at 200 and 80 kV, filtered and unfiltered | one zip, 6.9 GB | More real amorphous-film frames | Defocus not stated |

Order to try: the small files first (the Bertoni notebook and label arrays, one BEACON C1 stack), then the big ones only if they earn it.
