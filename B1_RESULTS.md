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

## Part 2: our engine (2 Jan 2027)

| | |
|---|---|
| Engine | tag `engine-v0.1-a0`, run from commit `f7d9f23` |
| Shader (SHA-256) | `324d26cbf3694915b2a29b38bdc2ffdf92f920be97e55b72edc7d988dad729cf` |
| Runs | 10 runs of 14 million photons, seeds 1000000 to 1000009, 200,000 photons per job |
| Graphics card | NVIDIA GeForce RTX 3050 Laptop (WebGPU says `nvidia`, `ampere`) |
| Driver, browser | 610.91, Chrome 159.0.8154.113 |
| Errors | all nine error counters are 0 in all 10 runs |
| Time | not measured here. Speed is a question of its own (B2) |

### All tests of section 9, second run of `full` in step 8

Every rule about the energy and the counts (test 14) was exactly right in all runs.

| Test | Name | Measured | Limit | |
|---|---|---|---|---|
| 1 | Philox | official_bad=0, random_bad=0 | 0 mismatches (3 official + 4096 random) | PASS |
| 2 | Decimal unit() | u(0)=5.96046448e-08, u(max)=0.99999994 | exact 2^-24 and 1 - 2^-24 | PASS |
| 3 | Math of the card | log_unit_abs_mid=1.74e-07, log_unit_ulp_out=3.33, log_energy_ulp=1.87, exp_ulp_ratio=0.609, sin_abs=3.45e-07, cos_abs=3.98e-07, div_ulp=1.96, invsqrt_ulp=1.33 | device_test.ts limits (all 8 metrics) | PASS |
| 4 | Table | tab_bad=0, half=0.00032%, e10=0.00001%, e512=0.00013% | tab_bad=0; half<=0.002%; edges<=0.01% | PASS |
| 5 | Dose counter | all exact | all 6 sub-checks exact | PASS |
| 6 | Photon numbers | size=4194304, bad=0 | every counter 0..4194303 == 1 | PASS |
| 7 | Start square | outside=0, chi2=114.86 | outside=0; chi2<180.8 | PASS |
| 8a | Photon by photon | life_diff=0, start=1.19e-07, path_r=0.041, place_r=0.041, cos=0.00e+00, dir=3.35e-07, slice_bad=0, type_bad=0 | start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters | PASS |
| 8b | Photon by photon | life_diff=0, start=0.00e+00, path_r=0.014, place_r=0.014, cos=0.00e+00, dir=3.03e-07, slice_bad=0, type_bad=0 | start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters | PASS |
| 8c | Photon by photon | life_diff=0, start=2.38e-07, path_r=0.041, place_r=0.042, cos=0.00e+00, dir=3.49e-07, slice_bad=0, type_bad=0 | start<=1e-5; path/place<=1; cos<=1e-5; dir<=1e-3; life<=20; exact counters | PASS |
| 9 | Photons without a hit | chi2=31.92, share=0.055844 (0.041%), max_bin_diff=2 | chi2<82.0; share_rel<=0.55%; bin_diff<=100 | PASS |
| 10 | Scatter angle | chi2=58.52, e_rel=0.000018%, bad_ok=0 | energies 511/200/60/20 once each; chi2<111.1; e_rel<=0.0005%; bad_ok=0 | PASS |
| 11a | Direction (small) | dot=0.000001, comp=0.000000, chi2=53.62, near_nz_chi2=34.45 | dot<=0.0005; comp<=0.001; chi2<89.9 | PASS |
| 11b | Direction (engine) | max_err=0.000000 (949 photons) | dot<=0.0005 | PASS |
| 12 | Hit counts | compton=4.29952 (0.020%), pe=0.11341 (0.014%), left=188.418 (0.019%) | compton<=0.12%; pe<=0.4%; left<=0.11% | PASS |
| 13 | Cutoff | share=0.307172 (0.058%) | within 0.8% of 0.306993 | PASS |
| 15 calls | engine.wgsl 9 check() calls | 9/9 exact | each of 9 calls exactly once | PASS |
| 15a | Error counters (small) | got=[22, 18, 6, 21, 2, 17, 21, 23, 2] | all 9 words exact | PASS |
| 15b | Error counters (engine) | w2266=823, fin=177, life_diff=0 | E=5/T=5: w=1000, other errs/counters/2224..2259=0; dir=1.2: w2266 in 700..950, other errs=0, fin+w=1000, energy exact, life_diff<=20 | PASS |
| 15c | High photon numbers | 0.0000% | L1/sum <= 0.5% | PASS |
| 16a | Axes (200k shifted) | OK | starts/hits in [-3,7]x[-6,4]; mean x in [1,2.6] y in [-1.6,-0.3] | PASS |
| 16b | Axes (30 keV point 1.9, -1.9) | no_hit=74 | exact sums, x bin 16, y bin 13, no_hit<=130 | PASS |
| 16c | Axes (30 keV point 2.1, -2.1) | no_hit=60 | exact sums; profiles=0; picture in x bin 17; no_hit<=130 | PASS |
| 16d | Axes (vs 64-bit Python) | slices=0.0004%, profiles=0.0138%, picture=0.0016%, zero_prof_bad=0 | slices<=0.1%; profiles<=0.5%; picture<=0.5%; zero_prof_bad==0 | PASS |
| 17f | Same bits | all identical | all counters and record identical (except run_number) | PASS |
| 18 | Random beam | unreachable=0, chi2=1.68 (df=3) | unreachable=0; chi2<30.66 (df=3) | PASS |
| 20 | Six axes | worst c=0.032%, p=0.057%, l=0.028% | compton<=0.17%; pe<=0.6%; left<=0.17% | PASS |
| 22 | Refusals | OK | all 37 refusals and 6 error scopes enforced | PASS |
| constants | engine constants check | 0 error(s) | only 0, 1, 2, layout.json(§7.6), constants.csv (exact match, all rows sourced) | PASS |

**Failed on the way:** the engine itself never failed a test, in steps 4 to 8. Before there was an engine, the `log` of this graphics card failed test 3: 3.33 ULP with a limit of 3. Sabian raised that limit to 4 on 25 Dec 2026, before the tests were locked. If every value were 4 ULP off, the dose in the last slice would change by 0.00014%.

## Part 3: the B1 test (2 Jan 2027, 20:34)

**Attempt 0, the first one: PASS.** There was no earlier attempt and no earlier comparison with the slice doses of Geant4. The limits were locked on 23 Dec 2026 (tag `b1-locked`), and the tests on 2 Jan 2027 before the engine was written (tag `tests-locked`). The part of the tests that runs in Chrome was locked after the engine had passed `quick` (tag `harness-locked`), and it didn't change in between.

**The rule:** the whole 95% interval of the difference lies between -1% and +1%, for the total and for all 30 slices.

- All 31 intervals pass. The one that reaches furthest from zero ends at 0.28%.
- The largest difference in a slice is 0.13%. In the total it's -0.002%.
- The noise rule passes: our noise divided by Geant4's is 0.87 (has to be 0.5 to 2).

Dose in eV per gram per photon. Low and high are the ends of the 95% interval. The total is the sum of the 30 slices.

| Depth (cm) | Our dose | Geant4 | Difference | Low | High | |
|---|---|---|---|---|---|---|
| **Total** | 358.4540 | 358.4629 | -0.002% | -0.015% | +0.010% | pass |
| 0 to 1 | 21.4930 | 21.4995 | -0.030% | -0.131% | +0.070% | pass |
| 1 to 2 | 21.3935 | 21.3822 | +0.053% | -0.015% | +0.121% | pass |
| 2 to 3 | 20.9612 | 20.9503 | +0.052% | -0.033% | +0.137% | pass |
| 3 to 4 | 20.3615 | 20.3576 | +0.019% | -0.092% | +0.131% | pass |
| 4 to 5 | 19.6667 | 19.6659 | +0.004% | -0.078% | +0.086% | pass |
| 5 to 6 | 18.9064 | 18.9005 | +0.031% | -0.041% | +0.104% | pass |
| 6 to 7 | 18.1026 | 18.0978 | +0.027% | -0.048% | +0.102% | pass |
| 7 to 8 | 17.2736 | 17.2839 | -0.060% | -0.152% | +0.033% | pass |
| 8 to 9 | 16.4325 | 16.4287 | +0.023% | -0.066% | +0.113% | pass |
| 9 to 10 | 15.5944 | 15.5910 | +0.022% | -0.072% | +0.115% | pass |
| 10 to 11 | 14.7577 | 14.7568 | +0.006% | -0.104% | +0.116% | pass |
| 11 to 12 | 13.9319 | 13.9369 | -0.036% | -0.131% | +0.059% | pass |
| 12 to 13 | 13.1428 | 13.1438 | -0.007% | -0.092% | +0.077% | pass |
| 13 to 14 | 12.3631 | 12.3600 | +0.026% | -0.056% | +0.108% | pass |
| 14 to 15 | 11.6019 | 11.6084 | -0.056% | -0.173% | +0.061% | pass |
| 15 to 16 | 10.8828 | 10.8822 | +0.006% | -0.106% | +0.118% | pass |
| 16 to 17 | 10.1783 | 10.1786 | -0.003% | -0.111% | +0.106% | pass |
| 17 to 18 | 9.5166 | 9.5094 | +0.076% | -0.053% | +0.206% | pass |
| 18 to 19 | 8.8732 | 8.8780 | -0.054% | -0.184% | +0.077% | pass |
| 19 to 20 | 8.2659 | 8.2715 | -0.068% | -0.178% | +0.042% | pass |
| 20 to 21 | 7.6779 | 7.6791 | -0.015% | -0.158% | +0.128% | pass |
| 21 to 22 | 7.1284 | 7.1318 | -0.046% | -0.189% | +0.097% | pass |
| 22 to 23 | 6.6020 | 6.6096 | -0.114% | -0.248% | +0.019% | pass |
| 23 to 24 | 6.1059 | 6.1091 | -0.052% | -0.232% | +0.129% | pass |
| 24 to 25 | 5.6302 | 5.6377 | -0.133% | -0.276% | +0.010% | pass |
| 25 to 26 | 5.1804 | 5.1778 | +0.051% | -0.109% | +0.210% | pass |
| 26 to 27 | 4.7423 | 4.7468 | -0.096% | -0.265% | +0.074% | pass |
| 27 to 28 | 4.3183 | 4.3201 | -0.042% | -0.199% | +0.117% | pass |
| 28 to 29 | 3.9051 | 3.9062 | -0.027% | -0.193% | +0.138% | pass |
| 29 to 30 | 3.4638 | 3.4620 | +0.053% | -0.115% | +0.221% | pass |

### Also looked at, not pass or fail

| What | Measured | Look for a cause |
|---|---|---|
| Highest noise in a slice | ours 0.066%, Geant4 0.066% | above 0.12% |
| Average difference over the 30 slices | -0.013%, t = -1.54 | t above 3 or below -3 |
| Spread of the 30 t values | 0.94 | outside 0.71 to 1.53 |
| Side profiles, highest t of 180 bins | 3.60 | above 6.35 |

Nothing is outside, so there was nothing to look for.

| Per photon | Ours | Geant4 |
|---|---|---|
| Compton hits | 4.30014 | 4.30043 |
| Photoelectric hits | 0.11339 | 0.11343 |
| Energy that leaves (keV) | 188.390 | 188.382 |
| Share without a hit | 5.582% | 5.582% |

Sideways, ours / Geant4. The ratios should be close to 1. The last column is where the dose falls to half along x, in cm:

| Slice | Right / left | Up / down | x / y | Edges |
|---|---|---|---|---|
| 5 to 6 cm | 1.0007 / 0.9992 | 0.9988 / 0.9992 | 1.0001 / 1.0007 | -5.03 and 5.03 / -5.03 and 5.03 |
| 15 to 16 cm | 0.9987 / 0.9990 | 0.9991 / 1.0003 | 1.0006 / 1.0006 | -5.09 and 5.10 / -5.09 and 5.09 |
| 25 to 26 cm | 1.0033 / 1.0025 | 1.0002 / 1.0004 | 1.0002 / 1.0002 | -5.14 and 5.14 / -5.13 and 5.14 |

The edges lie a bit outside 5 cm, and more so deeper in the water. Geant4 shows the same.

**Calculated twice:** once by the locked program `tests/b1_statistics.py`, and once by Claude with a separate script that uses nothing from `tests/`. Same answer.

### What this shows, and what it doesn't

Both sides use the same photon table and the same simplified physics, and electrons stop where they are born. So this shows that our code agrees with Geant4 within 1% with these rules. It doesn't show that the dose is right for a real beam or a patient. It's one beam, one energy, water, one graphics card.

### Who did what

| Who | What |
|---|---|
| Sabian | chose the questions and the limits, decided every open point (all in `LOG.md`), set both locks, approved the engine, started B1. Only he pushes to GitHub |
| Claude Opus, planning chat | the Geant4 program, the research, the methodology, checks between the steps, this page |
| Claude Opus, two other chats | the prompts for the build steps, and a check of each prompt |
| Claude Opus, builder | the engine and the page |
| Gemini (Helium and Neon) | the tests and the reference in Python |
| GPT Astra | checked the tests five times and the engine once |
| Claude agents | read all tests for gaps, and two outside code reviews |

**What Sabian understood himself:** he writes this part in his own words. Not filled in yet.
