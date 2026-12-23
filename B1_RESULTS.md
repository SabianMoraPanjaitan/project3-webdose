# B1 results

## Part 1: the Geant4 reference (done, 23 Dec 2026)

This is what our own engine has to match. The test rules are in `B1_TEST.md`, locked before these runs (tag `b1-locked`).

**Setup:** 511 keV photons, 10 x 10 cm beam, into a 30 x 30 x 30 cm water box cut into 30 slices of 1 cm. Electrons stop where they are born.

| | |
|---|---|
| Geant4 | 11.4.3, data G4EMLOW 8.8 |
| Code | commit `ee87c49` |
| Runs | 10 runs of 14 million photons, seeds 1000050 to 1000059 |
| Computer | 13th Gen Intel(R) Core(TM) i5-13420H, 12 threads, Ubuntu in WSL |
| Time | 13.8 minutes for all 10 |

### Main numbers

| | Value |
|---|---|
| Energy that stays in the water | 63.13% |
| Energy that leaves the box | 36.87% |
| Compton hits per photon | 4.3004 |
| Photons that end in a photoelectric hit | 11.34% |
| Photons that leave the box | 88.66% |
| Photons that got down to 10 keV | 0 |
| Noise in the total dose | 0.0038% |
| Noise per slice | 0.018% to 0.066% (limit: 0.07%) |

### Dose in each slice

Dose is in eV per gram per photon. To get Gy per photon, multiply by 1.60218e-16. Noise is one standard error of the 10-run average.

| Depth (cm) | Dose | Compared to first slice | Noise |
|---|---|---|---|
| 0 to 1 | 21.4995 | 100.0% | 0.037% |
| 1 to 2 | 21.3822 | 99.5% | 0.028% |
| 2 to 3 | 20.9503 | 97.4% | 0.032% |
| 3 to 4 | 20.3576 | 94.7% | 0.030% |
| 4 to 5 | 19.6659 | 91.5% | 0.028% |
| 5 to 6 | 18.9005 | 87.9% | 0.024% |
| 6 to 7 | 18.0978 | 84.2% | 0.022% |
| 7 to 8 | 17.2839 | 80.4% | 0.039% |
| 8 to 9 | 16.4287 | 76.4% | 0.028% |
| 9 to 10 | 15.5910 | 72.5% | 0.034% |
| 10 to 11 | 14.7568 | 68.6% | 0.041% |
| 11 to 12 | 13.9369 | 64.8% | 0.030% |
| 12 to 13 | 13.1438 | 61.1% | 0.034% |
| 13 to 14 | 12.3600 | 57.5% | 0.018% |
| 14 to 15 | 11.6084 | 54.0% | 0.051% |
| 15 to 16 | 10.8822 | 50.6% | 0.041% |
| 16 to 17 | 10.1786 | 47.3% | 0.032% |
| 17 to 18 | 9.5094 | 44.2% | 0.054% |
| 18 to 19 | 8.8780 | 41.3% | 0.041% |
| 19 to 20 | 8.2715 | 38.5% | 0.038% |
| 20 to 21 | 7.6791 | 35.7% | 0.032% |
| 21 to 22 | 7.1318 | 33.2% | 0.042% |
| 22 to 23 | 6.6096 | 30.7% | 0.050% |
| 23 to 24 | 6.1091 | 28.4% | 0.066% |
| 24 to 25 | 5.6377 | 26.2% | 0.057% |
| 25 to 26 | 5.1778 | 24.1% | 0.033% |
| 26 to 27 | 4.7468 | 22.1% | 0.056% |
| 27 to 28 | 4.3201 | 20.1% | 0.063% |
| 28 to 29 | 3.9062 | 18.2% | 0.056% |
| 29 to 30 | 3.4620 | 16.1% | 0.060% |

### Checks

| Check | Result |
|---|---|
| Electrons that moved | 0 |
| Energy in = absorbed + left | yes, in every run |
| Every photon has exactly one ending | yes, in every run |
| Energy on slice borders | 0 |
| No two runs are the same | yes |
| First hits follow exp(-mu z) | yes, chi-square 32.1 for 30 slices (p = 0.36) |

Sideways dose, should all be close to 1:

| Slice | Left / right (x) | Down / up (y) | x / y |
|---|---|---|---|
| 5 to 6 cm | 1.0008 | 1.0008 | 1.0007 |
| 15 to 16 cm | 1.0010 | 0.9997 | 1.0006 |
| 25 to 26 cm | 0.9976 | 0.9996 | 1.0002 |

### Compared with NIST XCOM

| Energy | Compton | Photoelectric |
|---|---|---|
| 10 keV | -5.1% | -1.8% |
| 20 keV | -1.5% | -5.0% |
| 50 keV | +0.7% | -3.0% |
| 100 keV | -0.2% | -2.3% |
| 511 keV | +0.4% | -2.0% |

### What these numbers don't tell us

- **They are not the real dose.** Real electrons travel a little before they stop. Here they stop on the spot, on purpose, so both engines follow the same rules.
- B1 can't notice a mistake in the tables, because our engine will use the same ones. That's why they are compared with NIST here.
- Only water, one beam and one energy.

## Part 2: our engine

Not built yet.

## Part 3: the B1 test

Not run yet. Pass or fail, the result goes here.
