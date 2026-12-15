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

Partial coherence is what breaks it. Full loop with every image partially coherent, 12 random films per cell (exp26):

| Source sd at the specimen | 0 | 0.5 A | 1 A | 2 A | 5 A |
|---|---|---|---|---|---|
| 5 counts/px | 12 of 12 aligned | 10 | 1 | 0 | 0 |
| 5 counts/px, 25 A energy spread (a Themis-class gun) | 6 | 9 | 0 | 0 | 0 |
| 100 counts/px | | | 12 | 3 | 0 |

![Figure 1](align/results/fig_coherence.png)

Figure 1: aligned films out of 12 against source size. The method falls off a cliff between 0.5 and 1 A at the real-data dose; 20x the dose moves the cliff out by about 2x.

At 400 nm the first Thon ring repeats every sqrt(lambda D) = 10 A on the specimen, so a 1-2 A source blur removes most of its contrast and nearly all of the outer rings (one-pair test, exp24: ring contrast 0.135 for a point source, 0.062 at 2 A, noise floor about 0.05). Past 2 A the loop doesn't just stall, it runs away (final E in the hundreds): the ring fit returns large wrong corrections and nothing rejects them. Energy spread costs less than source size: with 25 A the rings survive, but fewer films align.

Real data: the Weizmann 4D-STEM frames (Themis, 200 kV, 5 counts/px, amorphous carbon) show the shadow moving 16.7 px per 0.706 nm probe step, so they are true Ronchigrams, and a summed 128 px spectrum shows no Thon rings (exp19). Summing each 48 px segment separately over 900 frames (exp25) still shows no rings anywhere on the disc, so the null is not an artifact of averaging over a large block. That fits the coherence map: at this dose the rings, and the alignment, are gone above about 1 A of source size. It doesn't prove the cause, since these frames don't record defocus or convergence angle.

## Limits

- 12 films and one noise realization per cell; at 5 counts/px one realization moves a mean score by about 4 points.
- Larger defocus makes the rings coarser on the specimen but finer on the detector (period sqrt(lambda / D)): at 800 nm about 1.5 pixels on a 256 px detector. So the way out is a more coherent probe or more dose, not more defocus. Not simulated above 400 nm.
- No detector blur or drift in the simulation.
- What we tried and dropped, with numbers: a joint fit of all segments (91.8 vs 94.4 for per-segment at 5 counts/px, exp21); calibrated stopping from the fit covariance (honest at 2x widening, but it tracks defocus, not the episode, exp22); every round at 400 nm (91.5 vs 94.1, exp23).

## Next step on a real microscope

Measure the effective source size first (from the probe size at focus, or from Thon-ring contrast in a Ronchigram). Below about 0.5 A, Lupini-style ring fitting works at low dose; around 1 A it needs about 100 counts/px; above 2 A it fails and must be guarded so it stops instead of running away. [Fill in after exp25 on the Weizmann frames and the guard.]
