# The B1 test

**Status: locked on 23 Dec 2026, before any final run.** Written 23 Dec 2026, after neon's review of `B1_REVIEW.md`, and updated the same day with the numbers from the Geant4 pilot run and neon's second review, of the Geant4 code. Sabian approved it. From this commit on, the limits and rules don't change.

**Question:** for 511 keV photons in water, is our dose per photon within ±1% of Geant4 with the same simplified physics, for the total and for every depth slice?

## Setup

| | Value |
|---|---|
| Box | water, 30 x 30 x 30 cm, vacuum outside |
| Water | `G4_WATER` as it is (already 1.0 g/cm3) |
| Beam | 511 keV (510.99891, Geant4's own value), all parallel, 10 x 10 cm, evenly spread, aimed at the middle of the front face |
| Start point | 1 mm before the water, in vacuum, in both codes |
| Slices | 30 slices of 1 cm, each 30 x 30 cm. In Geant4 they are real separate volumes, so energy can't land in the wrong one |
| Dose unit | keV per gram per photon: slice energy / (900 g x number of photons) |
| Slice mass | 900 g, worked out by hand and checked in both codes |
| Low energy cutoff | a photon at or below 10 keV stops and leaves its energy where it is |
| Extra tricks | none: no variance reduction, no smoothing |

## Physics

| | Geant4 11.4.3 | Our engine |
|---|---|---|
| Compton: how often | Geant4's own table, which is a fit to data | the same table, exported |
| Compton: angle and energy | `G4KleinNishinaCompton`, free electron | Klein-Nishina, free electron |
| Photoelectric | `G4PEEffectFluoModel` | same table, all energy stays on the spot |
| Rayleigh, fluorescence, Auger | off | none |
| Electrons | 100 m cut and `/process/em/applyCuts true`, set before the run starts | energy stays on the spot |
| 10 keV cutoff | `G4UserSpecialCuts` on photons, with a 10 keV limit on the water slices | same rule after each scatter |
| Electron mass | 510.99891 keV | the same |
| Data | G4EMLOW 8.8 | tables exported from this Geant4 |

**Never use the Klein-Nishina formula for how often a photon scatters.** Geant4's table is 31% lower than the formula at 10 keV, 3% lower at 50 keV and 0.4% higher at 511 keV.

**Tables:** Compton and photoelectric separately, from `G4EmCalculator::GetCrossSectionPerVolume` (the tables Geant4 really uses while tracking), 149 points per factor of 10, from 10 to 512 keV, log-log interpolation. Halfway between points, Compton and photoelectric together must be within 0.05% of Geant4 (now: 0.008% at worst). Below 100 keV, photoelectric alone must be within 0.05% too (now: 0.011%). Above that, it is off by up to 0.5% at three points (100.5, 278 and 385 keV), where it causes less than 2% of the collisions. We first wanted 0.05% for each one separately, and changed that before locking.

## Checks before the real run

**Geant4**
1. No electron ever takes a step.
2. Energy absorbed + energy that left = energy shot in.
3. No energy is ever left on a border between slices.
4. The cutoff really stops photons, and their energy is counted. No photon got down to 10 keV in the pilot, so this is tested with a 100 keV cutoff.
5. Compton and photoelectric are compared separately with NIST XCOM, and the differences are written down. Measured: Compton -5.1% at 10 keV, -1.5% at 20 keV and +0.4% at 511 keV. Photoelectric 2 to 5% lower than NIST everywhere. B1 can't notice this, because both sides use the same tables.

**Our engine**
1. All three official Philox answers are right **on the real GPU**.
2. Energy absorbed + energy that left = energy shot in.
3. These counters are zero: wrong slice number, bad energy value, photon hit the step limit.
4. A beam tilted by 30 degrees scatters correctly (catches wrong rotation).
5. Beam starts inside the 10 x 10 cm square, evenly spread.

**Random numbers:** key = (run seed, 0), counter = (photon low, photon high, step, draw block). Step 0 is only for the start point. Draw block goes up by one at **every** call, also when a sample is rejected.

**Seeds:** `seed = 1000000 + attempt x 100 + run`, run 0 to 9 for our engine and 50 to 59 for Geant4. The first attempt is attempt 0.

## The test

- Every Geant4 run must pass `geant4-reference/check_runs.py` first (electrons, energy, endings, models, and no two runs the same).
- 10 runs each, all with different seeds.
- For the total and each slice: logs of the dose, Welch two-sample 95% interval of the difference, turned back into percent.
- **Pass:** every interval is completely inside ±1%, for the total and **all 30 slices**.
- **Noise:** at most 0.07% per slice for the average of 10 runs. The pilot run (3 million photons) says 1.3 x 10^8 photons, so we use **1.4 x 10^7 per run, 1.4 x 10^8 per code**. That gives 0.03% in the first slice and 0.067% in the last.
- In the pilot, the last slice gets 16.2% of the maximum, so all 30 slices count.

**What a pass means:** with our expected noise, an engine that is really 0.5% off passes almost always, one that is 0.7% off about half the time, and one that is 1% off practically never. So we say "within 1%", never "the same".

## Also reported, but not pass or fail

- Photons that never collide follow exp(-mu z).
- Number of Compton and photoelectric hits per photon.
- Sideways dose in three slices: 5 to 6, 15 to 16 and 25 to 26 cm deep. 30 bins of 1 cm along x using only |y| < 2 cm, and the same along y using only |x| < 2 cm. Left-right and up-down should match, and the edges should be at ±5 cm.
- If only noise is left, the differences average 0 and spread as much as the noise predicts. For the average: take the plain mean of the 30 log doses in each run, then Welch's t between our 10 means and Geant4's 10. If |t| is above 3, we investigate, even if B1 passes. Working per run matters, because one photon can hit several slices, so the slices are not independent. For the spread: the 30 slice t values should have a standard deviation of about 1.

## If it fails

- The fail is written down.
- No second try with the same code. A new try needs a committed fix and the written cause.
- Every attempt is saved: results, git version, shader hash, GPU name, browser.
- The limits never change.
