# When does Ronchigram-based aberration correction stop working?

Team: Vadim Pascua
Challenge: 3.8 Autonomous TEM/STEM Alignment (TEM-view, Northwestern), corrector half
Code: https://github.com/pascuavg/mic-hackathon-3  Video: [link]

> We quantified when Ronchigram-based correction stops working on a real gun, and checked it against real data.

Draft, Dec 15. Every number below is from `align/LOG.md`; the experiment that produced it is in brackets. The real-data check (exp25) is still to run: until it does, the second half of the sentence above is a plan, not a result.

## Problem

An aberration corrector has to be tuned before every session, and the fastest published methods read the aberrations off the Ronchigram: the shadow image of an amorphous film seen through a defocused probe. Simulations, the challenge's digital twin included, model a perfectly coherent point source. A real field-emission gun has a finite source size and an energy spread, and nobody reports how much of either these methods can take.

## Approach

Coarse stage: a two-image fit at a known defocus step (after Akima & Yoshida 2015), 4 rounds. Fine stage: local Thon rings in Ronchigram segments at 300-400 nm defocus (after Lupini et al. 2010), 6 rounds, 20 images in all. Then the question the published work skips: we add shot noise, source size and energy spread to the simulation one at a time and measure what each costs.

## Results

On a coherent source the method is robust to dose (exp20 rerun, 10 random films each):

| Dose (counts/px) | 100 | 20 | 5 |
|---|---|---|---|
| Mean score | 99.1 | 97.1 | 91.8 (88-96 across noise runs) |
| Aligned (E <= 2.6) | 10 of 10 | 10 of 10 | 10 of 10 |

5 counts/px is the dose of the real Weizmann frames: 4.4e6 electrons for the whole alignment. At 5 counts/px one noise realization moves the mean by about 4 points (88.4 with 8 of 10 aligned on the torch rerun), so we quote 88-96. On the twin the corrector scores 90.9 with 10 of 10 aligned (organizer baseline 0), and with our own TEM-half method (97.0 vs 93.6) the leaderboard score is 94.0.

Partial coherence is what breaks it (exp24, one 400 nm pair at 5 counts/px, starting from E = 8):

| Source sd | Energy-spread sd | E after one pair | Ring contrast |
|---|---|---|---|
| 0 (point) | 0 | 1.9, 4 of 4 aligned | 0.135 |
| 0 | 25 A (a Themis-class gun) | 3.9, 0 of 4 | 0.121 |
| 2 A | 0 | 5.7, 0 of 4 | 0.062 |
| 5 A | 0 | 6.2, 0 of 4 | 0.053 |

A 2 A source takes the rings to the noise floor (about 0.05). At 400 nm the first ring repeats every sqrt(lambda D) = 10 A on the specimen, and a 2 A blur keeps only 45% of its contrast and almost none of the outer rings. Energy spread costs less: rings survive at 25 A, but each round leaves more error.

Real data: the Weizmann 4D-STEM frames (Themis, 200 kV, 5 counts/px, amorphous carbon) show the shadow moving 16.7 px per 0.706 nm probe step, so they are true Ronchigrams, and a summed 128 px spectrum shows no Thon rings (exp19). Finite source size is the likely cause. [exp25: 48 px segment spectra, to separate source blur from rings smeared across a large block.]

[Figure 1: E after one pair vs source size, with the Weizmann ring contrast marked.]

## Limits

- Source-size and energy-spread results are 4 draws and one image pair per setting. Full loops at 0.5-1 A are not run yet.
- Defocus above 400 nm, where rings are coarser and should survive a larger source, needs a 4096 grid; not run.
- No detector blur or drift in the simulation.
- What we tried and dropped, with numbers: a joint fit of all segments (91.8 vs 94.4 for per-segment at 5 counts/px, exp21); calibrated stopping from the fit covariance (honest at 2x widening, but it tracks defocus, not the episode, exp22); every round at 400 nm (91.5 vs 94.1, exp23).

## Next step on a real microscope

[Measured source size and energy spread for the target instrument decide which fine stage to use. Fill in once the coherence map and exp25 are done.]
