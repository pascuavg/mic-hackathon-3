# Challenge 3.8 corrector: results log

Newest at the bottom. Raw outputs in `align/results/`, scripts named `align/expNN_*.py`.

## Dec 12: dry run, blind search on a flatness metric

Script `dryrun/ronch_baseline.py`, scores `dryrun/baseline_scores.json`, write-up `dryrun/summary.md`.

Metric: mean squared image gradient inside a disc over the squared mean intensity. Powell's method on all knobs, disc grown 10, 20, 30 mrad by aberration order, then a polish pass.

| Seed | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Score (start 0) | 90 | 74 | 44 | 95 | 41 | 81 | 31 | 0 |
| Acquisitions | 2011 | 2007 | 1927 | 1917 | 1934 | 1930 | 1922 | 1711 |

Median 59, 3 of 8 aligned, about 2 min per seed. Coordinate descent on a full disc scored 0. Over the challenge budget by more than 10 times: 150 acquisitions per corrector episode.

## Dec 14: challenge posted, setup

- Organizer baseline at TEM-view `54f8bba`, seeds 1-10: TEM 93.6, corrector 0, leaderboard 46.8. Matches their README.
- Sealed episode: 0.41 s per acquisition, no noise (a repeat image is identical), `analyze()` has nothing for Ronchigram mode and still costs budget.
- `align/ronchsim.py`, a numpy copy of the twin's Ronchigram: correlation 1.0 and intensity ratio 1.000 against the twin on seeds 1 and 2 (`align/exp_val_sim.py`). 0.4 s per image.
- Leak found and set aside: the twin uses the same film (seed 99) in every episode and ignores the stage. Rules in `align/NOTES.md`. Everything below uses random films.

## Tolerances

Phase of π/4 at 30 mrad from one term alone (λ = 2.508 pm at 200 kV):

| Term | Starting range | Tolerance | Reduction needed |
|---|---|---|---|
| C1 | 2–40 nm | 0.70 nm | up to 57× |
| A1 | 8–118 nm | 0.70 nm | up to 170× |
| B2 | 120–2520 nm | 11.6 nm | up to 220× |
| A2 | 120–2520 nm | 34.8 nm | up to 72× |
| C3 | 6–60 µm | 1.55 µm | up to 39× |
| A3 | 0–15 µm | 1.55 µm | up to 10× |

No one-shot measurement gets 220×, so the method has to be closed-loop.

## Dec 14: what a starting Ronchigram looks like (exp00)

`align/results/exp00_look.png`: random draws from the published ranges, scaled by 1 down to 0. At full size the speckle is streaks a few pixels wide, resolvable across the disc. From about 0.03 of full size the center goes smooth and the speckle disappears.

## Dec 14: two-image fit, one shot (exp01)

Geometric optics: detector angle θ sees specimen point x = ∇W(θ). After a known defocus step d the same point shows at θ′, so ∇W(θ) − ∇W(θ′) = d·θ′. W is linear in the ten coefficients, so the matched points give linear least squares. Matching: phase correlation of 32 px patches on a 12 px grid, 222 points inside 0.85 of the aperture.

Error of each fitted term, |fit − true| / |true|, one random draw per scale (`exp01_summary.txt`):

| Size | Step d | C1 | A1 | B2 | A2 | C3 | A3 |
|---|---|---|---|---|---|---|---|
| full | 1 nm | 3% | 19% | 18% | 4% | 79% | 740% |
| full | 3 nm | 9% | 12% | 9% | 4% | 18% | 460% |
| full | 10 nm | 19% | 30% | 42% | 17% | 24% | 1432% |
| 0.3 | 3 nm | 34% | 4% | 16% | 12% | 32% | 17% |
| 0.1 | 3 nm | 329% | 78% | 19% | 116% | 47% | 111% |

Sign convention confirmed (the flipped sign gives the exact negative). At full size, one pair of images measures C1, A1, B2 and A2 to about 4–12%, enough for a first correction. A3 is not measurable from one pair. Below 0.1 of full size the fit breaks down.

## Dec 14: measuring at a large known defocus (exp02)

Idea: add a known defocus D so the speckle stays in the geometric regime, then subtract D. Different random draw (`exp02_summary.txt`):

| Size | D | d | C1 | A1 | B2 | A2 | C3 | A3 |
|---|---|---|---|---|---|---|---|---|
| full | 0 | 5 nm | 159% | 58% | 2% | 80% | 16% | 54% |
| full | 50 nm | 5 nm | 89% | 12% | 3% | 161% | 12% | 41% |
| 0.1 | 0 | 2 nm | 228% | 3% | 104% | 57% | 79% | 47% |
| 0.1 | 50 nm | 2 nm | 152% | 34% | 96% | 48% | 163% | 35% |
| 0.01 | 0 | 2 nm | 800% | 70% | 116% | 74% | 1064% | 1212% |
| 0.01 | 50 nm | 2 nm | 133% | 168% | 148% | 126% | 4082% | 12243% |

No clear gain from D. On this draw B2 is measured to 2–3% at full size but C1 and A2 are not, so accuracy depends a lot on the draw. Near alignment (0.01) every term is wrong by more than 100%.

## Decision, Dec 14

Option A first: make the two-image fit robust (multi-scale matching, outlier rejection, several defocus steps). Then option C: spend the rest of the budget on a local search of the flatness metric from the measured start. A CNN for the fine stage (option B) only if A plus C plateaus below about 75 on the corrector.
